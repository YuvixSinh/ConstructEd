"""Topic notes expose only the selected profile's stored teaching evidence."""
from uuid import uuid4

from fastapi.testclient import TestClient

from app import main, memory
from app.models import Belief, Change, Message, Session


def test_topic_notes_retrieve_canonical_topic_and_evidence_without_crossing_levels_or_profiles():
    profile, other = str(uuid4()), str(uuid4())
    bot = memory.ensure_bot(profile, "Nova")
    memory.ensure_bot(other, "Orbit")
    change = Change(message_id="m1", op="add", after="Common denominators name equal parts.",
                    evidence_type="reason", quote="equal parts")
    session = Session(profile_id=profile, bot_id=bot["bot_id"], bot_name="Nova", topic="Fractions",
                      subject="maths", level="standard",
                      notebook=[Belief(id="b1", text="Common denominators name equal parts.",
                                       origin="taught", source_message_id="m1", history=[change]),
                                Belief(id="b2", text="Starting idea", origin="starting")],
                      messages=[Message(id="m1", role="teacher", text="They name equal parts.")])
    memory.remember(session)
    with TestClient(main.app) as client:
        def notes(who, topic="adding fractions", level="standard"):
            response = client.get(f"/api/profiles/{who}/bot/notes", params={
                "subject": "maths", "level": level, "topic": topic,
            })
            assert response.status_code == 200
            return response.json()

        result = notes(profile)
        assert (result["topic"], result["subject"], result["level"]) == ("Fractions", "maths", "standard")
        assert len(result["notes"]) == 1
        note = result["notes"][0]
        assert (note["id"], note["status"], note["origin"], note["source_message_id"]) == ("b1", "active", "taught", "m1")
        assert note["history"][0]["quote"] == "equal parts"
        assert notes(profile, level="challenge")["notes"] == []
        assert notes(profile, topic="Differentiation")["notes"] == []
        assert notes(other)["notes"] == []
