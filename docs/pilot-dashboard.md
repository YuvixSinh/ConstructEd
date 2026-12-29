# Operator pilot decision report

Run the dashboard from the project root in the app environment.

```powershell
python -m tools.pilot_dashboard
python -m tools.pilot_dashboard --from-date 2026-12-01 --through-date 2026-12-29
python -m tools.pilot_dashboard --help
```

The default backend follows `LEARNER_DATABASE_URL` when configured and otherwise
reads the configured SQLite stores and spend file. Use `--backend sqlite` with
`--memory-db`, `--brains-db` and `--ledger` to select local copies. Use
`--backend postgres` with `LEARNER_DATABASE_URL` and the PostgreSQL
dependencies to read the shared database. The report opens SQLite files
read-only and uses a read-only, repeatable-read PostgreSQL transaction. SQLite
stores and the JSON ledger are read separately, so their snapshots may reflect
slightly different moments. Missing files or tables are reported as missing and
are never created by this command.

## Reading the report

- Feedback contains the latest voluntary response per bot. It measures reported
  usefulness and intent among respondents.
- Paid pilot data includes all currently recorded offers, payments and
  cumulative refunds. A purchase means a payment was recorded against an
  offer. The recorded offer-to-payment ratio is not an estimate of market
  conversion. Offers have no expiry or cohort matching in this report.
- Lesson counts come from current saved snapshots. Week-two return is a
  completed lesson between 7 and 14 days after the first completion, for
  profiles with at least 14 days of observation. The stored update time is a
  proxy for completion time. Browser-local profiles may split one person
  across devices.
- Usage covers the selected UTC dates and `--purpose`, which defaults to
  `live`. The default date range is the last 30 days. Detailed records are
  retained for approximately 90 days. Older ledgers may contain lifetime spend
  only. Failed calls and responses without usage metadata are excluded.
  Reconcile estimates with provider billing.

These sections describe different populations and time scopes. The report
cannot link respondents, purchasers, learners and model calls. Review individual
cohort and price results with `python -m tools.pilot_sales report` in the
appropriate private operator environment. Reconcile manual offer, payment and
refund entries with the actual payment records.

The optional hosted checkout creates an offer reference when a browser profile
opens the offer. Use that reference when manually recording confirmed payments
and refunds. Repeated opens for the same profile, cohort and price reuse the
reference. An offer can exist even if the learner never visits checkout.

## Suggested gates

The default gates are illustrative operating thresholds for a controlled pilot.
They have not been validated as a commercial launch criterion. The report
includes the exact settings and results used for each run.

| Gate | Minimum recorded sample | Suggested threshold |
| --- | --- | --- |
| Usefulness | 10 survey responses | Mean at least 4 out of 5 |
| Recorded offer-to-payment ratio | 20 offers | At least 20% |
| Refund rate | 5 recorded purchases | At most 10% of purchases refunded in any amount |
| Week-two return | 10 eligible profiles | At least 30% |
| Estimated model cost | 20 reported responses with positive total estimated cost | At most USD 0.03 per reported response |

Each gate returns `pass`, `review` or `insufficient_data`. The suggested
decision is `investigate` when any observed gate needs review, `collect_data`
when any gate lacks sufficient data and none needs review, and
`continue_pilot` when all pass. Continue to evaluate independent learning
outcomes, quality, support costs, retention and real billing before a launch
decision. Cost per model response is not cost per learner or lesson.

Override thresholds with the matching options shown by `--help`. For example

```powershell
python -m tools.pilot_dashboard --min-offers 40 --min-conversion 0.25 --max-usd-per-response 0.02
```

For reproducibility, retain the report, settings, observation timestamp and
the corresponding controlled data snapshot. The report reads current data and
does not reconstruct past feedback, refunds or lesson states. Date flags apply
only to usage.

## Privacy

The output omits profile IDs, bot IDs, offer IDs, cohort labels, lesson content
and individual survey responses. Small groups and sparse breakdowns are
suppressed using `--min-group` (default 5). A `null` breakdown or
`outcomes_suppressed` indicates suppression. `missing` indicates the source
was unavailable, `legacy_only` indicates no detailed usage ledger, and an
available count of zero means zero records in that source. Gates can show
insufficient data even when a source is available.

Suppression offers limited protection and is not formal anonymization. Keep
reports in the operator environment, especially for small pilots. Increasing
`--min-group` also requires all minimum sample settings to be at least that
size. Avoid publishing cohort or price breakdowns that could be combined with
outside information to identify people.
