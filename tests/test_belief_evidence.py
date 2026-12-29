from contextlib import closing
import time
from uuid import uuid4

from fastapi.testclient import TestClient

from app import belief_evidence, brains, learning_progress, main, memory, profile_data, study_plan
from datetime import date, timedelta
from app.llm import LLMError
from app.models import Belief, Change, Message, Session
from tests.test_postgres_storage import postgres, postgres_url


def seed():
    profile = str(uuid4())
    bot = memory.ensure_bot(profile)["bot_id"]
    lesson = Session(profile_id=profile, bot_id=bot, topic="Fractions", subject="maths", level="standard")
    lesson.messages = [Message(id="m1", lesson_id=lesson.brain_id, role="teacher", text="A fraction describes part of a whole.")]
    lesson.notebook = [Belief(id="b1", text="A fraction describes part of a whole.", origin="taught",
                              source_message_id="m1", history=[Change(message_id="m1", op="add", evidence_type="rule",
                              after="A fraction describes part of a whole.", quote="part of a whole")])]
    brains.save(lesson)
    memory.remember(lesson)
    return profile, lesson


class Model:
    def __init__(self):
        self.calls = []

    def call(self, role, instructions, content, schema):
        self.calls.append(role)
        if role == "belief_repair":
            return schema(prompt="What fraction of eight objects are three objects?", expected_answer="3/8",
                          criteria=["Identifies three parts", "Uses eight as the whole"])
        return schema(classification="not_enough_evidence", explanation="The reasoning is unclear.",
                      next_step="Explain the numerator and denominator.")


def workflow(monkeypatch):
    profile, lesson = seed()
    model = Model()
    monkeypatch.setattr(main, "llm", model)
    base = f"/api/profiles/{profile}/bot/belief-evidence/b1"
    query = "?topic=Fractions&subject=maths&level=standard"
    with TestClient(main.app) as client:
        evidence = client.get(base + query).json()
        source = evidence["changes"][0]["source"]
        assert source == {"brain_id": lesson.brain_id, "message_id": "m1", "quote": "part of a whole", "kind": "message"}
        turn = f"/api/profiles/{profile}/bot/belief-turns/{lesson.brain_id}/m1"
        assert client.get(turn).json()["text"] == lesson.messages[0].text
        assert client.get(turn.replace(profile, str(uuid4()))).status_code == 404
        fingerprint = evidence["belief"]["fingerprint"]
        request = {"attempt_id": str(uuid4()), "fingerprint": fingerprint, "consent": True}
        path = base + "/repair-checks"
        assert client.post(path + query, json={**request, "consent": False}).status_code == 422
        ready = client.post(path + query, json=request).json()
        assert ready["status"] == "ready" and ready["expected_answer"] is None
        assert client.post(path + query, json=request).json() == ready
        answer_path = path + "/" + request["attempt_id"] + "/answer" + query
        result = client.post(answer_path, json={"answer": "I am not sure"}).json()
        assert result["status"] == "answered" and result["feedback"]["classification"] == "not_enough_evidence"
        assert result["expected_answer"] == "3/8"
        assert client.post(answer_path, json={"answer": "I am not sure"}).json() == result
        assert client.post(answer_path, json={"answer": "3/8"}).status_code == 409
        assert model.calls == ["belief_repair", "belief_repair_mark"]
        assert len(client.get(path + query).json()["attempts"]) == 1
        # An updated belief requires a new evidence fingerprint.
        lesson.notebook[0].text = "A fraction can represent a division."
        memory.remember(lesson)
        assert client.post(path + query, json={**request, "attempt_id": str(uuid4())}).status_code == 409
        assert profile_data.export(profile)["memory"]["belief_repair_checks"]
        assert client.post(f"/api/profiles/{profile}/bot/reset").status_code == 200
        with closing(memory.connect()) as db:
            assert db.execute("SELECT COUNT(*) FROM belief_repair_checks WHERE profile_id=?", (profile,)).fetchone()[0] == 0


def test_belief_evidence(monkeypatch):
    workflow(monkeypatch)


def test_belief_evidence_postgres(monkeypatch, postgres):
    workflow(monkeypatch)


def test_exact_evidence_and_learner_corrections(monkeypatch):
    profile, _ = seed()

    class EvidenceModel(Model):
        def call(self, role, instructions, content, schema):
            if role == "belief_repair":
                self.calls.append(role)
                return schema(prompt=f"What fraction does this group represent, example {len(self.calls)}?",
                              expected_answer="3/8", criteria=["Identifies three parts", "Uses eight as the whole"])
            return schema(classification="supported", explanation="The answer names the whole.",
                          next_step="Try a new example.", evidence_quote=self.quote)

    model = EvidenceModel()
    model.quote = "three of eight"
    monkeypatch.setattr(main, "llm", model)
    base = f"/api/profiles/{profile}/bot/belief-evidence/b1"
    query = "?topic=Fractions&subject=maths&level=standard"
    with TestClient(main.app) as client:
        fingerprint = client.get(base + query).json()["belief"]["fingerprint"]
        ident = str(uuid4())
        path = base + "/repair-checks"
        client.post(path + query, json={"attempt_id": ident, "fingerprint": fingerprint, "consent": True})
        correction_path = path + f"/{ident}/corrections" + query
        correction = {"correction_id": str(uuid4()), "text": "I meant the numerator counts the selected parts."}
        assert client.post(correction_path, json=correction).status_code == 409
        result = client.post(path + f"/{ident}/answer" + query, json={"answer": "It is three of eight."}).json()
        assert result["feedback"]["evidence_quote"] == "three of eight"
        saved = client.post(correction_path, json=correction).json()
        assert saved["feedback"]["learner_corrections"][0]["text"] == correction["text"]
        assert client.post(correction_path, json=correction).json() == saved
        assert client.post(correction_path, json={**correction, "text": "Different"}).status_code == 409
        assert client.get(path + query).json()["attempts"][0] == saved
        model.quote = "a phrase not in the answer"
        other = str(uuid4())
        client.post(path + query, json={"attempt_id": other, "fingerprint": fingerprint, "consent": True})
        uncertain = client.post(path + f"/{other}/answer" + query, json={"answer": "It is three of eight."}).json()
        assert uncertain["feedback"]["classification"] == "not_enough_evidence"
        assert uncertain["feedback"]["evidence_quote"] is None
        assert profile_data.export(profile)["memory"]["belief_repair_checks"]


def test_untraceable_quote_is_not_shown():
    profile, lesson = seed()
    lesson.notebook[0].history[0].message_id = "missing"
    memory.remember(lesson)
    result = belief_evidence.evidence(profile, "b1", "Fractions", "maths", "standard", None)
    assert result["changes"][0]["source"] is None


def test_revised_belief_links_to_original_correction():
    profile, lesson = seed()
    lesson.messages.append(Message(id="m3", lesson_id=lesson.brain_id, role="teacher",
                                   text="A fraction can also represent division."))
    correction = Change(message_id="m3", op="replace", evidence_type="rule", quote="represent division",
                        before=lesson.notebook[0].text, after="A fraction can represent division.")
    lesson.notebook[0].status = "replaced"
    lesson.notebook[0].replaced_by = "b2"
    lesson.notebook[0].history.append(correction)
    lesson.notebook.append(Belief(id="b2", text=correction.after, origin="taught", source_message_id="m3", history=[correction]))
    brains.save(lesson)
    memory.remember(lesson)
    old = belief_evidence.evidence(profile, "b1", "Fractions", "maths", "standard", None)
    new = belief_evidence.evidence(profile, "b2", "Fractions", "maths", "standard", None)
    assert old["belief"]["replaced_by"] == "b2"
    assert new["changes"][0]["before"] == old["belief"]["text"]
    assert new["changes"][0]["source"]["message_id"] == "m3"


def test_failed_and_repeated_generation_can_be_retried(monkeypatch):
    profile, _ = seed()
    base = f"/api/profiles/{profile}/bot/belief-evidence/b1"
    query = "?topic=Fractions&subject=maths&level=standard"
    model = Model()
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client:
        fingerprint = client.get(base + query).json()["belief"]["fingerprint"]
        body = {"attempt_id": str(uuid4()), "fingerprint": fingerprint, "consent": True}
        path = base + "/repair-checks" + query
        original = model.call
        def unavailable(*args):
            raise LLMError("Provider unavailable")
        monkeypatch.setattr(model, "call", unavailable)
        assert client.post(path, json=body).status_code == 503
        monkeypatch.setattr(model, "call", original)
        assert client.post(path, json=body).status_code == 200
        second = {**body, "attempt_id": str(uuid4())}
        assert client.post(path, json=second).status_code == 502  # identical question rejected
        assert len(client.get(base + "/repair-checks" + query).json()["attempts"]) == 1


def followup_workflow(monkeypatch):
    profile, _ = seed()
    class FollowupModel(Model):
        def call(self, role, instructions, content, schema):
            if role == "belief_repair":
                self.calls.append(role)
                return schema(prompt=f"What fraction is three of {8 + len(self.calls)}?", expected_answer="3/9",
                              criteria=["Counts selected parts", "Identifies the whole"])
            return super().call(role, instructions, content, schema)
    model = FollowupModel()
    monkeypatch.setattr(main, "llm", model)
    base = f"/api/profiles/{profile}/bot/belief-evidence/b1"
    query = "?topic=Fractions&subject=maths&level=standard"
    with TestClient(main.app) as client:
        fingerprint = client.get(base + query).json()["belief"]["fingerprint"]
        path = base + "/repair-checks"
        parent, child = str(uuid4()), str(uuid4())
        body = {"attempt_id": parent, "fingerprint": fingerprint, "consent": True}
        assert client.post(path + query, json=body).status_code == 200
        answered = client.post(path + f"/{parent}/answer" + query, json={"answer": "three of eight"}).json()
        assert answered["followup_due_at"] == answered["answered_at"] + belief_evidence.FOLLOWUP_DELAY
        followup = {**body, "attempt_id": child, "followup_of": parent}
        assert client.post(path + query, json=followup).status_code == 409
        with closing(memory.connect()) as db, db:
            db.execute("UPDATE belief_repair_checks SET answered_at=? WHERE profile_id=? AND attempt_id=?",
                       (time.time() - belief_evidence.FOLLOWUP_DELAY - 1, profile, parent))
        due = learning_progress.overview(profile)["belief_followups"]
        assert len(due) == 1 and due[0]["belief_id"] == "b1" and due[0]["attempt_id"] == parent
        today = date.today()
        plan = study_plan.set_plan(profile, study_plan.PlanSettings(exam_date=today + timedelta(days=14), daily_minutes=15), today)
        assert any(item["kind"] == "belief" for day in plan["days"] for item in day["items"] if "kind" in item)
        assert client.post(path + query, json={**followup, "consent": False}).status_code == 422
        ready = client.post(path + query, json=followup).json()
        assert ready["followup_of"] == parent and ready["question"]["prompt"] != answered["question"]["prompt"]
        assert client.post(path + query, json=followup).json() == ready
        assert client.post(path + query, json={**followup, "attempt_id": str(uuid4())}).status_code == 409
        assert len(learning_progress.overview(profile)["belief_followups"]) == 1
        result = client.post(path + f"/{child}/answer" + query, json={"answer": "three of nine"}).json()
        assert result["followup_due_at"] is None and result["followup_of"] == parent
        assert not learning_progress.overview(profile)["belief_followups"]
        history = {a["attempt_id"]: a for a in client.get(path + query).json()["attempts"]}
        assert history[parent]["followup_id"] == child and history[child] == result
        assert client.post(path + query, json={**followup, "attempt_id": str(uuid4()), "followup_of": child}).status_code == 409
        exported = profile_data.export(profile)["memory"]
        assert exported["belief_repair_followups"][0]["child_id"] == child
        assert profile_data.delete(profile)["ok"]
        with closing(memory.connect()) as db:
            assert db.execute("SELECT COUNT(*) FROM belief_repair_followups WHERE profile_id=?", (profile,)).fetchone()[0] == 0


def test_delayed_followup(monkeypatch):
    followup_workflow(monkeypatch)


def test_delayed_followup_postgres(monkeypatch, postgres):
    followup_workflow(monkeypatch)


def test_changed_evidence_with_same_text_retires_reminder(monkeypatch):
    profile, lesson = seed()
    monkeypatch.setattr(main, "llm", Model())
    base = f"/api/profiles/{profile}/bot/belief-evidence/b1"
    query = "?topic=Fractions&subject=maths&level=standard"
    with TestClient(main.app) as client:
        digest = client.get(base + query).json()["belief"]["fingerprint"]
        ident = str(uuid4())
        path = base + "/repair-checks"
        client.post(path + query, json={"attempt_id": ident, "fingerprint": digest, "consent": True})
        client.post(path + f"/{ident}/answer" + query, json={"answer": "3/8"})
        with closing(memory.connect()) as db, db:
            db.execute("UPDATE belief_repair_checks SET answered_at=? WHERE profile_id=?",
                       (time.time() - belief_evidence.FOLLOWUP_DELAY - 1, profile))
        assert learning_progress.overview(profile)["belief_followups"]
        lesson.notebook[0].history.append(Change(message_id="m2", op="strengthen", evidence_type="reason",
                                                  quote="A fraction", after=lesson.notebook[0].text))
        memory.remember(lesson)
        assert not learning_progress.overview(profile)["belief_followups"]
        assert client.post(path + query, json={"attempt_id": str(uuid4()), "fingerprint": digest,
                                               "consent": True, "followup_of": ident}).status_code == 409
