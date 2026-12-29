from uuid import uuid4

from fastapi.testclient import TestClient

from app import main, memory
from tests.test_postgres_storage import postgres, postgres_url


def exercise_links():
    profile, other = str(uuid4()), str(uuid4())
    path = f"/api/profiles/{profile}/bot/topic-links"
    query = "?topic=Fractions&subject=maths&level=standard"
    body = {"title": " Fraction practice ", "kind": "practice_questions",
            "url": "https://example.org/fractions/questions.pdf"}
    with TestClient(main.app) as client:
        assert client.get(path + query).json() == {"links": []}
        created = client.post(path + query, json=body)
        assert created.status_code == 201
        link = created.json()["link"]
        assert link["title"] == "Fraction practice" and link["version"] == 1
        assert client.get(path + query).json()["links"] == [link]
        assert client.get(f"/api/profiles/{other}/bot/topic-links" + query).json()["links"] == []
        assert client.get(path + "?topic=Cells&subject=biology&level=standard").json()["links"] == []
        ident = link["id"]
        edit = {**body, "title": "New title", "version": 1}
        updated = client.put(f"{path}/{ident}", json=edit)
        assert updated.status_code == 200 and updated.json()["link"]["version"] == 2
        assert client.put(f"{path}/{ident}", json=edit).status_code == 409
        assert client.delete(f"{path}/{ident}?version=1").status_code == 409
        assert client.delete(f"{path}/{ident}?version=2").status_code == 200
        assert client.get(path + query).json()["links"] == []
        for url in ("http://example.org", "javascript:alert(1)", "https://user:pass@example.org"):
            assert client.post(path + query, json={**body, "url": url}).status_code == 422


def test_personal_topic_links():
    exercise_links()


def test_postgres_personal_topic_links(postgres):
    exercise_links()
