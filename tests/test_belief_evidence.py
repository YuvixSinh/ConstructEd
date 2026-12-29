from contextlib import closing
from uuid import uuid4

from fastapi.testclient import TestClient

from app import belief_evidence, brains, main, memory, profile_data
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
