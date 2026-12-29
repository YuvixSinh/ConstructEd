# Topic revision resources

The notes page shows links to individual revision pages or practice PDFs for the selected subject, topic and qualification. The resource title, provider, board, tier where specified, and access information are displayed beside each link. A resource can cover one part of a broader topic.

When a resource type is missing at the selected level, the app can offer the same canonical topic at another level. These links are marked as a KS3 recap, GCSE recap, GCSE extension or A-level extension. Broad computing topics can also link to explicitly labelled related subtopics. The app does not match unrelated subjects or custom topics by keyword. Learners can also save their own links beside the curated resources. The notes library searches the local catalogue and the learner's saved topics. Search uses no model requests.

## Coverage and verification

As of 29 December 2026, the seeded catalogue has 643 distinct subject, level and topic combinations. Curated links include study and practice for all 643, including labelled related-level resources and whole question papers. At least one selected-level resource is available for 416 combinations. The other 227 use a labelled related-level resource. Selected-level study is available for 396 combinations and selected-level practice for 399. Both are available for 379. These counts include explicitly labelled subtopics, specification references and full papers that may not cover every selected topic. Personal links remain available for every topic.

Links were selected from provider search results and checked against specific pages or PDFs where possible. The catalogue includes Save My Exams, Physics & Maths Tutor, Oak National Academy, BBC Bitesize, Study Rocket and exam-board resources. The web opening tool was used to check selected destinations and replace failed opens where possible. Supplemental links were checked against indexed provider pages. Access can change, and a successful web opening does not guarantee access for every learner. Save My Exams offers limited free access and may require a subscription for additional material. Its [access guide](https://www.savemyexams.com/learning-hub/support/is-save-my-exams-free/) describes the current options.

The app stores URLs and metadata only. It does not copy provider content or send learner data to a resource provider. External links open in a new tab. Update the relevant resource module after verifying a destination and its actual topic and qualification. The catalogue and matching tests catch invalid identifiers and unexpected hosts.

## Maintenance report

Run `node tools/topic-resource-report.mjs` to count catalogue coverage by subject. Add `--missing` to list topics without a study or practice link, or `--json --missing` for machine-readable output. Study links include revision notes, explicitly labelled lesson resources and worked examples. Practice links include question sets and worksheets. The report counts labelled related-level resources in the type totals and separates them from selected-level coverage.

Add `--missing-selected` to list topics that lack study or practice at the selected level. Combine it with `--json` for machine-readable output. Oak lesson links marked **Lesson and practice** include an exit quiz on the linked lesson page.
