# Topic revision resources

The notes page shows links to individual revision pages or practice PDFs for the selected subject, topic and qualification. The resource title, provider, board, tier where specified, and access information are displayed beside each link. A resource can cover one part of a broader topic.

When the exact level has no links, the app can offer the same canonical topic at another level. These links are marked as a KS3 recap, GCSE recap, GCSE extension or A-level extension. The app does not match unrelated subjects or custom topics by keyword. Learners can also save their own links beside the curated resources. The notes library searches the local catalogue and the learner's saved topics. Search uses no model requests.

## Coverage and verification

As of 29 December 2026, the seeded catalogue has 574 distinct subject, level and topic combinations. Curated links cover 317 at the selected level and 236 through a labelled related-level or related-example resource. The remaining 21 have no curated match. Some topics have only study links or only practice links. Personal links remain available for every topic.

Links were selected from provider search results and checked against specific pages or PDFs where possible. The catalogue includes Save My Exams, Physics & Maths Tutor, Oak National Academy and BBC Bitesize resources. The web opening tool was used to check selected destinations and replace failed opens where possible. Supplemental links were checked against indexed provider pages. Access can change, and a successful web opening does not guarantee access for every learner. Save My Exams offers limited free access and may require a subscription for additional material. Its [access guide](https://www.savemyexams.com/learning-hub/support/is-save-my-exams-free/) describes the current options.

The app stores URLs and metadata only. It does not copy provider content or send learner data to a resource provider. External links open in a new tab. Update the relevant resource module after verifying a destination and its actual topic and qualification. The catalogue and matching tests catch invalid identifiers and unexpected hosts.

## Maintenance report

Run `node tools/topic-resource-report.mjs` to count catalogue coverage by subject. Add `--missing` to list topics without a study or practice link, or `--json --missing` for machine-readable output. Study links include revision notes, explicitly labelled lesson resources and worked examples. Practice links include question sets and worksheets. The report counts labelled related-level resources in the type totals and separates them from selected-level coverage.
