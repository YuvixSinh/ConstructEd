"""Topic suggestions come from the selected curriculum and typed query."""
from fastapi.testclient import TestClient

from app.main import app


def test_search_matches_aliases_and_filters_subject_and_level():
    client = TestClient(app)
    response = client.get("/api/curriculum", params={
        "subject": "maths", "level": "challenge", "q": "deriv",
    })
    assert response.status_code == 200
    topics = response.json()["topics"]
    assert any(t["topic"] == "Differentiation" for t in topics)
    assert all(t["subject"] == "maths" and t["level"] == "challenge" for t in topics)
    assert client.get("/api/curriculum", params={
        "subject": "biology", "level": "challenge", "q": "deriv",
    }).json()["topics"] == []


def test_catalogue_includes_specific_level_topics_and_official_sources():
    client = TestClient(app)
    examples = [
        ("maths", "challenge", "integration"),
        ("biology", "challenge", "mitosis"),
        ("chemistry", "challenge", "equilibrium"),
        ("physics", "challenge", "quantum"),
        ("computing", "standard", "binary search"),
        ("english", "standard", "persuasive writing"),
        ("history", "foundation", "norman conquest"),
        ("geography", "foundation", "rivers"),
    ]
    for subject, level, query in examples:
        response = client.get("/api/curriculum", params={"subject": subject, "level": level, "q": query})
        assert response.status_code == 200
        assert response.json()["topics"], (subject, level, query)
        assert all(t["source"].startswith("https://www.gov.uk/") for t in response.json()["topics"])
