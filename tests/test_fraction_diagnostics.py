from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from uuid import uuid4

from fastapi.testclient import TestClient

from app import fraction_diagnostics as fd, main, memory, profile_data
from tests.test_postgres_storage import postgres, postgres_url


def test_plans_separate_colliding_hypotheses_and_abstain():
    plan = fd._plan(fd.FIRST, "1/6")
    assert set(plan["candidates"]) == {"multiply", "subtract"}
    assert len(set(plan["predictions"].values())) == 2
    for rule in plan["candidates"]:
        feedback = fd._feedback(plan, plan["predictions"][rule])
        assert feedback["rule"] == rule and feedback["classification"] == "supported"
        assert feedback["prediction"]["expected"] == plan["predictions"][rule]
    unknown = fd._plan(fd.FIRST, "42/13")
    assert unknown["candidates"] == [] and "No known rule" in unknown["reason"]
    assert fd._feedback(unknown, "11/12")["rule"] is None
    assert fd._feedback(plan, "97/99")["classification"] == "not_enough_evidence"
    assert fd._feedback(fd._plan(fd.FIRST, "not sure"), "not sure")["rule"] is None


def test_exact_rationals_and_ambiguous_evidence():
    assert fd._parse(" 10 / 12 ") == fd._parse("5/6")
    assert fd._parse("1/0") is None and fd._parse("1e999999") is None
    plan = {"candidates": ["multiply", "subtract"], "predictions": {"multiply": "1/2", "subtract": "1/2"},
            "reason": "Selected for contrast."}
    feedback = fd._feedback(plan, "2/4")
    assert feedback["classification"] == "not_enough_evidence" and feedback["rule"] is None


def workflow():
    profile, other, attempt = str(uuid4()), str(uuid4()), str(uuid4())
    base = f"/api/profiles/{profile}/fraction-diagnostics"
    path = base + "/" + attempt
    with TestClient(main.app) as client, ThreadPoolExecutor(max_workers=4) as pool:
        first = client.post(base, json={"attempt_id": attempt}).json()
        assert first["status"] == "first" and first["question"] == first["first_question"]
        assert first["worked_examples"] is None
        assert first["feedback"] is None and "predictions" not in first
        assert client.post(base, json={"attempt_id": attempt}).json() == first
        assert client.get(path.replace(profile, other)).status_code == 404
        assert client.post(path + "/answer", json={"stage": "followup", "answer": "1/2"}).status_code == 409
        assert client.post(path + "/assisted").status_code == 409
        assert client.post(path + "/answer", json={"stage": "assisted", "answer": "1/2"}).status_code == 409
        assert client.post(path + "/answer", json={"stage": "first", "answer": "  "}).status_code == 422
        pair = tuple(first["question"][key] for key in ("left", "right"))
        first_answer = str(fd._predict("add_parts", pair))
        body = {"stage": "first", "answer": first_answer}
        replies = [f.result(15) for f in [pool.submit(client.post, path + "/answer", json=body) for _ in range(4)]]
        assert all(r.status_code == 200 for r in replies)
        followup = replies[0].json()
        assert all(r.json() == followup for r in replies)
        assert followup["status"] == "followup" and followup["first_answer"] == first_answer
        assert followup["feedback"] is None and "candidates" not in followup
        assert client.post(path + "/answer", json={**body, "answer": "unsure"}).status_code == 409
        plan = fd._plan(pair, first_answer)
        second = {"stage": "followup", "answer": plan["predictions"]["add_parts"]}
        complete = client.post(path + "/answer", json=second).json()
        assert complete["status"] == "complete" and complete["question"] is None
        assert complete["feedback"]["rule"] == "add_parts"
        assert complete["feedback"]["selection_reason"] and complete["feedback"]["prediction"]
        assert client.post(path + "/answer", json=second).json() == complete
        assisted = client.post(path + "/assisted").json()
        assert assisted["assisted_question"] and assisted["assisted_hint"]
        assert client.post(path + "/assisted").json() == assisted
        q = assisted["assisted_question"]
        from fractions import Fraction
        answer = str(Fraction(q["left"]) + Fraction(q["right"]))
        retry = {"stage": "assisted", "answer": answer}
        final = client.post(path + "/answer", json=retry).json()
        assert final["assisted_result"]["correct"] and final["assisted_answer"] == answer
        assert final["first_answer"] == first_answer and final["followup_answer"] == second["answer"]
        assert final["first_question"] == first["question"] and final["followup_question"] == followup["question"]
        assert final["worked_examples"]["first"]["answer"] == str(fd._predict("correct_addition", pair))
        assert final["feedback"] == complete["feedback"]
        assert client.post(path + "/answer", json=retry).json() == final
        assert client.post(path + "/answer", json={**retry, "answer": "0"}).status_code == 409
        assert client.get(path).json() == final
        exported = profile_data.export(profile)["memory"]
        assert len(exported["fraction_diagnostics"]) == len(exported["fraction_diagnostic_assistance"]) == 1
        assert profile_data.delete(profile)["ok"]
        with closing(memory.connect()) as db:
            for table in ("fraction_diagnostics", "fraction_diagnostic_assistance"):
                assert db.execute(f"SELECT COUNT(*) FROM {table} WHERE profile_id=?", (profile,)).fetchone()[0] == 0


def test_workflow():
    workflow()


def test_workflow_postgres(postgres):
    workflow()


def test_no_known_rule_and_correct_equivalent_answers():
    profile = str(uuid4())
    base = f"/api/profiles/{profile}/fraction-diagnostics"
    with TestClient(main.app) as client:
        for correct in (False, True):
            attempt = str(uuid4())
            created = client.post(base, json={"attempt_id": attempt}).json()
            pair = tuple(created["question"][key] for key in ("left", "right"))
            first = str(fd._predict("correct_addition", pair)) if correct else "not sure"
            path = base + "/" + attempt + "/answer"
            followup = client.post(path, json={"stage": "first", "answer": first}).json()
            pair2 = tuple(followup["question"][key] for key in ("left", "right"))
            second = str(fd._predict("correct_addition", pair2))
            result = client.post(path, json={"stage": "followup", "answer": second}).json()
            assert result["feedback"]["rule"] == ("correct_addition" if correct else None)


def test_new_diagnostics_use_distinct_first_questions():
    base = f"/api/profiles/{uuid4()}/fraction-diagnostics"
    with TestClient(main.app) as client:
        questions = [client.post(base, json={"attempt_id": str(uuid4())}).json()["question"] for _ in range(20)]
    assert len({(q["left"], q["right"]) for q in questions}) == len(questions)


def history_workflow():
    profile, other = str(uuid4()), str(uuid4())
    base = f"/api/profiles/{profile}/fraction-diagnostics"
    ids = [str(uuid4()) for _ in range(7)]
    with TestClient(main.app) as client:
        for attempt in ids:
            assert client.post(base, json={"attempt_id": attempt}).status_code == 200
        client.post(base.replace(profile, other), json={"attempt_id": str(uuid4())})
        # Equal timestamps exercise the cursor's stable secondary ordering.
        with closing(memory.connect()) as db, db:
            db.execute("UPDATE fraction_diagnostics SET created_at=? WHERE profile_id=?", (12345.0, profile))
        seen, cursor = [], None
        while True:
            params = {"limit": 2, **({"before": cursor} if cursor else {})}
            response = client.get(base, params=params)
            assert response.status_code == 200
            page = response.json()
            seen.extend(item["id"] for item in page["items"])
            assert all(item["status"] == "first" and item["first_question"] for item in page["items"])
            cursor = page["next_before"]
            if not cursor:
                break
        assert seen == sorted(ids, reverse=True)
        assert client.get(base, params={"before": str(uuid4())}).status_code == 404
        assert client.get(base, params={"limit": 51}).status_code == 422
        assert client.get(base.replace(profile, other), params={"before": ids[0]}).status_code == 404
        profile_data.delete(profile)
        profile_data.delete(other)


def test_history():
    history_workflow()


def test_history_postgres(postgres):
    history_workflow()
