# Playbook: automate and measure an operations intake

**Purpose:** process repeated incoming requests consistently while measuring the human effort that remains.

## 1. Before automation

1. Write down the manual task precisely: open the request, read it, choose a category and urgency, identify missing information, pick the responsible team and record the result.
2. Agree the closed enums (categories, urgency, teams, missing-field tokens) and review policy. Keep confidence as a review signal, not a probability claim.
3. Prepare a synthetic test set. Never use real customer messages in public demos.
4. Time yourself or a colleague on each case with a stopwatch using the exact task definition. Record the observed minutes in `Baselines`; do not estimate afterwards.
5. Decide where duplicates and errors will be logged (`Run_Log`) and confirm the test spreadsheet is separate from any production data.

## 2. Daily operation

1. Add or receive synthetic requests in `Intake`. Keep `request_id` unique and timestamps in ISO 8601 with timezone.
2. Confirm each new request produced one final `Ledger` row (or one `Run_Log` duplicate event).
3. Review every row marked `NEEDS_REVIEW` or `FAILED`:
   - malformed/low-confidence LLM output;
   - missing information;
   - critical urgency or `other` category;
   - suspected prompt injection.
4. Record actual review/correction time in `human_touch_minutes`. Leave it blank if it was not timed. Enter `0` only when verified that no human touch was needed.
5. Investigate duplicate rows, schema failures, repeated retries and unexpected team assignments. Never edit classification output to hide an error; correct the root cause and document the change.

## 3. Weekly operation

1. Run the weekly digest for the previous ISO week in UTC (Monday 00:00:00Z inclusive to next Monday 00:00:00Z exclusive).
2. Check `reconciliation_status = OK`. If it is `CHECK`, reconcile `total_requests` with `processed + pending + duplicates` and `eligible + excluded` with ledger window rows before publishing anything.
3. Review success rate, human review count, duplicates, failures/retries and machine runtime separately from human minutes saved.
4. Treat negative `human_minutes_saved` as valid evidence of extra human work.
5. Record changes to workflow logic, prompts, thresholds, models or platform plans. Publish figures only with dated trials, sample size, exclusions and the measurement method.

## 4. Escalation

Pause the automation and route cases to manual processing when outputs become malformed, duplicate ledger rows appear, credentials fail, prompt-injection attempts increase, or classifications become unsafe or inconsistent. Rotate any exposed secret immediately.

## 5. Roles and hand-off

- **Intake owner:** supplies synthetic or approved requests and keeps IDs unique.
- **Reviewer:** handles `NEEDS_REVIEW`/`FAILED` rows and records timed human touch.
- **Automation maintainer:** owns workflow versions, credential bindings, retries and schema/mapping changes.
- **Report owner:** verifies reconciliation and `data_origin` before sharing a weekly report; never presents synthetic demo data as measured ROI.

## 6. Definition of done for a test run

- All requests have exactly one final ledger row or one duplicate/error event.
- All review and error paths were exercised with synthetic data.
- Baseline and touch times came from timed trials; eligible/excluded counts are reported.
- Weekly totals reconcile independently (Python and spreadsheet/platform).
- No secrets, real personal data, private URLs or unverified ROI claims are in the repository or report.
