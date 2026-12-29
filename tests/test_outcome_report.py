from contextlib import closing
from uuid import uuid4

from app import memory
from tools.outcome_report import read, trial_funnel
from tests.test_postgres_storage import postgres, postgres_url


def populate():
    stamp = 2_000_000_000
    with closing(memory.connect()) as db, db:
        for i in range(5):
            profile = str(uuid4())
            db.execute("""INSERT INTO outcome_studies VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                       (profile, "gcse-fractions", "v1", "get_it", '["A","B","C"]', "complete",
                        stamp - 15 * 86400, stamp - 8 * 86400))
            for stage, score, when in (("baseline", 2, 15), ("immediate", 4, 8), ("delayed", 3, 1)):
                db.execute("INSERT INTO outcome_submissions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                           (profile, "gcse-fractions", stage, str(uuid4()), "[]", score, 6, stamp - when * 86400))
            for _ in range(3):
                db.execute("INSERT INTO pilot_trial_sessions VALUES (?, ?, ?)", (profile, str(uuid4()), stamp - 1))
    return stamp


def check_report(result):
    group = result["checks"][0]
    assert group["status"] == "available" and group["enrolled"] == 5
    assert group["followups_due"] == 5
    assert group["stages"]["baseline"]["mean_percent"] == 33.33
    assert group["paired_change_percentage_points"]["delayed"]["mean_change"] == 16.67
    assert result["trial"]["profiles_started_at_least"] == {"one": 5, "two": 5, "three": 5}


def test_sqlite_report():
    stamp = populate()
    with closing(memory.connect()) as db:
        check_report(read(db, stamp))
        assert read(db, stamp, minimum=6)["checks"][0]["status"] == "suppressed"
    assert trial_funnel([1, 2, 3], 5)["status"] == "suppressed"


def test_postgres_report(postgres):
    import psycopg
    from psycopg.rows import dict_row

    stamp = populate()
    with psycopg.connect(postgres, row_factory=dict_row) as db:
        check_report(read(db, stamp, postgres=True))
