"""Keep test history and catalogue databases isolated from local user data."""
import pytest

from app import brains, curriculum, memory


@pytest.fixture(autouse=True)
def isolated_databases(monkeypatch, tmp_path):
    monkeypatch.setenv("LEARNER_DATABASE_URL", "")
    monkeypatch.setattr(brains, "DB_PATH", tmp_path / "brains.sqlite3")
    monkeypatch.setattr(curriculum, "DB_PATH", tmp_path / "curriculum.sqlite3")
    monkeypatch.setattr(memory, "DB_PATH", tmp_path / "memory.sqlite3")
