from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from uuid import uuid4

from fastapi.testclient import TestClient

from app import main, memory, outcome_bank, outcome_checks, profile_data
from tests.test_postgres_storage import postgres, postgres_url


def test_supplement_covers_each_level_with_local_checks():
    for subject, topic in (("biology", "Photosynthesis"), ("chemistry", "Chemical bonding"),
                           ("geography", "Climate")):
        for level in ("foundation", "standard", "challenge"):
            matches = [ident for ident, scope in outcome_bank.TOPICS.items()
                       if (scope["subject"], scope["topic"], scope["level"]) == (subject, topic, level)]
            assert len(matches) == 1
            assert outcome_bank.question_count(matches[0]) == 3


def test_forms_are_distinct_and_markable():
    for topic in outcome_bank.TOPICS:
        prompts = set()
        for form in outcome_bank.FORMS:
            questions = outcome_bank.questions(topic, form)
            assert len(questions) == outcome_bank.question_count(topic)
            assert len({q["id"] for q in questions}) == len(questions)
            for q in questions:
                assert q["prompt"] not in prompts
                prompts.add(q["prompt"])
                assert len(q["options"]) == len(set(q["options"])) >= 3
                assert 0 <= q["correct_index"] < len(q["options"]) and q["explanation"]
        assert len(prompts) == outcome_bank.question_count(topic) * 3


def test_known_answers():
    expected = {
        "ks3-fractions": ["5/8", "1/8", "6", "4", "1/4", "3"],
        "ks3-algebra": ["6", "6", "8", "6", "9", "6"],
        "gcse-fractions": ["2/3", "11/12", "3/4", "1/6", "8/3", "24"],
        "gcse-linear-equations": ["7", "7", "7", "7", "21", "7"],
        "a-level-differentiation": ["3x^2", "6(2x + 1)^2", "3x^2 + 2", "(4)x^3 + 3x^2", "2", "12"],
    }
    for topic, answers in expected.items():
        questions = outcome_bank.questions(topic, "A")
        assert [q["options"][q["correct_index"]] for q in questions] == answers


def answers_for(topic, public):
    form = public["questions"][0]["id"][0]
    private = outcome_bank.questions(topic, form)
    return [{"question_id": q["id"], "option_index": q["correct_index"]} for q in private]


def workflow(monkeypatch):
    clock = [1_800_000_000.0]
    monkeypatch.setattr(outcome_checks, "now", lambda: clock[0])
    profile, other, topic = str(uuid4()), str(uuid4()), "gcse-fractions"
    path = f"/api/profiles/{profile}/outcome-checks/{topic}"
    with TestClient(main.app) as client, ThreadPoolExecutor(max_workers=4) as pool:
        topics = client.get("/api/outcome-checks/catalogue").json()["topics"]
        assert len(topics) == len(outcome_bank.TOPICS)
        for subject in ("biology", "chemistry", "physics", "computing", "english", "history", "geography"):
            assert {t["level"] for t in topics if t["subject"] == subject} == {"foundation", "standard", "challenge"}
        assert client.get(path).json()["phase"] == "not_started"
        assert client.get(path.replace(topic, "missing")).status_code == 404
        assert client.post(path + "/begin-immediate").status_code == 409
        first = client.post(path + "/start", json={"method": "get_it"}).json()
        assert first["phase"] == "baseline"
        assert all(set(q) == {"id", "prompt", "options"} for q in first["questions"])
        assert client.post(path + "/start", json={"method": "get_it"}).json() == first
        assert client.post(path + "/start", json={"method": "usual"}).status_code == 409
        body = {"submission_id": str(uuid4()), "stage": "baseline", "answers": answers_for(topic, first)}
        assert client.post(path + "/submit", json={**body, "answers": body["answers"][:-1]}).status_code == 422
        assert client.post(path + "/submit", json={**body, "answers": [body["answers"][0]] * 6}).status_code == 422
        invalid = [{**a, "option_index": 4} for a in body["answers"]]
        assert client.post(path + "/submit", json={**body, "answers": invalid}).status_code == 422
        responses = [f.result(15) for f in [pool.submit(client.post, path + "/submit", json=body) for _ in range(4)]]
        assert all(r.status_code == 200 for r in responses)
        result = responses[0].json()
        assert result["phase"] == "study" and result["scores"]["baseline"]["score"] == 6
        assert all(r.json() == result for r in responses)
        assert "questions" not in result and "review" not in result
        assert client.post(path + "/submit", json={**body, "stage": "immediate"}).status_code == 409
        second = client.post(path + "/begin-immediate").json()
        assert second["phase"] == "immediate"
        assert second["questions"][0]["id"][0] != first["questions"][0]["id"][0]
        body2 = {"submission_id": str(uuid4()), "stage": "immediate", "answers": answers_for(topic, second)}
        waiting = client.post(path + "/submit", json=body2).json()
        assert waiting["phase"] == "waiting" and waiting["due_at"] == clock[0] + outcome_checks.DELAY_SECONDS
        assert "questions" not in waiting
        assert client.post(path + "/submit", json={**body2, "submission_id": str(uuid4()), "stage": "delayed"}).status_code == 409
        clock[0] += outcome_checks.DELAY_SECONDS - 1
        assert client.get(path).json()["phase"] == "waiting"
        clock[0] += 1
        third = client.get(path).json()
        assert third["phase"] == "delayed"
        body3 = {"submission_id": str(uuid4()), "stage": "delayed", "answers": answers_for(topic, third)}
        complete = client.post(path + "/submit", json=body3).json()
        assert complete["phase"] == "complete" and set(complete["review"]) == {"baseline", "immediate", "delayed"}
        assert all(s["score"] == 6 for s in complete["scores"].values())
        assert client.post(path + "/submit", json=body3).json() == complete
        assert client.post(path + "/submit", json={**body3, "submission_id": str(uuid4())}).status_code == 409
        assert client.get(path.replace(profile, other)).json()["phase"] == "not_started"
        assert len(client.get(f"/api/profiles/{profile}/learning-progress").json()["outcome_checks"]) == 1
        exported = profile_data.export(profile)["memory"]
        assert len(exported["outcome_submissions"]) == 3 and len(exported["outcome_studies"]) == 1
        assert profile_data.delete(profile)["ok"]
        with closing(memory.connect()) as db:
            for table in ("outcome_studies", "outcome_submissions"):
                assert db.execute(f"SELECT COUNT(*) FROM {table} WHERE profile_id=?", (profile,)).fetchone()[0] == 0


def test_workflow(monkeypatch):
    workflow(monkeypatch)


def test_workflow_postgres(monkeypatch, postgres):
    workflow(monkeypatch)
