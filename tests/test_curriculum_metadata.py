"""A matched curriculum entry stays visible throughout a lesson."""
from app import engine, views
from app.models import Exam, Session


def test_prepare_uses_matched_subject_and_public_metadata(monkeypatch):
    match = {"topic": "Differentiation", "focus": "Power rule", "objectives": ["Differentiate powers"],
             "subject": "maths", "level": "challenge", "aliases": [], "source": "https://example.com/curriculum"}
    monkeypatch.setattr(engine.curriculum, "lookup", lambda *args: match)
    monkeypatch.setattr(engine, "write_exam", lambda *args: (Exam(topic="Differentiation", focus="Power rule", curriculum=match,
                                                                  assumed_skills=[], questions=[]), []))
    monkeypatch.setattr(engine, "sit_exam", lambda *args, **kwargs: None)
    session = Session(topic="Differentiation", subject="other", level="challenge")
    engine.prepare(None, session)
    assert session.subject == "maths"
    assert views.public(session)["curriculum"]["objectives"] == ["Differentiate powers"]
    assert views.public(session)["curriculum"]["source"] == match["source"]
