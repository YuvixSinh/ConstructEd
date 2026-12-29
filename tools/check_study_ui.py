"""Run an isolated browser smoke test. Requires Playwright and an installed browser."""
import argparse
import json
import socket
import sys
import threading
import time
from datetime import date, timedelta
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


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
            failed_requests = []
            console_messages = []
            page.on("console", lambda message: console_messages.append(message.text) if message.type == "error" else None)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("response", lambda response: failed_requests.append(f"{response.status} {response.url}")
                    if response.status >= 400 else None)
            page.on("requestfailed", lambda request: failed_requests.append(f"{request.failure} {request.url}"))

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
            turn_ids = []
            def simulate_lost_turn_response(route):
                turn_ids.append(route.request.post_data_json.get("turn_id"))
                if len(turn_ids) == 1:
                    response = route.fetch()
                    assert response.ok, f"Teaching request failed with {response.status}"
                    route.abort()
                else:
                    route.continue_()
            page.route("**/api/sessions/*/messages", simulate_lost_turn_response)
            page.locator("#send").click()
            page.locator("#error").wait_for()
            page.locator("#send").click()
            page.locator("#log").get_by_text("Could you give me an example?").wait_for()
            assert len(turn_ids) == 2 and turn_ids[0] and turn_ids[0] == turn_ids[1]
            page.unroute("**/api/sessions/*/messages", simulate_lost_turn_response)
            for idea in ("The numerator counts the selected equal parts.",
                         "Equivalent fractions have the same value."):
                page.locator("#text").fill(idea)
                page.locator("#send").click()
                page.locator("#send:not([disabled])").wait_for()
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
            page.locator("#notes-toggle").click()
            page.locator("#notes-search").fill("fractions")
            page.locator("#notes-search-results").get_by_role("button", name="Fractions Maths · GCSE", exact=True).wait_for()
            page.locator("#notes-search").fill("")
            page.locator("#notes-tree > details > summary").filter(has_text="Maths").click()
            page.locator("#notes-tree > details[open] > details > summary").filter(has_text="GCSE").click()
            page.get_by_role("button", name="View notes for Fractions", exact=True).click()
            page.locator("#notes-view-title").get_by_text("Fractions", exact=True).wait_for()
            resources = page.locator(".topic-resources")
            resources.get_by_role("heading", name="External revision resources").wait_for()
            fractions_notes = resources.get_by_role("link", name="Basic Fractions", exact=True)
            assert fractions_notes.get_attribute("href").startswith("https://www.savemyexams.com/gcse/maths/")
            assert fractions_notes.get_attribute("target") == "_blank"
            assert resources.get_by_text("Physics & Maths Tutor", exact=False).count() > 0
            page.locator(".source-notes").wait_for()
            practice = page.locator(".topic-practice")
            practice.get_by_text("Open topic practice").click()
            consent = practice.locator(".topic-practice-consent input")
            consent.wait_for()
            assert practice.get_by_role("button", name="Create practice questions").is_disabled()
            consent.check()
            practice.get_by_role("button", name="Create practice questions").click()
            practice.locator(".topic-practice-form fieldset").first.wait_for()
            for index in range(5):
                practice.locator(f'input[name="topic-q{index}"]').nth(index % 4).check()
            practice.get_by_role("button", name="Check answers").click()
            practice.get_by_text("5/5 correct. Result saved.").wait_for()
            shot("notes")
            personal_links = page.locator(".personal-resources")
            personal_links.get_by_text("Add your own resource link").click()
            personal_links.locator("#resource-title").fill("Fraction practice")
            personal_links.locator("#resource-url").fill("https://example.org/fractions/questions.pdf")
            personal_links.locator("#resource-kind").select_option("practice_questions")
            personal_links.get_by_role("button", name="Save resource").click()
            page.get_by_text("Resource saved.").wait_for()
            assert personal_links.get_by_role("link", name="Fraction practice").get_attribute("href") == "https://example.org/fractions/questions.pdf"
            page.locator("#annotation-text").fill("Use the same denominator.")
            page.locator("#annotation-kind").select_option("correction")
            page.get_by_role("button", name="Add annotation").click()
            page.get_by_text("Annotation saved.").wait_for()
            with page.expect_download() as download_event:
                page.get_by_role("button", name="Download Markdown").click()
            download = download_event.value
            assert download.suggested_filename == "fractions-notes.md"
            markdown = Path(download.path()).read_text(encoding="utf-8")
            assert "## Personal annotations" in markdown and "Use the same denominator." in markdown
            assert "https://example.org/fractions/questions.pdf" in markdown
            assert "## External revision resources" in markdown and "savemyexams.com/gcse/maths/" in markdown
            page.reload(wait_until="networkidle")
            try:
                page.get_by_text("Use the same denominator.").first.wait_for(timeout=10000)
            except Exception as exc:
                raise AssertionError(f"Annotation missing after reload at {page.url}. Visible text: "
                                     f"{page.locator('body').inner_text()[:2500]}. Errors: {errors}. "
                                     f"Requests: {failed_requests}. Console: {console_messages}") from exc
            personal_links = page.locator(".personal-resources")
            personal_links.get_by_role("link", name="Fraction practice").wait_for()
            personal_links.get_by_role("button", name="Edit", exact=True).click()
            personal_links.locator("#resource-title").fill("Updated fraction practice")
            personal_links.get_by_role("button", name="Save changes").click()
            page.get_by_text("Resource saved.").wait_for()
            personal_links.get_by_role("button", name="Delete", exact=True).click()
            personal_links.get_by_role("button", name="Confirm delete").click()
            page.get_by_text("Resource deleted.").wait_for()
            annotations = page.locator(".personal-annotations")
            annotations.get_by_role("button", name="Edit", exact=True).click()
            page.locator("#annotation-text").fill("Rewrite with equal parts.")
            annotations.get_by_role("button", name="Save changes").click()
            page.get_by_text("Annotation saved.").wait_for()
            annotations.get_by_role("button", name="Delete", exact=True).click()
            annotations.get_by_role("button", name="Confirm delete").click()
            page.get_by_text("Annotation deleted.").wait_for()
            page.locator("#notes-back").click()
            page.locator("#progress-open").click()
            progress = page.locator("#learning-progress")
            progress.get_by_text("Progress updated.").wait_for()
            progress.get_by_text("Your practice · 5/5", exact=False).wait_for()
            shot("progress")
            progress.get_by_role("button", name="Open practice").click()
            page.locator(".topic-practice-form fieldset").first.wait_for()
            page.locator("#notes-back").click()
            page.locator("#screen-learning-progress").wait_for()
            progress.get_by_role("button", name="Review topic").click()
            page.locator("#review-reveal").wait_for()
            page.get_by_role("button", name="← Back to progress").click()
            page.locator("#screen-learning-progress").wait_for()
            page.locator("#progress-back").click()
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
            page.locator("#notes-toggle").click()
            page.locator("#notes-search").fill("fractions")
            page.locator("#notes-search-results").get_by_role("button", name="Fractions Maths · GCSE", exact=True).click()
            page.locator(".topic-resources").get_by_role("link", name="Basic Fractions", exact=True).wait_for()
            page.locator(".source-notes").wait_for()
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                raise AssertionError("Mobile notes have horizontal overflow.")
            shot("mobile-notes")
            page.locator("#notes-back").click()
            page.locator("#progress-open").click()
            page.get_by_text("Progress updated.").wait_for()
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                raise AssertionError("Mobile progress has horizontal overflow.")
            shot("mobile-progress")
            page.locator("#progress-back").click()
            page.locator("#plan-open").click()
            page.locator(".plan-day").first.wait_for()
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                raise AssertionError("Mobile revision plan has horizontal overflow.")
            page.locator("#plan-back").click()
            page.locator("#topic").fill("Adding fractions")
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
            old_profile = page.evaluate("localStorage.getItem('gotit-profile')")
            page.locator("#profile-data-open").click()
            with page.expect_download() as export_event:
                page.locator("#profile-data-export").click()
            exported = json.loads(Path(export_event.value.path()).read_text(encoding="utf-8"))
            assert exported["format"] == "constructed-profile-v1" and exported["profile_id"] == old_profile
            assert page.locator("#profile-data-delete").is_disabled()
            page.locator("#profile-data-confirm").check()
            def fail_deletion(route):
                route.fulfill(status=503, content_type="application/json", body='{"detail":"Please retry deletion."}')
            page.route("**/api/profiles/*/data/delete", fail_deletion)
            page.locator("#profile-data-delete").click()
            page.get_by_text("Your browser profile has been kept", exact=False).wait_for()
            assert page.evaluate("localStorage.getItem('gotit-profile')") == old_profile
            page.unroute("**/api/profiles/*/data/delete", fail_deletion)
            page.locator("#profile-data-delete").click()
            page.locator("#welcome-form").wait_for()
            assert page.evaluate("localStorage.getItem('gotit-profile')") != old_profile
            browser.close()
            print("Study UI smoke passed on desktop and mobile.")
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        listener.close()


if __name__ == "__main__":
    main()
