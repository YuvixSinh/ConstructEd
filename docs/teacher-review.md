# Teacher review of original assessments

The offline review tool covers the authored practice bank and the original
independent-check forms. It includes the question, options, answer and
explanation, with topic and curriculum level. Practice source references are
included where available. It does not cover on-demand AI-generated questions
or verify a reviewer's identity.

## Create a review packet

From the repository root, using the project's Python environment:

```powershell
.\.venv\Scripts\python.exe -m tools.teacher_review export --bank outcome --topic gcse-fractions --output gcse-fractions-review.json
.\.venv\Scripts\python.exe -m tools.teacher_review report gcse-fractions-review.json
```

Omit `--topic` to include the whole selected bank. Use `--bank practice` for
practice questions or `--bank all` for both banks. Export creates a new file
and refuses to overwrite an existing one. Every item starts pending.

## Record a review

Give the packet to a teacher with the relevant subject and level expertise.
After the teacher has reviewed the actual item, record their supplied decision
and actual review date. The following command shows the format. Replace the
capitalised values with the teacher's information.

```powershell
.\.venv\Scripts\python.exe -m tools.teacher_review decide gcse-fractions-review.json --key outcome:gcse-fractions:A:A1 --decision approve --reviewer REVIEWER_ID --reviewed-at YYYY-MM-DD
```

Decisions are `approve`, `revise` or `reject`. The last two require
`--notes` explaining the issue. For multiple reviewed items, use
`decide-batch PACKET --decisions FILE`, where FILE is a JSON array of objects
with `key`, `decision`, `reviewer`, `reviewed_at` and optional `notes`.
Each item needs its own explicit decision. A batch is written only if every
entry is valid and matches the current question.

The tool records the supplied reviewer information and decisions. It cannot
establish whether a reviewer is a qualified teacher. Keep review packets in an
appropriate local location and share only with the intended reviewers.

## Check coverage and changes

```powershell
.\.venv\Scripts\python.exe -m tools.teacher_review report gcse-fractions-review.json --json
.\.venv\Scripts\python.exe -m tools.teacher_review sync gcse-fractions-review.json
```

The report groups coverage by subject, level and bank. It marks changed
questions stale and identifies missing or removed items. Sync preserves
decisions for unchanged items, resets changed items to pending and adds new
items as pending. Removed items leave the current packet, so retain a copy of
the previous packet if an audit trail is needed. Teachers should review the
changed content again before a new decision is recorded.

The report exits with 0 when all current items in the selected scope are
approved, 1 when review is still required and 2 for a tool or input error.
This is an offline readiness report. It does not change which questions the
live app serves.
