# Zapier evidence checklist

> **Current status: BLOCKED for live qualification / PARTIAL / NOT TESTED.**
> No authorised Zapier account, managed connections, credentials or dedicated
> Google Sheets test workbook were available during the build. No Zap was
> built, published, enabled or run in Zapier. Only offline Node tests of the
> Code snippets and shared fixtures were run (last run 2026-12-14: 49 tests
> passed, 0 failed); that is local component evidence only and **not** live
> evidence. Live qualification stays **BLOCKED / NOT TESTED** until a human
> tester provides the prerequisites in section 0. Do not tick a live item from
> local tests, estimates or assumptions; tick it only after observing the
> result in a real authorised account, with a UTC date and redacted evidence.
> Use synthetic data only. Never capture credentials, connection secrets, real
> customer text, personal data or private webhook URLs.

## 0. Blocking prerequisites (all required before any live test)

- [ ] Authorised Zapier test account and named human tester are available; no
      personal or production account is used without explicit authorisation.
- [ ] Dedicated Google Sheets **test** workbook was created (not production,
      synthetic rows only) with tabs named exactly `Intake`, `Ledger`, `Run_Log`
      and `Weekly_Report` and exact row-1 headers:
  - [ ] `Intake` (7): `request_id`, `received_at`, `source`, `subject`,
        `message`, `baseline_manual_minutes`, `processing_status`.
  - [ ] `Ledger` (20): `request_id`, `processed_at_utc`, `platform`, `status`,
        `category`, `urgency`, `summary`, `missing_fields`, `suggested_team`,
        `confidence`, `needs_human_review`, `review_reasons`,
        `baseline_manual_minutes`, `human_touch_minutes`,
        `automation_runtime_seconds`, `human_minutes_saved`, `retry_count`,
        `workflow_run_id`, `data_origin`, `notes`.
  - [ ] `Run_Log` (7): `event_id`, `occurred_at_utc`, `request_id`, `platform`,
        `event_type`, `detail`, `data_origin`.
  - [ ] `Weekly_Report` (22): `week_start_utc`, `week_end_utc`,
        `generated_at_utc`, `platform`, `data_origin`, `total_requests`,
        `processed_requests`, `pending_requests`, `successful_requests`,
        `success_rate`, `human_review_requests`, `duplicate_requests`,
        `failed_requests`, `retry_count`, `automation_runtime_seconds_total`,
        `baseline_total_minutes`, `human_touch_total_minutes`,
        `human_minutes_saved`, `eligible_records`, `excluded_records`,
        `reconciliation_status`, `notes`.
  - [ ] Timestamp columns are plain text before entering ISO strings; no
        pre-filled zeros for unmeasured human touch.
- [ ] Managed Google Sheets connection was created in Zapier with the needed
      permissions (read/search `Intake` and `Ledger`; create rows in `Ledger`,
      `Run_Log`, `Weekly_Report`); no OAuth/service-account secret is in Git,
      the workbook or screenshots.
- [ ] Approved classification LLM connection/endpoint is configured outside
      Git (AI by Zapier managed connection/BYOK or Webhooks by Zapier endpoint
      and header kept only in Zapier); model identifier recorded without keys;
      synthetic-only data sent.
- [ ] No email or messaging action is configured; notifications remain off and
      no email was sent.
- [ ] If any prerequisite is unavailable, record the date, missing item and
      **BLOCKED / NOT TESTED**; do not attempt trial creation, payment or
      external messaging to unblock it.

## 1. Plan, account and feature verification (manual UI observation only)

- [ ] Record test date (UTC) and tester.
- [ ] Record Zapier plan name and whether the account uses Classic Zaps or a
      newer editor/Workflow Manager.
- [ ] Record account timezone and confirm test timezone (UTC or documented
      offset; Schedule uses account timezone per official docs).
- [ ] Record Google account/spreadsheet setup: dedicated test spreadsheet only,
      tabs/headers verified against section 0, OAuth connection name redacted.
- [ ] Verify and record current feature availability on this account:
  - [ ] Code by Zapier JavaScript step and its standard runtime limit.
  - [ ] Filters and Paths availability and exact operators; whether a Filter
        can sit inside a Path branch; how boolean/text `valid` and
        `Zap Data was found` conditions behave.
  - [ ] AI by Zapier availability/publishing (official docs say Free cannot
        publish an AI by Zapier step) or Webhooks by Zapier custom request
        availability, response field shape and HTTP-error behavior.
  - [ ] Google Sheets connection permissions (read/search on Intake/Ledger;
        create rows on Ledger/Run_Log/Weekly_Report) and Get Many Rows output
        JSON shape / row cap (official docs list 1,500 rows for Advanced).
  - [ ] JSON export availability (Settings -> Security and data -> Data
        management per official docs; import unavailable during free trial;
        do not assume every plan supports export).
  - [ ] Optional email action remains unconfigured/off; no real email sent.
- [ ] Record official documentation pages consulted and date (see
      `zapier/BUILD-GUIDE.md`; verified 2026-12-14).
- [ ] Record every plan/UI discrepancy or blocked UI label as **VERIFY IN
      ACCOUNT** with observed wording; do not invent feature availability,
      prices, task allowances, runtimes or latency.

## 2. Build evidence — Intake Zap

- [ ] Screenshot: complete Intake Zap outline (all branches visible), redacted.
- [ ] Screenshot: Google Sheets trigger configuration (spreadsheet/worksheet
      may be redacted; show event type and synthetic sample row).
- [ ] Screenshot: Validate & Normalize Code step inputData mapping and output
      (including an invalid-row output showing blank fields/error codes).
- [ ] Screenshot: Paths rules table (Path A `valid` = false; Path B `valid` =
      true; B1 `Zap Data was found` = true; B2 false; error Filter `event_type`
      = `llm_error`) or fallback Filters/Zaps documented if Paths unavailable.
- [ ] Screenshot: Google Sheets Lookup Spreadsheet Row configuration
      (`request_id`, auto-create unchecked, not-found behavior continuing with
      `Zap Data was found = false`).
- [ ] Screenshot: Build Validation/Duplicate Run_Log mappings (all 7 columns,
      safe `detail`, `data_origin = runtime`) and `now_iso` blank in real runs.
- [ ] Screenshot: LLM step configuration (prompt boundary/untrusted JSON,
      output field `proposal_json`, model selection; hide account details and
      keys) — AI by Zapier or Webhooks by Zapier with redacted endpoint/header.
- [ ] Screenshot: Parse & Apply Rules Code step input/output mapping including
      `now_iso` blank in real runs and optional fields.
- [ ] Screenshot: Google Sheets Create Spreadsheet Row in `Ledger` showing all
      20 column mappings.
- [ ] Screenshot: Run_Log append mapping (validation/duplicate/LLM error; all 7
      columns including `data_origin`).
- [ ] Screenshot/record: no email/messaging action exists; optional email off.
- [ ] Record error-handling/replay configuration actually used (or state none
      configured); do not claim automatic retries unless configured and
      observed.
- [ ] Record the exact build time with a timer: setup start/stop, total setup
      minutes, count of manual configuration steps and rework. **NOT MEASURED**
      until recorded.

## 3. Synthetic functional tests in the account

Use the exact inputs and field-by-field expected outputs in
`zapier/BUILD-GUIDE.md` "Acceptance test procedure" (Phases 1–3). Add one
Intake row at a time; keep local Node results separate from live evidence.
Every scenario below needs dated, redacted evidence: Zap History step output
(for isolated Code-step tests) and, when run end-to-end, the observed Ledger
row ID/row and Run_Log row ID/row plus actual synthetic LLM response. Do not
mark an E2E item done if only the isolated Parse step was tested, and vice
versa. All are currently untested.

- [ ] **Valid new request** (`payloads/request-valid.json` +
      `payloads/llm-proposal-valid.json` for isolated Parse):
  - [ ] Isolated Code-step evidence: `valid = true`, normalised UTC
        `received_at`, Ledger row with `status = SUCCESS`, category
        `access_request`, urgency `high`, team `identity_and_access`,
        confidence `0.92`, `needs_human_review = No`, blank `review_reasons`,
        baseline `12.5`, blank touch/saved, `platform = zapier`,
        `data_origin = runtime`; no Run_Log error fields.
  - [ ] E2E Intake evidence (if run): one Ledger row, no Run_Log row when no
        error; if the live model returned a different valid proposal, record
        actual proposal and rule-derived result rather than claiming fixture
        values.
- [ ] **Duplicate request_id** (replay accepted valid request):
  - [ ] Evidence: no second Ledger row for that `request_id`; one `Run_Log`
        row `event_type = duplicate`, `detail = duplicate_request_id`, LLM
        step not run; `data_origin = runtime`.
- [ ] **Validation error** (each entry from `payloads/request-invalid.json` or
      at least one; record which):
  - [ ] Evidence: no Ledger row, no LLM call; one `Run_Log` row
        `event_type = validation_error`, safe code-only `detail` matching the
        fixture (e.g. `invalid_request_id`, `invalid_received_at`,
        `invalid_source`, `invalid_subject`, `invalid_baseline`), blank
        `request_id`, `data_origin = runtime`.
- [ ] **Prompt injection** (`payloads/request-with-prompt-injection.json` with
      valid proposal for isolated Parse):
  - [ ] Evidence: Ledger `status = NEEDS_REVIEW`, `review_reasons` includes
        `prompt_injection_suspected`, `suggested_team = manual_assignment`,
        `needs_human_review = Yes`; if proposal valid, category/summary/
        confidence retained; no tool or external action; Run_Log only if LLM
        error occurred.
- [ ] **Low confidence** (`payloads/llm-proposal-low-confidence.json`,
      confidence 0.42; inline synthetic software request from guide):
  - [ ] Evidence: `NEEDS_REVIEW`, `review_reasons = low_confidence`,
        `suggested_team = manual_assignment`, confidence retained, missing
        fields blank for that fixture; boundary `0.70` -> `SUCCESS` and
        `0.699` -> review if tested; no Run_Log row.
- [ ] **Missing information / deterministic union** (guide synthetic
      request/proposal):
  - [ ] Evidence: `missing_fields` union matches deterministic heuristics +
        LLM fields in canonical order (`account_identifier;application_or_software`
        for guide fixture; adding `contact_method` appears last); reason
        `missing_information`, `NEEDS_REVIEW`, `manual_assignment`.
- [ ] **Critical urgency** and **ambiguous category (`other`)** paths:
  - [ ] Evidence: `NEEDS_REVIEW` with `critical_urgency` and/or
        `ambiguous_category`, team `manual_assignment`, classification fields
        retained (unless LLM output invalid), no Run_Log row for review-only
        results.
- [ ] **Invalid LLM JSON / schema / enum**
      (`payloads/llm-proposal-invalid-enum.json`, raw `not json`, fences,
      duplicate keys, extra keys, invalid confidence etc.):
  - [ ] Evidence: Ledger `NEEDS_REVIEW`, blank category/urgency/summary/
        missing_fields/confidence, team `manual_assignment`, reason
        `invalid_llm_output`, `notes = error_code=llm_json_invalid` or
        `error_code=llm_schema_invalid`; Run_Log `event_type = llm_error`
        with matching safe `detail`; classification not invented.
- [ ] **LLM client/HTTP error path** (isolated `llm_client_error = true` or
      malformed `llm_response_json`; hard failure/error handler only if
      configured and observed):
  - [ ] Evidence: `NEEDS_REVIEW`, `review_reasons = llm_error` (plus
        `prompt_injection_suspected` if heuristic matches), `error_code =
        llm_client_error`, blank classification, `notes =
        error_code=llm_client_error`, Run_Log `event_type = llm_error`,
        `detail = llm_client_error`; `retry_count = 0` unless real retry count
        recorded; if hard failure unhandled, record failed Zap run and absence
        of rows.
- [ ] **Formula-like summary sanitization** (guide synthetic info request):
  - [ ] Evidence: Ledger `summary` begins with apostrophe before `=`, `+`,
        `-`, `@`, tab or CR prefix; raw text not written to Run_Log or other
        columns.
- [ ] Confirm no raw request text, subject, message or PII is written to
      `Run_Log.detail` or `notes`; only safe codes/canonical values.
- [ ] Confirm negative savings and explicit zero values behave when reviewer
      touch time is entered manually (negative remains visible; 0 touch is
      valid only when explicitly recorded; blank stays blank).
- [ ] Confirm missing timer/baseline produce blank runtime/baseline, not 0;
      explicit baseline 0 stays 0.

## 4. Task usage, latency and runtime evidence

Record observed values only; use **NOT MEASURED** rather than estimates.
Current status: **NOT MEASURED** (no account used).

- [ ] Record Zapier plan task allowance observed in account/pricing UI; do not
      copy invented numbers or prices.
- [ ] Record tasks consumed before the fixed test set, after it, and delta
      from Zap History / Task Usage per scenario or for the fixed set.
- [ ] Explain observed task accounting: which actions counted, which Filters/
      Paths/triggers/test steps did not, whether lookup miss consumed a task,
      and any extended runtime or AI tier multiplier observed.
- [ ] Record observed trigger latency (row added to Zap run start) from Zap
      History for each synthetic request (or median and sample size).
- [ ] Record observed end-to-end Zap duration for each run; separate trigger
      polling delay from action execution where visible.
- [ ] Record observed Weekly Digest schedule trigger delay (official docs say
      Schedule is not exact-minute; uses account timezone).
- [ ] Record Code by Zapier runtime observed and whether extended runtime
      applied (plan-dependent; docs list Free 1 s limit).
- [ ] Record LLM provider latency if available from step output/timing, marked
      separately from automation runtime.
- [ ] Record all as **NOT MEASURED / BLOCKED** if the account is unavailable;
      never infer from local Node execution.

## 5. Weekly Digest Zap evidence

- [ ] Screenshot: complete Weekly Digest Zap (Schedule -> window Code ->
      Ledger/Run_Log Get Many Rows -> weekly-metrics Code -> Weekly_Report
      append; no email action).
- [ ] Record test window (`week_start_utc`, `week_end_utc`) and generated time;
      verify previous complete ISO week `[Mon 00:00 UTC, next Mon 00:00 UTC)`.
- [ ] Record row count returned from Google Sheets Get Many Rows and note the
      documented 1,500-row action limit if relevant.
- [ ] Deterministic fixture acceptance (`payloads/ledger-weekly.json`,
      `payloads/run-log-weekly.json`, window `2026-12-07T00:00:00Z` to
      `2026-12-14T00:00:00Z`, generated `2026-12-14T07:00:00Z`): observed
      Weekly_Report row matches all 22 expected fields:
      `platform = zapier`, `data_origin = runtime`, `total_requests = 6`,
      `processed_requests = 4`, `pending_requests = 1`,
      `successful_requests = 2`, `success_rate = 0.5`,
      `human_review_requests = 2`, `duplicate_requests = 1`,
      `failed_requests = 1`, `retry_count = 3`,
      `automation_runtime_seconds_total = 34.5`,
      `baseline_total_minutes = 16`, `human_touch_total_minutes = 9`,
      `human_minutes_saved = 7`, `eligible_records = 3`,
      `excluded_records = 2`, `reconciliation_status = OK`, blank `notes`.
  - [ ] Isolated weekly-metrics Code step evidence.
  - [ ] End-to-end Weekly Digest row evidence (if run).
- [ ] Verify `duplicate_requests` counts only matching-origin `Run_Log`
      duplicate events inside the half-open window (start included, end
      excluded); `validation_error`/`llm_error` ignored.
- [ ] Verify `data_origin` filtering: `synthetic_demo` rows/events excluded
      from runtime report; non-blank row with missing/invalid `data_origin`
      fails visibly; malformed timestamp/status/timing fails visibly rather
      than writing guessed numbers.
- [ ] Verify `eligible_records` / `excluded_records`: missing baseline or
      touch excluded; explicit zero counts as numeric.
- [ ] Verify `success_rate` blank when processed = 0 and numeric otherwise.
- [ ] Verify `automation_runtime_seconds_total` is separate and never
      subtracted from `human_minutes_saved`; negative savings visible.
- [ ] Verify optional email is not configured/active during tests; no email
      sent.

## 6. Export and sanitisation

- [ ] Record whether the active account/plan exposes JSON export (Settings ->
      Security and data -> Data management per official docs; import is not
      available during a free trial). If blocked/unavailable, record that fact.
- [ ] If export is available: export Classic Zaps, inspect the JSON, remove or
      redact credentials/connection names, account identifiers, webhook URLs,
      spreadsheet IDs and any private data, then store only the sanitised file.
- [ ] If export is not available: rely on redacted screenshots plus this build
      sheet. Do not fabricate an export JSON.
- [ ] Run a secret/PII scan over any exported file before committing.
- [ ] Record blocked/no-account state rather than inventing export output.

## 7. Screenshot redaction checklist

- [ ] Hide account email addresses, user names, app connection names/IDs,
      API keys/headers, OAuth details, webhook URLs, spreadsheet IDs if private,
      browser tabs/bookmarks and any real data.
- [ ] Use only synthetic rows/text in visible fields.
- [ ] Confirm every screenshot/file name is dated and tied to the test run.
- [ ] No credentials, tokens or private endpoints appear in screenshots,
      exports, logs or repository files.

## 8. Final status sign-off

- [ ] All remaining blockers and unverified items are listed.
- [ ] Status updated honestly: **BLOCKED / NOT TESTED** while prerequisites or
      live tests are missing; **PARTIAL** only where some live items were
      observed and others remain; record **VERIFIED** only after all live
      acceptance evidence is dated, reviewed and stored.
- [ ] Current blocker explicitly recorded with date: no authorised Zapier
      account/connections/dedicated test workbook available; nothing built,
      published or tested; local Node tests are not live evidence.
- [ ] No claims of published Zaps, measured savings, task totals, latency,
      export JSON, plan availability or pricing exist without dated evidence.
