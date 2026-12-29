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
        topics = f"/api/profiles/{profile}/bot/personal-topics?subject=maths&level=standard"
        assert client.get(topics).json()["topics"] == [
            {"topic": "Fractions", "subject": "maths", "level": "standard"}]
        assert client.get(topics.replace(profile, other)).json()["topics"] == []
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
        assert client.get(topics).json()["topics"] == []
        custom = "?topic=My%20custom%20topic&subject=maths&level=standard"
        saved = client.post(path + custom, json=body).json()["link"]
        assert client.get(topics).json()["topics"][0]["topic"] == "My custom topic"
        search = f"/api/profiles/{profile}/bot/topic-search"
        assert client.get(search + "?q=custom").json()["topics"][0]["topic"] == "My custom topic"
        assert client.get(search.replace(profile, other) + "?q=custom").json()["topics"] == []
        assert client.get(search + "?q=%25%25").json()["topics"] == []
        annotation = client.post(f"/api/profiles/{profile}/bot/note-annotations" + custom,
                                 json={"text": "A personal explanation"}).json()["annotation"]
        assert len(client.get(topics).json()["topics"]) == 1
        assert client.delete(f"{path}/{saved['id']}?version=1").status_code == 200
        assert len(client.get(topics).json()["topics"]) == 1
        assert client.delete(f"/api/profiles/{profile}/bot/note-annotations/{annotation['id']}?version=1").status_code == 200
        assert client.get(topics).json()["topics"] == []
        for url in ("http://example.org", "javascript:alert(1)", "https://user:pass@example.org"):
            assert client.post(path + query, json={**body, "url": url}).status_code == 422


def test_personal_topic_links():
    exercise_links()


def test_postgres_personal_topic_links(postgres):
    exercise_links()


def test_existing_links_are_discoverable_after_schema_upgrade():
    import sqlite3
    from app import topic_links

    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        topic_links.initialize(db)
        db.execute("DELETE FROM topic_link_migrations")
        db.execute("INSERT INTO topic_links VALUES (?, ?, ?, ?, ?, ?, 1, 0, 0)",
                   ("link", "profile", "maths:standard:custom topic", "Notes", "revision_notes",
                    "https://example.org/notes.pdf"))
        topic_links.initialize(db)
        row = db.execute("SELECT * FROM topic_link_topics").fetchone()
        assert (row["profile_id"], row["topic"], row["subject"], row["level"]) == (
            "profile", "Custom topic", "maths", "standard")
        topic_links.initialize(db)
        assert db.execute("SELECT COUNT(*) FROM topic_link_topics").fetchone()[0] == 1
