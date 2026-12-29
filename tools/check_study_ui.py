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
            assert page.locator(".hero-brain-disclosure").evaluate("el => el.open")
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
            reference = page.locator(".reference-notes")
            reference.get_by_role("heading", name="Get It? reference notes").wait_for()
            reference.get_by_text("Worked example", exact=True).click()
            reference.get_by_text("Add the numerators to get 11/12.", exact=False).wait_for()
            outcome = page.locator(".outcome-check")
            outcome.get_by_role("button", name="Start baseline check").wait_for()
            outcome.get_by_label("How do you plan to study?").select_option("get_it")
            outcome.get_by_role("button", name="Start baseline check").click()
            outcome.get_by_role("heading", name="Before studying").wait_for()
            for field in outcome.locator("fieldset").all():
                field.locator("input").first.check()
            first_reflection = outcome.locator("fieldset .practice-reflection").first
            first_reflection.locator("summary").click()
            first_reflection.get_by_label("How confident are you?").select_option("low")
            first_reflection.get_by_label("Why did you choose this answer?").fill("I compared equal parts.")
            outcome.get_by_role("button", name="Submit check").click()
            outcome.get_by_role("button", name="Start after-study check").click()
            outcome.get_by_role("heading", name="After studying").wait_for()
            for field in outcome.locator("fieldset").all():
                field.locator("input").first.check()
            outcome.get_by_role("button", name="Submit without reflections").click()
            outcome.get_by_role("button", name="Check availability").wait_for()
            # Advance only this isolated preview database to exercise the follow-up.
            from app import memory, outcome_checks
            from contextlib import closing
            with closing(memory.connect()) as db, db:
                db.execute("UPDATE outcome_studies SET immediate_at=? WHERE topic_id=?",
                           (time.time() - outcome_checks.DELAY_SECONDS - 1, "gcse-fractions"))
            plan_page = context.new_page()
            plan_page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
            plan_page.bring_to_front()
            plan_page.locator("#plan-open").click()
            plan_page.locator("#plan-exam-date").fill((date.today() + timedelta(days=14)).isoformat())
            plan_page.locator("#plan-save").click()
            plan_page.get_by_role("button", name="Open follow-up").click()
            plan_page.locator(".outcome-check").get_by_role("heading", name="Seven-day follow-up").wait_for()
            expect(plan_page.locator(".outcome-check")).to_have_attribute("tabindex", "-1", timeout=5000)
            plan_page.close()
            outcome.get_by_role("button", name="Check availability").click()
            outcome.get_by_role("heading", name="Seven-day follow-up").wait_for()
            for field in outcome.locator("fieldset").all():
                field.locator("input").first.check()
            outcome.get_by_role("button", name="Submit check").click()
            outcome.get_by_text("Seven-day follow-up · answer review").wait_for()
            outcome.get_by_role("heading", name="Questions to revisit").wait_for()
            outcome.get_by_role("button", name="Review answer").first.click()
            expect(outcome.locator("article:focus")).to_be_visible()
            more_reviews = outcome.get_by_text("More questions to revisit", exact=False)
            more_reviews.click()
            outcome.get_by_role("button", name="Review answer").last.click()
            expect(outcome.locator("article:focus")).to_be_visible()
            if not outcome.get_by_text("Your confidence · low").is_visible():
                outcome.get_by_text("Before studying · answer review").click()
            outcome.get_by_text("Your confidence · low").wait_for()
            outcome.get_by_text("Your reasoning · I compared equal parts.").wait_for()
            generated = context.new_page()
            generated.goto(f"http://127.0.0.1:{port}/#notes/biology/standard/Plant%20transport", wait_until="networkidle")
            generated_check = generated.locator(".outcome-check")
            generated_check.get_by_role("button", name="Prepare independent questions").click()
            generated_check.get_by_text("checked in a separate AI pass", exact=False).wait_for()
            generated_check.get_by_role("button", name="Start baseline check").wait_for()
            generated.close()
            curated = context.new_page()
            curated.goto(f"http://127.0.0.1:{port}/#notes/biology/standard/Cell%20structure", wait_until="networkidle")
            curated.locator(".reference-notes").get_by_text("Transport and specialisation").wait_for()
            assert curated.get_by_role("button", name="Generate study guide").count() == 0
            curated.close()
            from app import outcome_bank
            social = context.new_page()
            for scope in outcome_bank.curriculum_bank().values():
                if scope["subject"] not in {"business", "economics", "psychology", "sociology", "religious_studies"}:
                    continue
                social.goto(f"http://127.0.0.1:{port}/#notes/{scope['subject']}/{scope['level']}/{quote(scope['topic'])}",
                            wait_until="domcontentloaded")
                social.locator(".reference-notes").get_by_role("heading", name="Get It? reference notes").wait_for()
                social.locator(".outcome-check").get_by_role("button", name="Start baseline check").wait_for()
                assert social.get_by_role("button", name="Generate study guide").count() == 0
            social.close()
            resources = page.locator(".topic-resources")
            resources.get_by_role("heading", name="External revision resources").wait_for()
            fractions_notes = resources.get_by_role("link", name="Basic Fractions", exact=True)
            assert fractions_notes.get_attribute("href").startswith("https://www.savemyexams.com/gcse/maths/")
            assert fractions_notes.get_attribute("target") == "_blank"
            assert resources.get_by_text("Physics & Maths Tutor", exact=False).count() > 0
            page.locator(".source-notes").wait_for()
            sources = page.locator(".source-notes")
            sources.locator(":scope > summary").click()
            belief = sources.locator(".note-card").filter(has_text="A denominator names equal parts.").first
            belief.get_by_text("Inspect teaching evidence").click()
            original = belief.get_by_role("link", name="Open original saved turn").first
            original.wait_for()
            with page.expect_popup() as turn_event:
                original.click()
            turn_page = turn_event.value
            turn_page.get_by_role("heading", name="Original teaching turn").wait_for()
            turn_page.locator("#turn").get_by_text("A denominator names equal parts.").wait_for()
            turn_page.close()
            belief.get_by_role("button", name="Repair this idea").click()
            belief.get_by_role("button", name="Create a focused check").click()
            belief.get_by_label("What does the denominator tell you in 3/8?").fill("Eight equal parts.")
            belief.get_by_role("button", name="Send answer for feedback").click()
            belief.get_by_text("Supported by your answer").wait_for()
            belief.get_by_text("Your answer · Eight equal parts.").wait_for()
            belief.locator("mark").get_by_text("Eight equal parts").wait_for()
            belief.get_by_text("Correct this interpretation").click()
            belief.get_by_label("How should this interpretation be corrected?").fill("I meant eight equal parts in the whole.")
            belief.get_by_role("button", name="Save your correction").click()
            belief.get_by_text("Your correction · I meant eight equal parts in the whole.").wait_for()
            profile = page.evaluate("localStorage.getItem('gotit-profile')")
            with closing(memory.connect()) as db, db:
                db.execute("UPDATE belief_repair_checks SET answered_at=? WHERE profile_id=? AND status='answered'",
                           (time.time() - belief_evidence.FOLLOWUP_DELAY - 1, profile))
            page.locator("#notes-back").click()
            page.locator("#progress-open").click()
            page.get_by_role("button", name="Open idea follow-up").click()
            belief = page.locator(".source-notes .note-card").filter(has_text="A denominator names equal parts.").first
            belief.get_by_role("button", name="Create delayed follow-up").click()
            belief.get_by_label("What does the denominator tell you in 5/12?").fill("Eight equal parts")
            belief.get_by_role("button", name="Send answer for feedback").click()
            belief.get_by_text("Delayed follow-up of an earlier check.").wait_for()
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
            jumps = page.get_by_role("navigation", name="On this notes page")
            jumps.get_by_role("button", name="Resources").click()
            assert page.get_by_role("heading", name="External revision resources").evaluate(
                "el => document.activeElement === el")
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
            assert "## Get It? reference notes" in markdown and "### Worked example" in markdown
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
            progress.get_by_text("Taught-note practice · 5/5", exact=False).wait_for()
            shot("progress")
            page.locator("#linear-working-open").click()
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
            page.locator("#screen-learning-progress").wait_for()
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
            # Seed one isolated taught topic to exercise the original question bank.
            from app import memory
            from app.models import Belief
            profile = page.evaluate("localStorage.getItem('gotit-profile')")
            bot = memory.ensure_bot(profile)["bot_id"]
            memory._store(bot, "Differentiation", "maths", "challenge",
                          [Belief(id="ui-diff", text="The derivative gives the gradient.", origin="taught")], [])
            page.reload(wait_until="networkidle")
            page.locator("#notes-toggle").click()
            page.locator("#notes-search").fill("differentiation")
            page.get_by_role("button", name="Differentiation Maths · A-level", exact=True).click()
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
            worked_progress.locator("#progress-open").click()
            worked_progress.get_by_text("Worked practice ·", exact=False).first.wait_for()
            worked_progress.locator("li").filter(has_text="Differentiation").filter(
                has_text="Worked practice ·").get_by_role("button", name="Open notes", exact=True).click()
            worked_progress.locator(".authored-practice").get_by_role("heading", name="Worked practice questions").wait_for()
            worked_progress.close()
            page.locator("#notes-back").click()
            page.locator("#notes-toggle").click()
            page.locator("#notes-search").fill("plant transport")
            page.get_by_role("button", name="Plant transport Biology · GCSE", exact=True).click()
            guide = page.locator(".study-guide")
            guide.get_by_role("button", name="Generate study guide").click()
            guide.get_by_text("Study guide ready.").wait_for()
            guide.get_by_text("Worked example", exact=True).click()
            guide.get_by_role("listitem").filter(has_text="Xylem carries water and mineral ions.").wait_for()
            with page.expect_download() as guide_download:
                page.get_by_role("button", name="Download Markdown").click()
            guide_text = Path(guide_download.value.path()).read_text(encoding="utf-8")
            assert "## Curriculum study guide" in guide_text and "Xylem carries water" in guide_text
            page.locator("#notes-back").click()
            # A full bot lesson generates a new final sitting on demand.
            page.locator("#practice-mode").select_option("exam")
            page.locator("#topic").fill("Linear equations")
            page.locator("#topic-form button[type=submit]").click()
            page.locator("#begin").click()
            page.locator("#text").fill("Apply the same operation to both sides.")
            page.locator("#send").click()
            page.locator("#send:not([disabled])").wait_for()
            page.locator("#ready").click()
            page.locator("#screen-results").wait_for()
            page.get_by_text("The two sittings used separately generated questions on the same topic.").wait_for()
            first_question = page.locator("#result-body .question").first
            first_question.locator("summary").click() if not first_question.locator("dl").is_visible() else None
            first_question.get_by_text("Earlier test question").wait_for()
            assert "set 1" in first_question.inner_text() and "set 2" in first_question.inner_text()
            page.locator("#result-body").get_by_role("button", name="Open independent check").click()
            page.locator(".outcome-check").get_by_role("button", name="Start baseline check").wait_for()
            page.locator("#notes-back").click()
            page.locator("#again").click()
            page.locator("#practice-mode").select_option("quick")
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_function("!document.querySelector('.hero-brain-disclosure').open")
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                raise AssertionError("Mobile home has horizontal overflow.")
            shot("mobile")
            page.get_by_text("Explore the learning visualisation").click()
            page.locator(".hero-art").wait_for(state="visible")
            page.get_by_text("Explore the learning visualisation").click()
            page.locator(".hero-art").wait_for(state="hidden")
            page.locator("#notes-toggle").click()
            page.locator("#notes-search").fill("fractions")
            page.locator("#notes-search-results").get_by_role("button", name="Fractions Maths · GCSE", exact=True).click()
            page.locator(".topic-resources").get_by_role("link", name="Basic Fractions", exact=True).wait_for()
            page.locator(".source-notes").wait_for()
            page.get_by_role("navigation", name="On this notes page").get_by_role("button", name="Resources").click()
            assert page.get_by_role("heading", name="External revision resources").evaluate(
                "el => document.activeElement === el")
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
            # Notes in another tab update after a saved teaching turn, without reloading.
            live_context = browser.new_context()
            try:
                teacher = live_context.new_page()
                teacher.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                teacher.locator("#welcome-name").fill("Live Notes")
                teacher.locator("#create-bot").click()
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
                points = reader.locator(".revision-points")
                points.get_by_text("A fraction has a numerator and a denominator.", exact=True).wait_for()
                reader.evaluate("window.__notesLoadMarker = 'still-open'")
                teach("For equal denominators, add the numerators.")
                points.get_by_text("For equal denominators, add the numerators.", exact=True).wait_for()
                assert reader.evaluate("window.__notesLoadMarker") == "still-open"

                sources = reader.locator(".source-notes")
                sources.locator(":scope > summary").click()
                belief = sources.locator(".note-card").filter(has_text="A fraction has a numerator and a denominator.").first
                belief.get_by_text("Inspect teaching evidence").click()
                belief.get_by_role("button", name="Repair this idea").click()
                belief.get_by_role("button", name="Create a focused check").click()
                belief.get_by_label("What does the denominator tell you in 3/8?").fill("Eight equal parts.")
                belief.get_by_role("button", name="Send answer for feedback").click()
                belief.get_by_text("Supported by your answer").wait_for()
                belief.get_by_text("Correct this interpretation").click()
                draft = belief.get_by_label("How should this interpretation be corrected?")
                draft.fill("An unfinished correction")
                sources.evaluate("el => el.dataset.preserved = 'yes'")
                sources.locator(":scope > summary").click()
                teach("Equivalent fractions name the same value.")
                reader.get_by_text("New teaching is saved. Close the evidence panel and save or clear any draft to refresh.").wait_for()
                assert sources.get_attribute("data-preserved") == "yes"
                sources.locator(":scope > summary").click()
                expect(draft).to_have_value("An unfinished correction")
                draft.fill("")
                sources.locator(":scope > summary").click()
                points.get_by_text("Equivalent fractions name the same value.", exact=True).wait_for()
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
