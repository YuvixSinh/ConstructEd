"""Authored practice is locally marked, repeatable and included in profile lifecycle."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import authored_practice, main, memory
from tests.test_postgres_storage import postgres, postgres_url


def test_bank_has_unique_ids_and_valid_answers():
    bank = authored_practice.bank()
    assert bank["version"] == 1 and bank["topics"]
    assert len({topic["id"] for topic in bank["topics"]}) == len(bank["topics"])
    for topic in bank["topics"]:
        questions = topic["questions"]
        meta = authored_practice._metadata(topic)
        assert meta["subject"] == "maths" and meta["level"] in ("standard", "challenge")
        assert meta["sections"] and sum(s["question_count"] for s in meta["sections"]) == len(questions)
        assert questions and len({q["id"] for q in questions}) == len(questions)
        for q in questions:
            assert q["prompt"] and q["explanation"] and q["section"]
            assert 2 <= len(q["options"]) <= 16 and len(set(q["options"])) == len(q["options"])
            assert 0 <= q["correct_index"] < len(q["options"])


def check_multiple_banks():
    topics = authored_practice.bank()["topics"]
    assert {(t["topic"] if "topic" in t else t["title"], t.get("level_key", "challenge")) for t in topics} >= {
        ("Differentiation", "challenge"), ("Fractions", "standard"), ("Linear equations", "standard")}
    profile, attempt = str(uuid4()), str(uuid4())
    with TestClient(main.app) as client:
        catalogue = client.get("/api/authored-practice/catalogue").json()["topics"]
        assert len(catalogue) == len(topics)
        differentiation = next(t for t in catalogue if t["topic"] == "Differentiation")
        assert "derivatives" in differentiation["aliases"]
        for index, topic in enumerate(topics):
            ident = topic["id"]
            section = authored_practice._sections(topic)[0]["id"]
            selected = authored_practice._questions(topic, section)
            public = client.get(f"/api/authored-practice/{ident}", params={"section": section}).json()
            assert public["id"] == ident and public["sources"]
            assert [q["id"] for q in public["questions"]] == [q["id"] for q in selected]
            path = f"/api/profiles/{profile}/authored-practice/{ident}/attempts"
            body = {"attempt_id": attempt, "section_id": section, "answers": [
                {"question_id": q["id"], "option_index": q["correct_index"]} for q in selected]}
            if index:
                assert client.get(path).json()["attempts"] == []
                assert client.get(path + "/" + attempt).status_code == 404
                assert client.post(path, json=body).status_code == 409
                body["attempt_id"] = str(uuid4())
            response = client.post(path, json=body)
            assert response.status_code == 200 and response.json()["score"] == len(selected)
            assert len(client.get(path).json()["attempts"]) == 1


def test_multiple_banks_are_independent():
    check_multiple_banks()


def test_multiple_banks_are_independent_postgres(postgres):
    check_multiple_banks()


def check_workflow():
    topic = authored_practice.bank()["topics"][0]
    topic_id = topic["id"]
    profile, other, attempt = str(uuid4()), str(uuid4()), str(uuid4())
    section = authored_practice._sections(topic)[0]["id"]
    selected = authored_practice._questions(topic, section)
    body = {"attempt_id": attempt, "section_id": section,
            "answers": [{"question_id": q["id"], "option_index": q["correct_index"]} for q in selected]}
    path = f"/api/profiles/{profile}/authored-practice/{topic_id}/attempts"
    with TestClient(main.app) as client, ThreadPoolExecutor(max_workers=4) as pool:
        catalogue = client.get("/api/authored-practice/catalogue")
        assert catalogue.status_code == 200
        meta = catalogue.json()["topics"][0]
        assert meta["subject"] == "maths" and meta["level"] == "challenge" and meta["sections"]
        response = client.get(f"/api/authored-practice/{topic_id}", params={"section": section})
        assert response.status_code == 200
        public = response.json()["questions"]
        assert len(public) == len(selected) and all(set(q) == {"id", "prompt", "options"} for q in public)
        assert client.get(f"/api/authored-practice/{topic_id}", params={"section": "missing"}).status_code == 404
        assert client.post(path, json={**body, "answers": body["answers"][:-1]}).status_code == 422
        assert client.post(path, json={**body, "answers": [body["answers"][0]] * len(selected)}).status_code == 422
        invalid = [{**a, "option_index": 15} for a in body["answers"]]
        assert client.post(path, json={**body, "answers": invalid}).status_code == 422
        results = [f.result(10) for f in [pool.submit(client.post, path, json=body) for _ in range(4)]]
        assert all(r.status_code == 200 for r in results)
        result = results[0].json()
        assert all(r.json() == result for r in results)
        assert result["score"] == result["total"] == len(selected)
        assert all(r["correct"] and r["explanation"] for r in result["results"])
        changed = {**body, "answers": [dict(a) for a in body["answers"]]}
        changed["answers"][0]["option_index"] = (changed["answers"][0]["option_index"] + 1) % len(selected[0]["options"])
        assert client.post(path, json=changed).status_code == 409
        assert client.post(path, json={**body, "section_id": None}).status_code == 409
        assert len(client.get(path).json()["attempts"]) == 1
        assert client.get(path + "/" + attempt).json() == result
        assert client.get(path.replace(profile, other) + "/" + attempt).status_code == 404
        review = client.get(path + "/" + attempt + "/review")
        assert review.status_code == 200
        assert review.json()["result"] == result
        assert review.json()["answers"] == {a["question_id"]: a["option_index"] for a in body["answers"]}
        assert client.get(path.replace(profile, other) + "/" + attempt + "/review").status_code == 404
        wrong = client.post(path, json={**changed, "attempt_id": str(uuid4())}).json()
        assert wrong["score"] == len(selected) - 1 and not wrong["results"][0]["correct"]
        wrong_review = client.get(path + "/" + wrong["attempt_id"] + "/review").json()
        assert wrong_review["answers"][selected[0]["id"]] == changed["answers"][0]["option_index"]
        assert client.get(path.replace(profile, other)).json()["attempts"] == []
        exported = client.get(f"/api/profiles/{profile}/data").json()
        saved = {r["attempt_id"]: r["result"] for r in exported["memory"]["authored_practice_attempts"]}
        assert saved[attempt] == result
        assert client.post(f"/api/profiles/{profile}/data/delete", json={"confirm": True}).json() == {"ok": True}
        assert client.post(path, json=body).status_code == 410
    with closing(memory.connect()) as db:
        assert not db.execute("SELECT 1 FROM authored_practice_attempts WHERE profile_id=?", (profile,)).fetchone()


def test_authored_practice_sqlite():
    check_workflow()


def test_authored_practice_postgres(postgres):
    check_workflow()
