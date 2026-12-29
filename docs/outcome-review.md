# Offline review of independent questions

The review utility exports the original independent outcome checks and worked practice banks. It runs locally and does not read learner profiles or call a model. Packets include answer keys and explanations. Share them only with intended reviewers.

## Create a packet

Run from the repository root using the project Python environment.

```powershell
.\.venv\Scripts\python.exe tools/outcome_review.py export --bank outcome --topic gcse-fractions --output fractions-review.json
.\.venv\Scripts\python.exe tools/outcome_review.py export --bank practice --output practice-review.json
```

Use `--bank all` for both banks. Omit `--topic` to include every topic in the selected bank. The topic value is the bank's exact topic ID. The output file must not already exist, which protects existing review work. The same bank content and scope produce the same fingerprint and packet.

## Review the packet

Edit only the `review` object for each item. Set `decision` to `approve`, `revise` or `reject`. Leave unreviewed items as `pending`. Add a note explaining revisions and rejections. A reviewer label is optional and is a self-reported label only. The tool does not establish reviewer identity, qualifications or independence.

Review the prompt, options, correct index and explanation together. Check the syllabus level, correctness, ambiguity, accessibility and whether distractors are plausible. Check parallel forms for coverage and comparable difficulty. Approval records a human decision about the displayed content. It does not establish measured reliability or learning impact.

```powershell
.\.venv\Scripts\python.exe tools/outcome_review.py report fractions-review.json
.\.venv\Scripts\python.exe tools/outcome_review.py report fractions-review.json --json
```

The report identifies pending, invalid, changed, missing and removed questions. A changed question or metadata invalidates its previous decision. Changes to the packet's content are also flagged. Export a fresh packet and review changed items again. The content fingerprints detect accidental changes and are not digital signatures.

The command exits with `0` when all current items are approved and the packet is intact, `1` when review is required, and `2` for an unreadable or malformed packet or command error. A report can be saved by redirecting standard output. Keep review files outside version control unless their inclusion is intentional.
