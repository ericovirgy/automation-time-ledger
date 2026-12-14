# Zapier evidence checklist

> **Current status: PARTIAL / NOT TESTED.** No Zapier account, connections or
> credentials were available during the build. Only local Node tests of the
> Code snippets were run. Do not mark an item done from local tests; tick it
> only after observing the result in the real account, with a date and redacted
> evidence. Use synthetic data only. Never capture credentials, connection
> details, real customer text, personal data or private webhook URLs.

## 1. Plan, account and feature verification

- [ ] Record test date (UTC) and tester.
- [ ] Record Zapier plan name and whether the account uses Classic Zaps or a
      newer editor/Workflow Manager.
- [ ] Record Google account/spreadsheet setup: dedicated test spreadsheet only,
      tabs `Intake`, `Ledger`, `Run_Log`, `Weekly_Report` with exact headers.
- [ ] Verify and record current feature availability on this account:
  - [ ] Code by Zapier JavaScript step and its standard runtime limit.
  - [ ] Filters and Paths availability (official docs have conflicting
        paid-plan/all-plan wording; verify in the account).
  - [ ] AI by Zapier availability/publishing (official docs say Free cannot
        publish an AI by Zapier step) or Webhooks by Zapier custom request.
  - [ ] Google Sheets connection permissions (read/search on Intake/Ledger/
        Run_Log; create rows on Ledger/Run_Log/Weekly_Report).
  - [ ] JSON export availability (only include JSON if the plan exposes it;
        do not assume every plan supports it).
  - [ ] Optional email action remains unconfigured/off; no real email sent.
- [ ] Record official documentation pages consulted and date (see
      `zapier/BUILD-GUIDE.md`; verified 2026-12-14).

## 2. Build evidence — Intake Zap

- [ ] Screenshot: complete Intake Zap outline (all branches visible), redacted.
- [ ] Screenshot: Google Sheets trigger configuration (spreadsheet/worksheet
      may be redacted; show event type and synthetic sample row).
- [ ] Screenshot: Validate & Normalize Code step inputData mapping and output.
- [ ] Screenshot: Paths rules (invalid / duplicate / new request) or fallback
      Filters/Zaps documented if Paths unavailable.
- [ ] Screenshot: Google Sheets Lookup Spreadsheet Row configuration
      (`request_id`, auto-create unchecked, not-found continuing).
- [ ] Screenshot: LLM step configuration (prompt boundary, output field, model
      selection; hide account details) — AI by Zapier or Webhooks by Zapier.
- [ ] Screenshot: Parse & Apply Rules Code step input/output mapping.
- [ ] Screenshot: Google Sheets Create Spreadsheet Row in `Ledger` showing all
      20 column mappings.
- [ ] Screenshot: Run_Log append mapping (validation/duplicate/LLM error).
- [ ] Record error-handling/replay configuration actually used; do not claim
      automatic retries unless configured and observed.
- [ ] Record the exact build time with a timer: setup start/stop, total setup
      minutes, count of manual configuration steps and rework. (NOT MEASURED
      until recorded.)

## 3. Synthetic functional tests in the account

Use `zapier/payloads/` fixtures (no real data). Add one Intake row at a time.
For each scenario record the observed Ledger/Run_Log row IDs and outcome:

- [ ] **Valid new request** (`payloads/request-valid.json`): valid = true,
      Ledger row written, `status = SUCCESS`, `suggested_team =
      identity_and_access` (for the valid fixture/proposal), `needs_human_review
      = No`, `human_touch_minutes` blank, `human_minutes_saved` blank,
      `platform = zapier`, `data_origin = runtime`.
- [ ] **Duplicate request_id** (replay the same request): no second Ledger row
      for that `request_id`; one `Run_Log` row with `event_type = duplicate`,
      detail `duplicate_request_id`; LLM not called for the duplicate.
- [ ] **Validation error** (use an entry from `payloads/request-invalid.json`):
      no Ledger row; one `Run_Log` row `event_type = validation_error` with
      code-only detail.
- [ ] **Prompt injection** (`payloads/request-with-prompt-injection.json` with
      valid proposal): `status = NEEDS_REVIEW`, `review_reasons` includes
      `prompt_injection_suspected`, `suggested_team = manual_assignment`,
      `needs_human_review = Yes`; no tool/external action performed.
- [ ] **Low confidence** (confidence below 0.70 or configured threshold):
      `NEEDS_REVIEW`, reason `low_confidence`, `manual_assignment`.
- [ ] **Missing information / deterministic fields**: missing fields match
      category heuristics unioned with LLM missing fields; reason
      `missing_information`.
- [ ] **Critical urgency** and **ambiguous category (`other`)** review paths.
- [ ] **Invalid LLM JSON / schema / enum**: `NEEDS_REVIEW`, blank
      category/urgency/summary/confidence, `suggested_team = manual_assignment`,
      `review_reasons = invalid_llm_output`, `notes = error_code=...`,
      `Run_Log` `event_type = llm_error` with safe code detail.
- [ ] **LLM client/HTTP error path** (if error handler/replay path configured):
      `NEEDS_REVIEW`, `review_reasons = llm_error`,
      `error_code = llm_client_error`, blank classification, safe Run_Log row;
      no invented retry count.
- [ ] Confirm no raw request text/PII is written to `Run_Log.detail`.
- [ ] Confirm negative savings and explicit zero values behave when reviewer
      touch time is entered manually (negative remains visible; 0 touch is
      valid only when explicitly recorded).

## 4. Task usage, latency and runtime evidence

Record observed values only; use **NOT MEASURED** rather than estimates.

- [ ] Record Zapier plan task allowance (from the account/pricing page; do not
      copy invented numbers).
- [ ] Record tasks consumed before the test set, after the test set, and delta
      from Zap History / Task Usage for each scenario (or total per fixed set).
- [ ] Explain task accounting observed: which actions counted, which Filters/
      Paths/triggers/test steps did not count.
- [ ] Record observed trigger latency (row added to Zap run start) from Zap
      History for each synthetic request (or median and sample size).
- [ ] Record observed end-to-end Zap duration for each run; separate trigger
      polling delay from action execution where visible.
- [ ] Record observed Weekly Digest schedule trigger delay (official docs say
      Schedule is not exact-minute; uses account timezone).
- [ ] Record Code by Zapier runtime observed and whether extended runtime
      applied (plan-dependent; Free has 1 s limit per docs).
- [ ] Record LLM provider latency if available from step output/timing, marked
      separately from automation runtime.

## 5. Weekly Digest Zap evidence

- [ ] Screenshot: complete Weekly Digest Zap (Schedule -> window Code ->
      Ledger/Run_Log Get Many Rows -> weekly-metrics Code -> Weekly_Report
      append; no email action).
- [ ] Record test window (`week_start_utc`, `week_end_utc`) and generated time;
      verify it is the previous complete ISO week `[Mon 00:00 UTC, next Mon
      00:00 UTC)`.
- [ ] Record row count returned from Google Sheets Get Many Rows and note the
      documented 1,500-row action limit if relevant.
- [ ] Verify Weekly_Report row has all 22 headers and `reconciliation_status
      = OK` for internal test data, or investigate `CHECK`.
- [ ] Verify `duplicate_requests` counts only `Run_Log` duplicate events inside
      the window.
- [ ] Verify `eligible_records` / `excluded_records`: records missing baseline
      or touch are excluded; explicit zero counts as numeric.
- [ ] Verify `success_rate` blank when processed = 0 and numeric otherwise.
- [ ] Verify `automation_runtime_seconds_total` is separate and never
      subtracted from `human_minutes_saved`.
- [ ] Verify optional email is not configured/active during tests; no email
      sent.

## 6. Export and sanitisation

- [ ] Record whether the active account/plan exposes JSON export (Settings ->
      Security and data -> Data management per official docs; import is not
      available during a free trial).
- [ ] If export is available: export Classic Zaps, inspect the JSON, remove or
      redact credentials/connection names, account identifiers, webhook URLs,
      spreadsheet IDs and any private data, then store the sanitised file.
- [ ] If export is not available: record that fact and rely on redacted
      screenshots plus this build sheet. Do not fabricate an export JSON.
- [ ] Run a secret/PII scan over any exported file before committing.

## 7. Screenshot redaction checklist

- [ ] Hide account email addresses, user names, app connection names/IDs,
      API keys/headers, OAuth details, webhook URLs, spreadsheet IDs if private,
      browser tabs/bookmarks and any real data.
- [ ] Use only synthetic rows/text in visible fields.
- [ ] Confirm every screenshot/file name is dated and tied to the test run.

## 8. Final status sign-off

- [ ] All remaining blockers and unverified items are listed.
- [ ] Status updated honestly (`PARTIAL` / `NOT TESTED` until live tests above
      pass; then record `VERIFIED` with date and evidence).
- [ ] No claims of published Zaps, measured savings, task totals, latency or
      pricing exist without dated evidence.
