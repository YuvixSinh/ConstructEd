"""Start and stop the local website from the clickable launchers."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTROL = ROOT / ".local"
STATE = CONTROL / "launcher.json"
STALE_SECONDS = 30
VENV = ROOT / ".venv"


def active_state():
    try:
        if time.time() - STATE.stat().st_mtime > STALE_SECONDS:
            return None
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, ValueError):
        return None


def request_stop():
    state = active_state()
    if not state:
        return False
    (CONTROL / ("stop-" + state["token"])).touch()
    return True


@contextmanager
def launcher_lock():
    CONTROL.mkdir(parents=True, exist_ok=True)
    with (CONTROL / "launcher.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            if lock.tell() == 0:
                lock.write(b"0")
                lock.flush()
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def python_in_venv():
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def setup():
    if sys.version_info < (3, 11):
        raise RuntimeError("Python 3.11 or newer is required.")
    CONTROL.mkdir(parents=True, exist_ok=True)
    if not (ROOT / ".env").exists():
        shutil.copyfile(ROOT / ".env.example", ROOT / ".env")
        print("Created .env. Add your GEMINI_API_KEY there for live lessons.", flush=True)
    python = python_in_venv()
    if not python.exists():
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
    stamp = CONTROL / "requirements.sha256"
    digest = hashlib.sha256((ROOT / "requirements.txt").read_bytes()).hexdigest()
    if not stamp.exists() or stamp.read_text().strip() != digest:
        subprocess.run([str(python), "-m", "pip", "install", "-r", "requirements.txt"], cwd=ROOT, check=True)
        stamp.write_text(digest, encoding="utf-8")
    return python


def serve(port, no_browser):
    import uvicorn

    sys.path.insert(0, str(ROOT))
    with launcher_lock():
        token = uuid.uuid4().hex
        stop = CONTROL / ("stop-" + token)
        temporary = CONTROL / ("launcher-" + token + ".tmp")
        temporary.write_text(json.dumps({"token": token, "port": port}), encoding="utf-8")
        temporary.replace(STATE)
        server = uvicorn.Server(uvicorn.Config("app.main:app", host="127.0.0.1", port=port,
                                              timeout_graceful_shutdown=5))
        done = threading.Event()

        def monitor():
            opened = False
            while not done.wait(0.5):
                if stop.exists():
                    server.should_exit = True
                    return
                try:
                    STATE.touch()
                    if server.started and not opened:
                        opened = True
                        if not no_browser:
                            webbrowser.open(f"http://localhost:{port}")
                except OSError:
                    pass

        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
        try:
            server.run()
        finally:
            done.set()
            thread.join(timeout=2)
            STATE.unlink(missing_ok=True)
            stop.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["start", "stop", "_serve"])
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    os.chdir(ROOT)
    if args.action == "stop":
        if not request_stop():
            print("Get It? is not running.")
            return 0
        for _ in range(40):
            if not STATE.exists():
                print("Get It? stopped.")
                return 0
            time.sleep(0.5)
        print("Shutdown is still in progress. Check the start window.")
        return 1
    port = int(os.getenv("GETIT_PORT", "8000"))
    if not 1 <= port <= 65535:
        raise ValueError("GETIT_PORT must be between 1 and 65535.")
    if args.action == "_serve":
        serve(port, args.no_browser)
        return 0
    state = active_state()
    if state:
        print(f"Get It? is already running at http://localhost:{state['port']}")
        if not args.no_browser:
            webbrowser.open(f"http://localhost:{state['port']}")
        return 0
    python = setup()
    command = [str(python), str(Path(__file__).resolve()), "_serve"]
    if args.no_browser:
        command.append("--no-browser")
    return subprocess.call(command, cwd=ROOT)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Could not start Get It? {exc}", file=sys.stderr)
        sys.exit(1)
