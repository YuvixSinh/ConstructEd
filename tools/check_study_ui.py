"""Run an isolated browser smoke test. Requires Playwright and an installed browser."""
import argparse
import json
import os
import socket
import sys
import threading
import time
import traceback
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit
from uuid import UUID

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", default="msedge", help="Playwright Chromium channel, or bundled")
    parser.add_argument("--screenshots", type=Path, help="Optional output directory for screenshots")
    args = parser.parse_args()
    from playwright.sync_api import expect, sync_playwright
    from tests.ui_preview import app
    from app import belief_evidence, main as app_main, memory, teaching_help
    from contextlib import closing

    # Keep the shared preview model unchanged. Help has its own response schema.
    help_calls = []
    preview_call = app_main.llm.call

    def preview_with_help(role, instructions, content, schema, *args, **kwargs):
        if role == "belief_repair":
            if "delayed independent follow-up" in content:
                return schema(prompt="What does the denominator tell you in 5/12?",
                              expected_answer="The whole is divided into twelve equal parts.",
                              criteria=["Identifies twelve parts", "States that the parts are equal"])
            return schema(prompt="What does the denominator tell you in 3/8?",
                          expected_answer="The whole is divided into eight equal parts.",
                          criteria=["Identifies eight parts", "States that the parts are equal"])
        if role == "belief_repair_mark":
            return schema(classification="supported", explanation="Your answer identifies eight equal parts.",
                          next_step="Try the same reasoning with 5/12.", evidence_quote="Eight equal parts")
        if schema is teaching_help.HelpOutput:
            context = json.loads(content)
            help_calls.append(context)
            return schema(text={"question": "What does the denominator count?",
                                "analogy": "Think of slices of a cake.",
                                "explanation": "A denominator counts equal parts."}[context["kind"]])
        return preview_call(role, instructions, content, schema, *args, **kwargs)

    app_main.llm.call = preview_with_help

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
            context.set_default_timeout(15000)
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
            def go(destination):
                page.locator(f'#app-nav [data-destination="{destination}"]').click()

            page.locator(".home-empty").wait_for()
            # Every main destination should remain reachable at narrow widths.
            for width in (320, 768, 1024, 1440):
                page.set_viewport_size({"width": width, "height": 900})
                for destination, screen in (("home", "start"), ("teach", "start"), ("learn", "learn"),
                                            ("notes", "library"), ("progress", "learning-progress"),
                                            ("settings", "settings")):
                    go(destination)
                    page.locator(f"#screen-{screen}").wait_for()
                    assert page.locator(f'#app-nav [data-destination="{destination}"]').is_visible()
                    assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), \
                        f"{destination} has horizontal overflow at {width}px"
            go("home")

            def home_tools():
                # Optional profile actions live in Settings.
                if not page.locator("#screen-settings").is_visible():
                    go("settings")

            def find_topic(topic, subject="maths", level="standard", curriculum=False):
                go("notes")
                if curriculum:
                    page.locator('[data-library-mode="curriculum"]').click()
                elif page.locator('[data-library-mode="saved"]').get_attribute("aria-pressed") != "true":
                    page.locator('[data-library-mode="saved"]').click()
                page.locator("#library-subject").select_option(subject)
                page.locator("#library-level").select_option(level)
                page.locator("#library-search").fill(topic)
                page.locator("#library-list .library-row").filter(has_text=topic).first.click()

            def teach_setup():
                if not page.locator("#topic-form").is_visible():
                    go("teach")

            # Shell destinations remain usable through browser history.
            go("learn")
            page.locator("#screen-learn").wait_for()
            shot("learn")
            go("notes")
            page.locator("#screen-library").wait_for()
            shot("library")
            page.go_back()
            page.locator("#screen-learn").wait_for()
            page.go_forward()
            page.locator("#screen-library").wait_for()

            home_tools()
            shot("settings")
            page.locator("#pilot-checkout-open").click()
            page.locator("#pilot-checkout-price").get_by_text("£4.00 one-time payment").wait_for()
            offer_reference = page.locator("#pilot-checkout-reference").inner_text()
            UUID(offer_reference)
            checkout = urlsplit(page.locator("#pilot-checkout-link").get_attribute("href"))
            assert checkout.hostname == "buy.stripe.com" and parse_qs(checkout.query)["client_reference_id"] == [offer_reference]
            assert page.locator("#pilot-checkout-terms").get_attribute("href") == "https://example.org/pilot-terms"
            page.locator("#pilot-checkout-close").click()
            page.locator("#pilot-checkout-open").click()
            page.locator("#pilot-checkout-reference").get_by_text(offer_reference).wait_for()
            page.locator("#pilot-checkout-close").click()
            page.locator("#settings-rename").click()
            page.locator("#rename-bot-name").fill("Study Bot")
            page.locator("#rename-bot-confirm").click()
            page.locator("#settings-bot-name").filter(has_text="Study Bot").wait_for()
            page.locator("#settings-reset").click()
            page.locator("#reset-memory-cancel").click()
            teach_setup()
            shot("lesson-setup")
            teach_setup()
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
            go("home")
            shot("home")
            assert page.locator("#hero-lesson-setup").is_visible()
            teach_setup()
            page.locator("#practice-mode").evaluate("el => el.value = 'quick'")
            page.locator("#topic-form button[type=submit]").click()
            page.locator("#begin").click()
            page.locator("#text").fill("A denominator names equal parts.")
            help_menu = page.locator(".teaching-help")
            help_menu.locator("summary").focus()
            page.keyboard.press("Enter")
            help_menu.get_by_role("button", name="Ask me a question").click()
            help_menu.get_by_text("What does the denominator count?").wait_for()
            assert help_calls[-1]["draft"] == ""
            help_menu.get_by_role("checkbox").check()
            help_menu.get_by_role("button", name="Give an analogy").click()
            help_menu.get_by_text("Think of slices of a cake.").wait_for()
            assert help_calls[-1]["draft"] == "A denominator names equal parts."
            help_menu.get_by_role("button", name="Explain directly").click()
            help_menu.get_by_text("A denominator counts equal parts.").wait_for()
            assert [c["kind"] for c in help_calls[-3:]] == ["question", "analogy", "explanation"]
            help_menu.locator("summary").click()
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
            page.get_by_role("button", name="Open independent check").click()
            page.locator(".outcome-check").get_by_role("button", name="Start baseline check").wait_for()
            expect(page.locator(".outcome-check")).to_have_attribute("tabindex", "-1", timeout=5000)
            page.locator("#notes-back").click()
            page.locator("#quick-again").click()
            go("progress")
            page.get_by_role("button", name="Upcoming", exact=True).click()
            page.locator("#review-start").click()
            page.locator("#review-prompt").wait_for()
            page.locator("#review-reveal").click()
            page.locator("#review-revealed").wait_for()
            page.locator("[data-rating=good]").click()
            page.locator("#review-empty").wait_for()
            shot("review")
            page.locator("#review-home").click()
            find_topic("Fractions")
            page.locator("#notes-view-title").get_by_text("Fractions", exact=True).wait_for()
            page.locator(".notes-content").get_by_text("A denominator names equal parts.", exact=True).wait_for()
            assert page.locator("#notes-view-body .outcome-check, #notes-view-body .source-notes, "
                                "#notes-view-body .reference-notes, #notes-view-body .notes-export").count() == 0
            resources = page.locator(".topic-resources")
            fractions_notes = resources.get_by_role("link", name="Basic Fractions", exact=False)
            assert fractions_notes.get_attribute("href").startswith("https://www.savemyexams.com/gcse/maths/")
            assert fractions_notes.get_attribute("target") == "_blank"
            page.get_by_text("Add annotations", exact=True).click()
            page.locator("#topic-annotation").fill("Use the same denominator.")
            page.get_by_role("button", name="Add annotation", exact=True).click()
            page.locator(".notes-content").get_by_text("Use the same denominator.", exact=True).wait_for()
            page.reload(wait_until="networkidle")
            page.locator(".notes-content").get_by_text("Use the same denominator.", exact=True).wait_for()
            shot("notes")
            # Independent checks and evidence live outside the topic notes page.
            page.goto(f"http://127.0.0.1:{port}/#study-tools/outcome/maths/standard/Fractions", wait_until="networkidle")
            outcome = page.locator(".outcome-check")
            outcome.get_by_label("How do you plan to study?").select_option("get_it")
            outcome.get_by_role("button", name="Start baseline check").click()
            outcome.get_by_role("heading", name="Before studying").wait_for()
            for field in outcome.locator("fieldset").all():
                field.locator("input").first.check()
            outcome.get_by_role("button", name="Submit without reflections").click()
            outcome.get_by_role("button", name="Start after-study check").click()
            outcome.get_by_role("heading", name="After studying").wait_for()
            for field in outcome.locator("fieldset").all():
                field.locator("input").first.check()
            outcome.get_by_role("button", name="Submit without reflections").click()
            outcome.get_by_role("button", name="Check availability").wait_for()
            page.goto(f"http://127.0.0.1:{port}/#study-tools/belief/maths/standard/Fractions", wait_until="networkidle")
            belief = page.locator(".note-card").filter(has_text="A denominator names equal parts.").first
            belief.get_by_text("Inspect teaching evidence").click()
            belief.get_by_role("button", name="Repair this idea").click()
            belief.get_by_role("button", name="Create a focused check").click()
            belief.get_by_label("What does the denominator tell you in 3/8?").fill("Eight equal parts.")
            belief.get_by_role("button", name="Send answer for feedback").click()
            belief.get_by_text("Supported by your answer").wait_for()
            belief.get_by_text("Correct this interpretation").click()
            belief.get_by_label("How should this interpretation be corrected?").fill("I meant eight equal parts in the whole.")
            belief.get_by_role("button", name="Save your correction").click()
            belief.get_by_text("Your correction · I meant eight equal parts in the whole.").wait_for()
            profile = page.evaluate("localStorage.getItem('gotit-profile')")
            with closing(memory.connect()) as db, db:
                db.execute("UPDATE belief_repair_checks SET answered_at=? WHERE profile_id=? AND status='answered'",
                           (time.time() - belief_evidence.FOLLOWUP_DELAY - 1, profile))
            page.goto(f"http://127.0.0.1:{port}/#study-tools/practice/maths/standard/Fractions", wait_until="networkidle")
            page.get_by_role("button", name="Practice your notes").click()
            practice = page.locator(".topic-practice")
            practice.locator(".topic-practice-consent input").check()
            practice.get_by_role("button", name="Create practice questions").click()
            practice.locator(".topic-practice-form fieldset").first.wait_for()
            for index in range(5):
                practice.locator(f'input[name="topic-q{index}"]').nth(index % 4).check()
            practice.get_by_role("button", name="Check answers").click()
            practice.get_by_text("5/5 correct. Result saved.").wait_for()
            page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
            go("progress")
            page.get_by_role("button", name="Upcoming", exact=True).click()
            page.get_by_role("button", name="Open idea follow-up").click()
            belief = page.locator(".note-card").filter(has_text="A denominator names equal parts.").first
            belief.get_by_role("button", name="Create delayed follow-up").click()
            belief.get_by_label("What does the denominator tell you in 5/12?").fill("Eight equal parts")
            belief.get_by_role("button", name="Send answer for feedback").click()
            belief.get_by_text("Delayed follow-up of an earlier check.").wait_for()
            page.locator("#home").click()
            go("progress")
            progress = page.locator("#learning-progress")
            progress.get_by_role("button", name="Your learning", exact=True).click()
            progress.get_by_role("heading", name="Topic progress").wait_for()
            progress.get_by_text("Taught-note practice · 5/5", exact=False).wait_for()
            shot("progress")
            page.goto(f"http://127.0.0.1:{port}/#study-tools/practice/maths/standard/Linear%20equations", wait_until="networkidle")
            page.get_by_role("button", name="Practise working").click()
            working = page.locator(".linear-working")
            working.get_by_text("Starting equation: 3x + 5 = 17").wait_for()
            working.get_by_role("textbox", name="Line 1", exact=True).fill("3x = 12")
            working.get_by_role("button", name="Add a line").click()
            working.get_by_role("textbox", name="Line 2", exact=True).fill("x = 5")
            working.get_by_role("button", name="Check steps").click()
            working.get_by_text("First questionable step: line 2.").wait_for()
            working.get_by_role("button", name="Show a question hint").click()
            working.get_by_role("button", name="Explain this step").click()
            working.get_by_text("Equivalent equations must have the same solution set.", exact=False).wait_for()
            working.get_by_role("textbox", name="Line 2", exact=True).fill("x = 4")
            working.get_by_role("button", name="Check steps").click()
            working.get_by_text("All entered lines are equivalent.", exact=False).wait_for()
            page.locator("#linear-working-back").click()
            page.locator("#screen-notes").wait_for()
            go("progress")
            progress.get_by_role("button", name="Open practice").click()
            page.get_by_role("button", name="Practice your notes").click()
            page.locator(".topic-practice-form fieldset").first.wait_for()
            page.locator("#notes-back").click()
            page.get_by_role("button", name="Practice your notes").wait_for()
            page.locator("#notes-back").click()
            page.locator("#screen-learning-progress").wait_for()
            progress.get_by_role("button", name="Upcoming", exact=True).click()
            page.locator("#review-start").click()
            page.locator("#review-reveal").wait_for()
            page.locator("#review-back").click()
            go("progress")
            page.locator("#screen-learning-progress").wait_for()
            go("home")
            go("progress")
            page.get_by_role("button", name="Your bot", exact=True).click()
            page.get_by_text("Bot details", exact=True).click()
            page.get_by_text("Browse ideas and links as text").click()
            page.locator(".brain-browser input").fill("denominator")
            page.locator(".brain-idea-list").get_by_text("A denominator names equal parts.").wait_for()
            page.get_by_text("Browse ideas and links as text").click()
            if page.locator(".brain-controls").is_visible():
                page.get_by_role("button", name="Pause animation").click()
                page.emulate_media(reduced_motion="reduce")
                page.get_by_text("Reduced motion is on.", exact=False).wait_for()
                page.emulate_media(reduced_motion="no-preference")
            go("progress")
            page.get_by_role("button", name="Upcoming", exact=True).click()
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
            home_tools()
            page.locator("#feedback-open").click()
            page.locator("#feedback-usefulness").select_option("4")
            page.locator("#feedback-reuse").select_option("yes")
            page.locator("#feedback-price").select_option("gbp_1_3")
            page.locator("#feedback-barrier").select_option("accuracy")
            page.locator("#feedback-save").click()
            page.get_by_text("Feedback saved. Thank you.").wait_for()
            page.locator("#feedback-back").click()
            home_tools()
            page.locator("#feedback-open").click()
            page.get_by_text("Your saved feedback is shown.").wait_for()
            page.locator("#feedback-delete").click()
            page.get_by_text("Saved feedback removed.").wait_for()
            page.locator("#feedback-back").click()
            # Seed one isolated taught topic to exercise the original question bank.
            from app import memory
            from app.models import Belief
            profile = page.evaluate("localStorage.getItem('gotit-profile')")
            bot = memory.ensure_bot(profile)["bot_id"]
            memory._store(bot, "Differentiation", "maths", "challenge",
                          [Belief(id="ui-diff", text="The derivative gives the gradient.", origin="taught")], [])
            page.reload(wait_until="networkidle")
            find_topic("Differentiation", level="challenge")
            page.goto(f"http://127.0.0.1:{port}/#study-tools/practice/maths/challenge/Differentiation", wait_until="networkidle")
            page.get_by_role("button", name="Practice questions").click()
            practice = page.locator(".authored-practice")
            practice.get_by_role("heading", name="Worked practice questions").wait_for()
            practice.locator("#authored-practice-subtopic").select_option("chain-rule")
            practice.locator("fieldset").first.wait_for()
            for index in range(practice.locator("fieldset").count()):
                if index == 0:
                    from app import authored_practice
                    bank_topic = authored_practice._topic("a-level-differentiation")
                    first = authored_practice._questions(bank_topic, "chain-rule")[0]
                    wrong_index = (first["correct_index"] + 1) % len(first["options"])
                    practice.locator(f'input[name="authored-{index}"]').nth(wrong_index).check()
                else:
                    practice.locator(f'input[name="authored-{index}"]').first.check()
            practice.get_by_role("button", name="Mark answers").click()
            practice.get_by_text("Your result has been saved.").wait_for()
            practice.get_by_role("heading", name="Saved attempts").wait_for()
            practice.get_by_role("button", name="Review mistakes").first.click()
            review = practice.locator(".authored-attempt-review").first
            review.get_by_text(f'Your answer · {first["options"][wrong_index]}', exact=True).wait_for()
            review.get_by_text(f'Correct answer · {first["options"][first["correct_index"]]}', exact=True).wait_for()
            worked_progress = context.new_page()
            worked_progress.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
            worked_progress.locator('#app-nav [data-destination="progress"]').click()
            worked_progress.get_by_text("Worked practice ·", exact=False).first.wait_for()
            worked_progress.locator("li").filter(has_text="Differentiation").filter(
                has_text="Worked practice ·").get_by_role("button", name="Open practice", exact=True).click()
            worked_progress.get_by_role("button", name="Practice questions").click()
            worked_progress.locator(".authored-practice").get_by_role("heading", name="Worked practice questions").wait_for()
            worked_progress.close()
            page.locator("#notes-back").click()
            find_topic("Plant transport", subject="biology", curriculum=True)
            page.locator(".notes-content").get_by_text("No notes yet.", exact=False).wait_for()
            page.locator("#notes-back").click()
            teach_setup()
            # A full bot lesson generates a new final sitting on demand.
            teach_setup()
            page.locator("#practice-mode").evaluate("el => el.value = 'exam'")
            page.locator("#topic").fill("Linear equations")
            page.locator("#topic-form button[type=submit]").click()
            page.locator("#begin").click()
            page.locator("#text").fill("Apply the same operation to both sides.")
            page.locator("#send").click()
            page.locator("#send:not([disabled])").wait_for()
            page.locator("#ready").click()
            page.locator("#screen-results").wait_for()
            shot("results")
            page.get_by_text("The two sittings used separately generated questions on the same topic.").wait_for()
            first_question = page.locator("#result-body .question").first
            first_question.locator("summary").click() if not first_question.locator("dl").is_visible() else None
            first_question.get_by_text("Earlier test question").wait_for()
            assert "set 1" in first_question.inner_text() and "set 2" in first_question.inner_text()
            page.locator("#result-body").get_by_role("button", name="Open independent check").click()
            page.locator(".outcome-check").get_by_role("button", name="Start baseline check").wait_for()
            page.locator("#notes-back").click()
            page.locator("#again").click()
            teach_setup()
            page.locator("#practice-mode").evaluate("el => el.value = 'quick'")
            page.locator("#teaching-setup-back").click()
            page.set_viewport_size({"width": 390, "height": 844})
            page.locator("#learn-open").wait_for()
            page.locator("#home-topic-list .home-topic-row").first.wait_for()
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                raise AssertionError("Mobile home has horizontal overflow.")
            shot("mobile")
            page.locator("#home-topic-list .home-topic-row").first.click()
            page.locator(".notes-content").wait_for()
            page.locator("#notes-back").click()
            page.locator("#learn-open").wait_for()
            page.locator("#learn-open").click()
            page.locator("#learn-topic").fill("Fractions")
            page.get_by_role("button", name="View notes & resources").click()
            page.locator(".topic-resources").get_by_role("link", name="Basic Fractions", exact=False).wait_for()
            page.locator("#notes-back").click()
            find_topic("Fractions")
            page.locator(".topic-resources").get_by_role("link", name="Basic Fractions", exact=False).wait_for()
            page.locator(".notes-content").wait_for()
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                raise AssertionError("Mobile notes have horizontal overflow.")
            shot("mobile-notes")
            page.locator("#notes-back").click()
            go("progress")
            page.get_by_role("button", name="Your learning", exact=True).click()
            page.get_by_role("heading", name="Topic progress").wait_for()
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                raise AssertionError("Mobile progress has horizontal overflow.")
            shot("mobile-progress")
            go("home")
            go("progress")
            page.get_by_role("button", name="Upcoming", exact=True).click()
            page.locator("#plan-open").click()
            page.locator(".plan-day").first.wait_for()
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                raise AssertionError("Mobile revision plan has horizontal overflow.")
            page.locator("#plan-back").click()
            teach_setup()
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
            # Ambiguous drawing labels require a learner confirmation before teaching.
            page.mouse.move(bounds["x"] + bounds["width"] * .25, bounds["y"] + bounds["height"] * .5)
            page.mouse.down()
            page.mouse.move(bounds["x"] + bounds["width"] * .75, bounds["y"] + bounds["height"] * .5, steps=8)
            page.mouse.up()
            page.locator("#send-drawing").click()
            confirmation = page.locator("#drawing-confirmation")
            confirmation.get_by_alt_text("Area of the drawing to review").wait_for()
            confirmation.get_by_role("heading", name="Confirm your drawing").wait_for()
            confirmation.get_by_role("button", name="Cancel drawing").click()
            confirmation.wait_for(state="hidden")
            page.locator("#send-drawing").click()
            confirmation.get_by_label("What does the unclear part mean?").fill("The label is 3.")
            with page.expect_request(lambda req: req.method == "POST" and
                    "/messages" in req.url and req.post_data_json.get("drawing_action") == "confirm") as confirmed:
                confirmation.get_by_role("button", name="Confirm and send").click()
            assert confirmed.value.post_data_json["drawing_description"] == "The label is 3."
            confirmation.wait_for(state="hidden")
            page.locator('#log img[alt="Your drawing"]').wait_for()
            page.locator("#tab-chat").click()
            if errors:
                raise AssertionError(f"Browser errors: {errors}")
            fallback = page.context.new_page()
            fallback.add_init_script("""const original = HTMLCanvasElement.prototype.getContext;
              HTMLCanvasElement.prototype.getContext = function(kind, ...args) {
                return /^(webgl2?|experimental-webgl)$/.test(kind) ? null : original.call(this, kind, ...args);
              };""")
            fallback.goto(f"http://127.0.0.1:{port}", wait_until="networkidle")
            fallback.locator('#app-nav [data-destination="progress"]').click()
            fallback.get_by_role("button", name="Your bot", exact=True).click()
            fallback.get_by_text("Bot details", exact=True).click()
            fallback.get_by_text("Browse ideas and links as text").click()
            fallback.locator(".brain-browser input").fill("denominator")
            fallback.locator(".brain-idea-list").get_by_text("A denominator names equal parts.").wait_for()
            fallback.close()
            old_profile = page.evaluate("localStorage.getItem('gotit-profile')")
            home_tools()
            page.locator("#settings-data").click()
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
            # Notes in another tab update after a saved teaching turn, without reloading.
            live_context = browser.new_context()
            try:
                teacher = live_context.new_page()
                teacher.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                teacher.locator("#welcome-name").fill("Live Notes")
                teacher.locator("#create-bot").click()
                teacher.locator("#hero-lesson-setup").click()
                teacher.locator("#subject").select_option("maths")
                teacher.locator("#level").select_option("standard")
                teacher.locator("#topic").fill("Fractions")
                teacher.locator("#topic-form button[type=submit]").click()
                teacher.locator("#begin").click()

                def teach(text):
                    teacher.locator("#text").fill(text)
                    teacher.locator("#send").click()
                    teacher.locator("#send:not([disabled])").wait_for()

                teach("A fraction has a numerator and a denominator.")
                reader = live_context.new_page()
                reader.goto(f"http://127.0.0.1:{port}/#notes/maths/standard/Fractions", wait_until="networkidle")
                points = reader.locator(".notes-content")
                points.get_by_text("A fraction has a numerator and a denominator.", exact=True).wait_for()
                reader.evaluate("window.__notesLoadMarker = 'still-open'")
                teach("For equal denominators, add the numerators.")
                points.get_by_text("For equal denominators, add the numerators.", exact=True).wait_for()
                assert reader.evaluate("window.__notesLoadMarker") == "still-open"

                reader.get_by_text("Add annotations", exact=True).click()
                reader.locator("#topic-annotation").fill("An unfinished annotation")
                teach("Equivalent fractions name the same value.")
                points.get_by_text("Equivalent fractions name the same value.", exact=True).wait_for()
                expect(reader.locator("#topic-annotation")).to_have_value("An unfinished annotation")
                assert reader.evaluate("window.__notesLoadMarker") == "still-open"
            finally:
                live_context.close()
            # Exercise the optional pilot UI in a separate browser profile.
            import os
            from app import pilot_trial
            os.environ["PILOT_TRIAL_ENABLED"] = "true"
            try:
                trial_context = browser.new_context()
                trial_page = trial_context.new_page()
                trial_page.goto(f"http://127.0.0.1:{port}", wait_until="networkidle")
                trial_page.locator("#welcome-name").fill("Pilot")
                trial_page.locator("#create-bot").click()
                trial_page.get_by_text("3 of 3 free teaching sessions remaining", exact=False).wait_for()
                trial_page.locator('#app-nav [data-destination="teach"]').click()
                assert trial_page.locator("#teaching-minutes").input_value() == "15"
                trial_profile = trial_page.evaluate("localStorage.getItem('gotit-profile')")
                for i in range(3):
                    pilot_trial.start(trial_profile, f"preview-{i}", 15)
                trial_page.reload(wait_until="networkidle")
                trial_page.get_by_text("You have used your three free sessions", exact=False).wait_for()
                assert trial_page.locator("#topic-form button[type=submit]").is_disabled()
                trial_context.close()
            finally:
                os.environ.pop("PILOT_TRIAL_ENABLED", None)
            browser.close()
            print("Study UI smoke passed on desktop and mobile.")
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        listener.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        if os.getenv("GITHUB_ACTIONS") == "true":
            detail = traceback.format_exc()[-3500:].replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            print(f"::error title=Study UI smoke::{detail}", flush=True)
        raise
