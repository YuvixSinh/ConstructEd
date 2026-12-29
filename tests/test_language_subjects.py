from fastapi.testclient import TestClient
import pytest
from types import SimpleNamespace

from app import curriculum, engine, main, outcome_bank
from app.llm import LLMError
from app.models import Session

LANGUAGES = ("french", "spanish", "german")
LEVELS = ("foundation", "standard", "challenge")


def test_language_catalogue_and_parallel_checks():
    with TestClient(main.app) as client:
        for subject in LANGUAGES:
            for level in LEVELS:
                response = client.get("/api/curriculum", params={"subject": subject, "level": level})
                assert response.status_code == 200
                topics = response.json()["topics"]
                assert len(topics) == 1
                topic = topics[0]["topic"]
                match = curriculum.lookup(topic, subject, level)
                assert match["subject"] == subject and match["objectives"] and match["source"].startswith("https://")
                assert Session(topic=topic, subject=subject, level=level).subject == subject
                ident = next(key for key, item in outcome_bank.TOPICS.items()
                             if (item["subject"], item["level"], item["topic"]) == (subject, level, topic))
                forms = [outcome_bank.questions(ident, form) for form in outcome_bank.FORMS]
                assert all(len(form) == 3 for form in forms)
                assert len({q["prompt"] for form in forms for q in form}) == 9
                assert all(len(set(q["options"])) == 3 and q["explanation"] for form in forms for q in form)


def test_exam_instructions_preserve_target_language_forms():
    class Capture:
        def call(self, role, instructions, context, schema):
            self.instructions = instructions
            return SimpleNamespace(suitable=False, reason="stop")

    model = Capture()
    with pytest.raises(LLMError, match="stop"):
        engine.write_exam(model, "Past tense narration", "standard", "french")
    assert "target-language examples" in model.instructions and "accents" in model.instructions
    with pytest.raises(LLMError, match="stop"):
        engine.write_exam(model, "Fractions", "standard", "maths")
    assert "modern-language assessment" not in model.instructions
