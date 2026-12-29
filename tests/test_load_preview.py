def test_load_preview_returns_current_teaching_schema(monkeypatch):
    from app import main

    monkeypatch.setenv("GETIT_LOAD_PREVIEW", "1")
    monkeypatch.setattr(main, "llm", main.llm)
    from tools.load_preview import LoadModel

    answer = LoadModel().call("teaching_turn", "", "<teacher_message>\nA rule\n</teacher_message>", None)
    assert answer.drawing_needs_confirmation is False
    assert answer.changes[0].new_text == "A rule"
