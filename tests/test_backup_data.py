import sqlite3
from contextlib import closing

import pytest

from tools.backup_data import backup


def test_backup_copies_committed_data_to_new_directory(tmp_path):
    source = tmp_path / "source.sqlite3"
    with closing(sqlite3.connect(source)) as db, db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE sample (value TEXT)")
        db.execute("INSERT INTO sample VALUES ('example')")
        db.commit()
        output = tmp_path / "backup"
        result = backup(output, {"memory": source, "missing": tmp_path / "absent"})
    assert result["databases"] == ["memory"]
    with closing(sqlite3.connect(output / "memory.sqlite3")) as db:
        assert db.execute("SELECT value FROM sample").fetchone()[0] == "example"
    with pytest.raises(FileExistsError):
        backup(output, {"memory": source})
