from tools.build_reference_scopes import TARGET, render, sources
from app import outcome_bank


def test_reference_scope_sources_match_current_catalogue():
    assert len(sources()) == len(outcome_bank.TOPICS)
    assert TARGET.read_text(encoding="utf-8") == render()
