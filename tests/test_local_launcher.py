"""Local start and stop controls only manage the launcher that owns their token."""
import json
import sys
from types import SimpleNamespace

from tools import local_app


def test_stop_targets_current_launcher(tmp_path, monkeypatch):
    monkeypatch.setattr(local_app, "STATE", tmp_path / "launcher.json")
    monkeypatch.setattr(local_app, "CONTROL", tmp_path)
    local_app.STATE.write_text(json.dumps({"token": "current", "port": 8000}))
    assert local_app.request_stop() is True
    assert (tmp_path / "stop-current").exists()


def test_stale_launcher_is_not_stopped(tmp_path, monkeypatch):
    monkeypatch.setattr(local_app, "STATE", tmp_path / "launcher.json")
    monkeypatch.setattr(local_app, "CONTROL", tmp_path)
    local_app.STATE.write_text(json.dumps({"token": "old", "port": 8000}))
    monkeypatch.setattr(local_app, "STALE_SECONDS", -1)
    assert local_app.request_stop() is False
    assert not (tmp_path / "stop-old").exists()


def test_server_can_import_project_when_launched_as_a_script(tmp_path, monkeypatch):
    monkeypatch.setattr(local_app, "CONTROL", tmp_path)
    monkeypatch.setattr(local_app, "STATE", tmp_path / "launcher.json")
    monkeypatch.setattr(sys, "path", [p for p in sys.path if p != str(local_app.ROOT)])

    class Server:
        def __init__(self, config):
            pass

        def run(self):
            assert str(local_app.ROOT) in sys.path

    monkeypatch.setitem(sys.modules, "uvicorn", SimpleNamespace(Config=lambda *a, **k: None, Server=Server))
    local_app.serve(8765, no_browser=True)
