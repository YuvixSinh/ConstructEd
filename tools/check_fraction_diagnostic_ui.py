"""Smoke-test the fractions diagnostic in an isolated preview browser."""
import argparse
import re
import socket
import sys
import threading
import time
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", default="msedge")
    args = parser.parse_args()
    from playwright.sync_api import expect, sync_playwright
    from tests.ui_preview import app

    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(128)
    port = listener.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    thread = threading.Thread(target=lambda: server.run(sockets=[listener]), daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(.1)
        else:
            raise RuntimeError("Preview server did not start.")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, **({} if args.channel == "bundled" else {"channel": args.channel}))
            page = browser.new_page(viewport={"width": 390, "height": 844})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            base = f"http://127.0.0.1:{port}/"
            page.goto(base, wait_until="networkidle")
            page.locator("#welcome-name").fill("Diagnostic")
            page.locator("#create-bot").click()
            # Topic notes stay focused on taught notes and links. Diagnostics
            # are available from the independent-practice activity chooser.
            page.goto(base + "#study-tools/practice/maths/standard/Fractions", wait_until="networkidle")
            page.get_by_role("button", name="Fraction diagnostic").click()
            panel = page.locator(".fraction-diagnostic")
            expect(panel.get_by_role("heading", name="Fraction addition diagnostic")).to_be_visible()
            panel.get_by_role("button", name="Start diagnostic").click()
            expect(panel.get_by_role("heading", name="First answer · unaided")).to_be_visible()
            expect(panel.locator(".fraction-diagnostic-question")).to_have_text(re.compile(r"^\d+/\d+ \+ \d+/\d+$"))
            expect(panel.get_by_role("heading", name="Diagnostic feedback")).to_have_count(0)
            panel.get_by_label("Your answer").fill("2/5")
            panel.get_by_role("button", name="Save answer").click()
            expect(panel.get_by_role("heading", name="Follow-up · unaided")).to_be_visible()
            expect(panel.get_by_role("heading", name="Diagnostic feedback")).to_have_count(0)
            panel.get_by_role("button", name="I'm unsure").click()
            expect(panel.get_by_role("heading", name="Diagnostic feedback")).to_be_visible()
            expect(panel.get_by_text(re.compile(r"^First question · "))).to_be_visible()
            expect(panel.get_by_text(re.compile(r"^Follow-up question · "))).to_be_visible()
            expect(panel.get_by_text("First answer · 2/5", exact=True)).to_be_visible()
            panel.get_by_role("button", name="Try an assisted question").click()
            expect(panel.get_by_text("Write both fractions with a common denominator before adding.")).to_be_visible()
            panel.get_by_label("Your answer").fill("7/12")
            panel.get_by_role("button", name="Save answer").click()
            expect(panel.get_by_role("heading", name="Assisted retry saved")).to_be_visible()
            page.reload(wait_until="networkidle")
            panel.get_by_role("button", name="Resume diagnostic").click()
            expect(panel.get_by_role("heading", name="Assisted retry saved")).to_be_visible()
            expect(panel.get_by_text("First answer · 2/5", exact=True)).to_be_visible()
            panel.get_by_role("button", name="Start a new diagnostic").click()
            expect(panel.get_by_role("heading", name="First answer · unaided")).to_be_visible()
            panel.get_by_text("Earlier diagnostics", exact=True).click()
            history = panel.locator(".fraction-diagnostic-history")
            expect(history.get_by_role("button", name="Open diagnostic")).to_have_count(2)
            history.get_by_role("button", name="Open diagnostic").nth(1).click()
            expect(panel.get_by_role("heading", name="Assisted retry saved")).to_be_visible()
            expect(panel.get_by_text("First answer · 2/5", exact=True)).to_be_visible()
            assert not errors, errors
            browser.close()
        print("Fraction diagnostic browser smoke passed at mobile width.")
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        listener.close()


if __name__ == "__main__":
    main()
