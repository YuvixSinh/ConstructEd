"""Run an isolated browser smoke test. Requires Playwright and an installed browser."""
import argparse
import socket
import threading
import time
from datetime import date, timedelta
from pathlib import Path

import uvicorn


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", default="msedge", help="Playwright Chromium channel, or bundled")
    parser.add_argument("--screenshots", type=Path, help="Optional output directory for screenshots")
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright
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
        if args.screenshots:
            args.screenshots.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as playwright:
            options = {} if args.channel == "bundled" else {"channel": args.channel}
            browser = playwright.chromium.launch(headless=True, **options)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))

            def shot(name):
                if args.screenshots:
                    page.screenshot(path=str(args.screenshots / f"{name}.png"), full_page=True, animations="disabled")

            page.goto(f"http://127.0.0.1:{port}", wait_until="networkidle")
            page.locator("#welcome-name").fill("Nova")
            page.locator("#create-bot").click()
            page.locator(".bot-menu summary").click()
            page.locator("#rename-bot").click()
            page.locator("#rename-bot-name").fill("Study Bot")
            page.locator("#rename-bot-confirm").click()
            page.locator("#header-bot-name").filter(has_text="Study Bot").wait_for()
            page.locator(".bot-menu summary").click()
            page.locator("#reset-memory").click()
            page.locator("#reset-memory-cancel").click()
            page.locator("#topic").fill("Adding fractions")
            page.locator("#setup-materials").click()
            page.locator("#materials-title").fill("Fractions chapter")
            page.locator("#materials-text").fill("A denominator names equal parts. Add numerators when denominators match.")
            page.locator("#materials-save").click()
            page.get_by_text("Reference saved.").wait_for()
            page.get_by_role("button", name="Practice", exact=True).click()
            page.locator("#check-consent").check()
            page.locator("#check-create").click()
            page.locator("#check-form").wait_for()
            for index in range(5):
                page.locator(f'input[name="q{index}"]').nth(index % 4).check()
            page.locator("#check-submit").click()
            page.get_by_text("5 / 5 correct").wait_for()
            page.locator("#check-back").click()
            page.locator("#materials-back").click()
            shot("home")
            page.locator("#topic-form button[type=submit]").click()
            page.locator("#begin").click()
            page.locator("#text").fill("A denominator names equal parts.")
            page.locator("#send").click()
            page.locator("#log").get_by_text("Could you give me an example?").wait_for()
            shot("teaching")
            page.locator("#ready").click()
            page.locator("#reflection-text").fill("A denominator names equal parts.")
            page.locator("#save-reflection").click()
            page.locator("#quick-excerpts summary").wait_for()
            shot("recall")
            page.locator("#quick-again").click()
            page.locator("#review-start").click()
            page.locator("#review-prompt").wait_for()
            page.locator("#review-reveal").click()
            page.locator("#review-revealed").wait_for()
            page.locator("[data-rating=good]").click()
            page.locator("#review-empty").wait_for()
            shot("review")
            page.locator("#review-home").click()
            page.get_by_text("Browse ideas and links as text").click()
            page.locator(".brain-browser input").fill("denominator")
            page.locator(".brain-idea-list").get_by_text("A denominator names equal parts.").wait_for()
            page.get_by_text("Browse ideas and links as text").click()
            if page.locator(".brain-controls").is_visible():
                page.get_by_role("button", name="Pause animation").click()
                page.emulate_media(reduced_motion="reduce")
                page.get_by_text("Reduced motion is on.", exact=False).wait_for()
                page.emulate_media(reduced_motion="no-preference")
            page.locator("#plan-open").click()
            page.locator("#plan-exam-date").fill((date.today() + timedelta(days=14)).isoformat())
            page.locator("#plan-minutes").select_option("10")
            page.locator("#plan-save").click()
            page.locator(".plan-day").first.wait_for()
            shot("plan")
            page.locator(".plan-item button", has_text="Review").first.click()
            page.get_by_text("Planned review", exact=False).wait_for()
            page.locator("#review-reveal").click()
            page.locator("#review-revealed").wait_for()
            page.locator("[data-rating=good]").click()
            page.get_by_text("Review saved", exact=True).wait_for()
            page.locator("#review-home").click()
            page.locator("#screen-study-plan").wait_for()
            page.locator("#plan-back").click()
            page.locator("#feedback-open").click()
            page.locator("#feedback-usefulness").select_option("4")
            page.locator("#feedback-reuse").select_option("yes")
            page.locator("#feedback-price").select_option("gbp_1_3")
            page.locator("#feedback-barrier").select_option("accuracy")
            page.locator("#feedback-save").click()
            page.get_by_text("Feedback saved. Thank you.").wait_for()
            page.locator("#feedback-back").click()
            page.locator("#feedback-open").click()
            page.get_by_text("Your saved feedback is shown.").wait_for()
            page.locator("#feedback-delete").click()
            page.get_by_text("Saved feedback removed.").wait_for()
            page.locator("#feedback-back").click()
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(300)
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                raise AssertionError("Mobile home has horizontal overflow.")
            shot("mobile")
            page.locator("#plan-open").click()
            page.locator(".plan-day").first.wait_for()
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                raise AssertionError("Mobile revision plan has horizontal overflow.")
            page.locator("#plan-back").click()
            page.locator("#topic-form button[type=submit]").click()
            page.locator("#begin").click()
            page.locator("#tab-draw").click()
            canvas = page.locator("#canvas")
            canvas.scroll_into_view_if_needed()
            bounds = canvas.bounding_box()
            if not bounds:
                raise AssertionError("Mobile drawing surface is unavailable.")
            page.mouse.move(bounds["x"] + bounds["width"] * .25, bounds["y"] + bounds["height"] * .5)
            page.mouse.down()
            page.mouse.move(bounds["x"] + bounds["width"] * .75, bounds["y"] + bounds["height"] * .5, steps=8)
            page.mouse.up()
            page.locator("#undo").click()
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                raise AssertionError("Mobile drawing has horizontal overflow.")
            shot("mobile-drawing")
            page.locator("#tab-chat").click()
            if errors:
                raise AssertionError(f"Browser errors: {errors}")
            fallback = page.context.new_page()
            fallback.add_init_script("""const original = HTMLCanvasElement.prototype.getContext;
              HTMLCanvasElement.prototype.getContext = function(kind, ...args) {
                return /^(webgl2?|experimental-webgl)$/.test(kind) ? null : original.call(this, kind, ...args);
              };""")
            fallback.goto(f"http://127.0.0.1:{port}", wait_until="networkidle")
            fallback.get_by_text("Browse ideas and links as text").click()
            fallback.locator(".brain-browser input").fill("denominator")
            fallback.locator(".brain-idea-list").get_by_text("A denominator names equal parts.").wait_for()
            fallback.close()
            browser.close()
            print("Study UI smoke passed on desktop and mobile.")
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        listener.close()


if __name__ == "__main__":
    main()
