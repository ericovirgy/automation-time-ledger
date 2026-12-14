# n8n workflow exports

Sanitised workflow definitions for Automation Time Ledger.

> **Status: PARTIAL — import and isolated mocked-IO runtime verified in n8n 2.50.11; live external execution NOT TESTED.**
> The two JSON files are exported-format workflow definitions whose node types,
> type versions and parameters were checked against official n8n documentation
> and the official `n8n-nodes-base` npm package metadata on 2026-12-14.
> On 2026-12-14 both files imported successfully into a local temporary n8n
> 2.50.11 instance (`Importing 1 workflows... Successfully imported 1 workflow.`
> for each file, then listed by `list:workflow`). A round-trip
> `export:workflow --all` returned both workflows with `active: false`.
> `scripts/qualify_n8n_runtime.py` then executed production-derived test copies
> in that isolated temporary SQLite instance with Google Sheets/LLM external I/O
> replaced by local mocks (`MOCKED_EXTERNAL_IO`): 10 intake scenarios plus the
> weekly digest passed all assertions (local temporary execution IDs 1-11).
> No Google Sheets credentials, approved LLM endpoint or notification recipient
> were available, so live external execution remains `BLOCKED`/`NOT TESTED`.
> Re-run the synthetic procedure below in a configured test instance before
> claiming live end-to-end operation. See `docs/live-qualification.md` and
> `docs/evidence/n8n-runtime-qualification-2026-12-14.json`.

## Files

| File | Workflow | Trigger |
| --- | --- | --- |
| `request-intake.json` | Automation Time Ledger - Request Intake | Google Sheets Trigger, `Row Added` on `Intake` |
| `weekly-digest.json` | Automation Time Ledger - Weekly Digest | Schedule Trigger, every Monday at 07:00 UTC |

Both files have `active: false`, contain no credentials, no real spreadsheet
IDs, no real email addresses and no private URLs. Account-specific values use
`REPLACE_WITH_...` placeholders. `versionId` values are synthetic fixed UUIDs
so no instance identifier is leaked.

## Versions targeted and verified

Metadata checked on **2026-12-14**:

- Official `n8n-nodes-base` npm package latest version: **3.5.7**
  (tarball `https://registry.npmjs.org/n8n-nodes-base/-/n8n-nodes-base-3.5.7.tgz`).
- Official `n8n` npm package latest version: **2.50.11**.
- Target compatibility: n8n **2.50.x** or a compatible newer release that ships
  these node versions. Older releases may not support every `typeVersion` below.

| Node | Type | `typeVersion` | Verified in package source |
| --- | --- | --- | --- |
| Code | `n8n-nodes-base.code` | 2 | `Code.node.js` |
| Google Sheets Trigger | `n8n-nodes-base.googleSheetsTrigger` | 1 | `GoogleSheetsTrigger.node.js` |
| Google Sheets | `n8n-nodes-base.googleSheets` | 4.7 | `GoogleSheets.node.js` / `versionDescription.js` |
| HTTP Request | `n8n-nodes-base.httpRequest` | 4.5 | `HttpRequest.node.js` |
| If | `n8n-nodes-base.if` | 2.4 | `If.node.js` / `IfV2.node.js` |
| Schedule Trigger | `n8n-nodes-base.scheduleTrigger` | 1.4 | `ScheduleTrigger.node.js` |
| Send Email | `n8n-nodes-base.emailSend` | 2.1 | `EmailSend.node.js` |

Node parameters used here were checked against the same package source:
Google Sheets append uses `columns.mappingMode: "autoMapInputData"` with
`options.cellFormat: "RAW"` and `options.handlingExtraData: "ignoreIt"`;
HTTP Request uses `method`, `url`, `authentication`, `genericAuthType`,
`sendBody`, `contentType`, `specifyBody`, `jsonBody`, `options.response` and
node-level `retryOnFail` / `maxTries` / `waitBetweenTries` / `onError`;
Schedule Trigger uses `rule.interval` with `field: "weeks"`.

## Official sources consulted (2026-12-14)

- n8n export/import format: <https://docs.n8n.io/build/manage-workflows/export-and-import/>
- Code node and built-in methods: <https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code/>
- Execution metadata (`$execution.id`): <https://docs.n8n.io/build/code-in-n8n/cookbook/built-in-methods-and-variables-examples/execution/>
- Google Sheets Trigger: <https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.googlesheetstrigger/>
- Google Sheets node: <https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.googlesheets/>
- HTTP Request node: <https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/>
- HTTP Request version history: <https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/version-history/>
- Schedule Trigger: <https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.scheduletrigger/>
- Workflow settings and timezone: <https://docs.n8n.io/build/manage-workflows/configure-workflow-settings/>
- Error handling and retry settings: <https://docs.n8n.io/build/flow-logic/handle-errors-gracefully/>
- npm package metadata: <https://registry.npmjs.org/n8n-nodes-base/3.5.7> and the corresponding tarball source.

## Import and configuration

1. Use a clean n8n test instance and a **dedicated test spreadsheet/account**.
   Never use customer data or production credentials.
2. Create the spreadsheet tabs and headers exactly as documented in the
   project data dictionary/template (`Intake`, `Ledger`, `Run_Log`,
   `Weekly_Report`). Keep `received_at` as plain text in ISO 8601 with an
   explicit timezone (for example `2026-12-10T09:15:00Z`); if Google Sheets
   converts the cell to a serial date number, validation will reject it.
3. In n8n, open **Workflows -> Import from File** (or import the JSON from the
   workflow menu) and import `request-intake.json` and `weekly-digest.json`.
   Both are inactive after import.
4. Replace placeholders:
   - `REPLACE_WITH_GOOGLE_SHEET_ID` in every Google Sheets node and in the
     Google Sheets Trigger (or reselect the spreadsheet through the resource
     locator UI). Keep the exact tab names `Intake`, `Ledger`, `Run_Log`,
     `Weekly_Report`.
   - `https://REPLACE_WITH_LLM_HOST/v1/chat/completions` in the
     **Call LLM (OpenAI-compatible)** node with the approved OpenAI-compatible
     `/chat/completions` endpoint. Do not put an API key in the JSON or in a
     node parameter.
   - `REPLACE_WITH_LLM_MODEL` is the fallback model name in **Build LLM
     Request**. If your n8n instance exposes `LLM_MODEL` to Code nodes, that
     environment variable overrides the placeholder; otherwise edit the
     constant in that Code node after import.
   - Confidence threshold: default `DEFAULT_CONFIDENCE_THRESHOLD = 0.70` in
     the rule code. `LLM_REVIEW_CONFIDENCE_THRESHOLD` can override it when
     environment access is available to the Code node; otherwise edit the
     constant in **Parse LLM Output & Apply Rules**. Confidence is an
     uncalibrated model indicator, not a probability.
5. Bind managed credentials after import (never commit them):
   - **Google Sheets Trigger + Google Sheets nodes:** bind a Google Sheets
     OAuth2/service credential with access to the test spreadsheet. Required
     scopes/permissions: read `Intake`, `Ledger` and `Run_Log`; append to
     `Ledger`, `Run_Log` and `Weekly_Report`.
   - **Call LLM (OpenAI-compatible):** the node uses Generic Credential Type
     `httpHeaderAuth`. Create a managed Header Auth credential containing the
     provider header (for example an authorization header for the approved
     test provider). If the configured local endpoint requires no header,
     switch authentication to None in the imported copy. No key exists in this
     export.
   - **Optional email node:** **Send Weekly Email (Optional, Disabled)** has
     `disabled: true`, no credentials and placeholder sender/recipient values.
     Leave it disabled unless explicitly opted in. To enable later: replace
     both placeholders, bind an SMTP credential, review the content, then
     remove `disabled`.
6. Confirm workflow settings timezone is `UTC` (included in both JSON files).
   The weekly schedule is Monday at 07:00 UTC.

## Intake workflow logic

1. **Intake Row Added** polls the `Intake` tab for new rows.
2. **Validate & Start Timer** validates and normalises the six incoming
   fields: `request_id` pattern, ISO 8601 `received_at` with timezone converted
   to UTC, `source` enum, non-empty `subject` (1..300) and `message` (1..5000),
   optional `baseline_manual_minutes` 0..240 or null/blank. It starts the
   runtime timer and captures `$execution.id` when valid. Other Intake columns
   such as `processing_status` are ignored (this workflow does not write back
   to Intake).
3. Invalid rows go to **Build Validation Run_Log -> Append Run_Log
   (Validation)**, event type `validation_error` with code-only detail. No
   Ledger row is created.
4. Valid rows read the `Ledger` tab and **Check Duplicate** looks for the same
   `request_id`. A duplicate goes to **Build Duplicate Run_Log -> Append
   Run_Log (Duplicate)** (`event_type: duplicate`, detail
   `duplicate_request_id`) and stops. The LLM is not called for duplicates.
5. New requests go to **Build LLM Request**, which builds a fixed system
   message plus one user message containing `JSON.stringify({untrusted_request:
   ...})`. Subject and message are untrusted data; no external actions or model
   tool/function interfaces are exposed. **Call LLM (OpenAI-compatible)** sends
   the JSON body with bounded retries (`maxTries: 3`, `waitBetweenTries: 1000`,
   `onError: continueErrorOutput`).
6. Success output goes to **Parse LLM Output & Apply Rules**. It extracts
   `choices[0].message.content`, performs strict JSON parsing (rejecting
   markdown fences, duplicate keys and non-finite values), validates the exact
   proposal schema/enums, computes deterministic missing fields per category,
   unions them with the LLM missing fields, applies prompt-injection,
   confidence, critical-urgency and ambiguous-category review rules, and maps
   category to team. Any review reason forces `manual_assignment`,
   `needs_human_review: Yes` and `status: NEEDS_REVIEW`; otherwise
   `status: SUCCESS` and the category team.
   - Invalid JSON/schema becomes `NEEDS_REVIEW` with blank classification,
     `suggested_team: manual_assignment`, `review_reasons: invalid_llm_output`
     and safe `error_code` in `notes` (`llm_json_invalid` or
     `llm_schema_invalid`). Nothing is guessed.
7. HTTP/client errors that remain after retries go to **Build LLM Client Error
   Result**. **Documented policy:** this is recorded as `NEEDS_REVIEW` with
   `review_reasons: llm_error`, blank classification, `suggested_team:
   manual_assignment`, `error_code=llm_client_error` in notes and
   `retry_count: 2` (3 attempts including the initial call). It is written to
   Ledger and `Run_Log` (`event_type: llm_error`, detail `llm_client_error`).
   This follows the shared contract rule that LLM errors require review rather
   than an invented classification. The `FAILED` status remains part of the
   contract and weekly metrics; this workflow does not automatically write a
   `FAILED` Ledger row because a failed workflow execution is visible in n8n
   Executions and the LLM error is surfaced for human action in Ledger and
   Run_Log.
8. **Parse LLM Output & Apply Rules** writes one row to `Ledger` via **Append
   Ledger (Result)**. If the result has an `error_code`, **IF Log LLM Error**
   then appends `Run_Log` with `event_type: llm_error` and the safe code as
   detail.
9. **Append Ledger** maps the exact Ledger headers. `missing_fields` and
   `review_reasons` are joined with `;`, `needs_human_review` is `Yes`/`No`,
   `platform` is `n8n`, `data_origin` is `runtime`, `workflow_run_id` is the
   sanitised `$execution.id` or blank, `human_touch_minutes` and
   `human_minutes_saved` remain **blank** (not zero) until a reviewer records
   actual touch time, and `notes` only contains a safe `error_code=...` marker
   when applicable. Appends use `RAW` cell format and ignore extra input fields
   so untrusted text cannot become a spreadsheet formula or create extra
   columns.

### Ledger field mapping

| Ledger header | Source in workflow |
| --- | --- |
| `request_id` | validated `request_id` |
| `processed_at_utc` | UTC time when result is built |
| `platform` | `n8n` |
| `status` | `SUCCESS` or `NEEDS_REVIEW` |
| `category` | validated proposal category, blank on invalid/error |
| `urgency` | validated proposal urgency, blank on invalid/error |
| `summary` | validated proposal summary, blank on invalid/error |
| `missing_fields` | deterministic + LLM union, `;`-joined |
| `suggested_team` | deterministic category team, or `manual_assignment` on review/error |
| `confidence` | model confidence 0..1, blank on invalid/error |
| `needs_human_review` | `Yes` / `No` |
| `review_reasons` | canonical reasons, `;`-joined |
| `baseline_manual_minutes` | incoming numeric baseline, blank if null |
| `human_touch_minutes` | blank on append (reviewer records later) |
| `automation_runtime_seconds` | timer from validation start to before write, rounded to ms |
| `human_minutes_saved` | blank on append; computed when both baseline and touch are present |
| `retry_count` | `0` normal; `2` exhausted retry budget on HTTP error branch |
| `workflow_run_id` | valid `$execution.id` or blank |
| `data_origin` | `runtime` |
| `notes` | blank or safe `error_code=...` |

`Run_Log` columns are `event_id, occurred_at_utc, request_id, platform,
event_type, detail, data_origin`; detail is always a safe code, never message
text, and runtime workflow events write `data_origin = runtime`.
`IF Log LLM Error` is connected directly to the Parse node output (in parallel
with the Ledger append) so its item always carries `event_type`, `detail`,
`event_id` and `occurred_at_utc`; it does not depend on the Google Sheets append
output shape.

## Weekly digest workflow logic

- **Weekly Schedule (Mon 07:00 UTC)** uses `Schedule Trigger` typeVersion 1.4
  with weeks interval, Monday, hour 7, minute 0. Workflow timezone is `UTC`.
- **Calculate Previous ISO Week Window** computes the previous complete ISO
  week `[Monday 00:00 UTC, next Monday 00:00 UTC)` relative to the trigger
  time. An optional `trigger_at_utc` input field supports deterministic manual
  testing.
- **Read Ledger (Weekly)** and **Read Run_Log (Weekly)** read the full tabs
  (`alwaysOutputData: true`; the Run_Log read is `executeOnce: true`).
- **Aggregate Weekly Metrics** filters records and run-log events to the report
  `data_origin` (`runtime` for this workflow), ignoring blank/header rows and
  never mixing `synthetic_demo` rows into a runtime report. Non-blank rows with
  missing/empty/invalid `data_origin`, malformed timestamps, unknown statuses or
  out-of-range timing values fail explicitly instead of being silently dropped.
  It computes:
  - `duplicate_requests`: `Run_Log` rows with the matching origin,
    `event_type = duplicate` and `occurred_at_utc` inside the window;
  - all other metrics from Ledger rows with `processed_at_utc` inside the
    window: `total_requests = ledger_window + duplicates`,
    `processed = SUCCESS|NEEDS_REVIEW|FAILED`, `pending = ledger_window -
    processed`, `successful = SUCCESS`, `success_rate = successful/processed`
    or blank when processed is 0, `failed = FAILED`,
    `human_review_requests` for `needs_human_review = Yes`,
    `retry_count = sum(retry_count)`, and `automation_runtime_seconds_total` as
    the sum of non-null runtimes (reported separately, never subtracted from
    human savings);
  - eligible records are rows where both `baseline_manual_minutes` and
    `human_touch_minutes` are numeric (explicit `0` is numeric/eligible);
    `baseline_total_minutes`, `human_touch_total_minutes` and
    `human_minutes_saved = baseline_total - human_touch_total` include only
    eligible rows. Savings may be negative. `excluded_records = ledger_window -
    eligible_records`;
  - `reconciliation_status = OK` only if
    `total_requests = processed + pending + duplicates` and
    `eligible + excluded = ledger_window`, otherwise `CHECK`.
- **Append Weekly_Report** writes the exact `Weekly_Report` headers with
  `RAW`/`ignoreIt`. **Send Weekly Email (Optional, Disabled)** is disabled by
  default and has no credentials.

## Synthetic test procedure (to run in a live n8n instance)

These steps have **not** been executed in n8n yet; they are the acceptance test
to run once credentials and a test endpoint are bound.

1. Import both workflows, bind the Google Sheets credential and the LLM
   credential, replace the spreadsheet ID/LLM URL/model placeholder, and leave
   the optional email node disabled.
2. Add **one** synthetic row to `Intake` using the values in
   `zapier/payloads/request-valid.json` (with `baseline_manual_minutes = 12.5`).
   Use a stub/default response if needed only for a temporary local check; a
   deterministic expected classification for this fixture is `access_request`,
   `SUCCESS`, `identity_and_access`, `needs_human_review = No`,
   `human_touch_minutes` blank, `human_minutes_saved` blank and one Ledger row.
3. Add a second row with the same `request_id`. Expect **no new Ledger row**
   and one `Run_Log` row with `event_type = duplicate` and detail
   `duplicate_request_id`; confirm the LLM node was not called for the
   duplicate.
4. Add a row from `zapier/payloads/request-with-prompt-injection.json`. Expect
   `NEEDS_REVIEW`, `review_reasons` including `prompt_injection_suspected`,
   `suggested_team = manual_assignment`, `needs_human_review = Yes`, and no
   external action.
5. Exercise an invalid incoming row (for example an entry from
   `zapier/payloads/request-invalid.json`). Expect no Ledger row and one
   `Run_Log` row `validation_error` with code-only detail; fix the row and
   resubmit with a valid new `request_id`.
6. Configure a test endpoint that returns malformed JSON (or invalid enum
   fields) and one that fails repeatedly. Expect:
   - malformed JSON/schema -> one Ledger row `NEEDS_REVIEW`, blank
     classification, `invalid_llm_output`, `notes` containing
     `error_code=llm_json_invalid|llm_schema_invalid`, and one `Run_Log` row
     `llm_error`.
   - exhausted HTTP retries -> one Ledger row `NEEDS_REVIEW` with
     `review_reasons=llm_error`, `notes=error_code=llm_client_error`,
     `retry_count=2`, and one `Run_Log` row `llm_error`; confirm the execution
     shows the retry attempts/branch.
7. For the weekly digest, with synthetic Ledger/Run_Log rows in a chosen week
   and workflow timezone UTC, execute the weekly workflow manually or on the
   Monday 07:00 UTC schedule. Verify the `Weekly_Report` row window is the
   previous complete ISO week and `reconciliation_status = OK` (or investigate
   `CHECK`). Ensure optional email remains disabled and no message is sent.
8. Record the results, execution IDs, timestamps, errors and screenshots in
   the project evidence. Import is already verified above; do not mark this
   implementation end-to-end/live-execution tested until steps 1–7 pass in a
   configured clean instance.

## Local verification performed

- **Import (2026-12-14, n8n 2.50.11, temporary SQLite data folder):**
  `n8n import:workflow --input=n8n/workflows/request-intake.json` and
  `n8n import:workflow --input=n8n/workflows/weekly-digest.json` each reported
  `Successfully imported 1 workflow.`; `n8n list:workflow` listed
  `Automation Time Ledger - Request Intake` and
  `Automation Time Ledger - Weekly Digest`. Both files are imported with
  `active: false`. This verifies import compatibility only, not live execution.
- `node --test zapier/tests/*.test.mjs` executes the extracted Code node
  JavaScript from both workflows in Node with mocked n8n inputs and validates
  validation, duplicates, prompt construction, valid/review/invalid output,
  injection, thresholds, error policy, weekly window and weekly reconciliation.
- `python3 -m pytest tests/test_workflows.py -q` performs offline static checks
  on JSON structure, node fields, connections, secret/URL/email hygiene,
  required tabs and mappings, retry settings, disabled notification and
  contract constants.
- **Isolated n8n runtime with mocked external I/O (2026-12-14):**
  `python3 scripts/qualify_n8n_runtime.py` passed 10 intake scenarios (valid,
  duplicate, invalid input, prompt injection, low confidence, missing info,
  critical urgency, invalid JSON, invalid enum, HTTP 500/error) plus the weekly
  digest (34/34 checks). The real Code/IF/HTTP Request nodes ran in n8n 2.50.11;
  Google Sheets and LLM endpoints were local mocks. HTTP 500 produced 3 real
  mock attempts and the error branch recorded `retry_count=2`. Evidence:
  `docs/evidence/n8n-runtime-qualification-2026-12-14.json`.

The import and mocked-IO runtime tests do **not** replace a live Google
Sheets/LLM execution test. Live external I/O remains `BLOCKED`/`NOT TESTED`.

## Known limitations and operational notes

- **Idempotency is check-then-write.** The workflow reads Ledger, checks
  `request_id`, and appends later. Google Sheets is not transactional, so two
  concurrent executions for the same `request_id` can both observe "not found"
  and both append a Ledger row. Sequential execution writes at most one Ledger
  row per `request_id`; production use requires a unique constraint or
  transactional database (or a locking/upsert mechanism keyed on `request_id`).
- **Bounded retries are coarse and undercount successful retries.** HTTP
  Request `maxTries: 3` means three total attempts (two retries) with
  `waitBetweenTries: 1000`. The node retries all failed requests rather than
  classifying transient versus permanent errors. Individual retry attempts are
  not emitted as separate `Run_Log` `retry` events, and a run that succeeds
  after an internal retry still records `retry_count: 0`; only the exhausted
  error branch records `retry_count: 2`. Invalid LLM JSON/schema is not retried.
  The workflow does not automatically write a `FAILED` Ledger row; exhausted
  LLM errors are surfaced as `NEEDS_REVIEW` plus an `llm_error` event, and
  other platform failures remain visible in n8n Executions. `FAILED` remains
  valid in the schema/metrics for failures recorded by other paths. Exact
  retry/failure accounting in production requires additional execution-level
  instrumentation.
- **Runtime is partial.** The timer starts inside the Validate Code node and
  stops in the parse/error Code node before the Ledger append. It excludes
  trigger polling/wait time and the Google Sheets write, and includes the
  pre-write duplicate lookup and LLM call (and retry waits). It is a machine
  runtime metric separate from human minutes saved.
- **Single-row assumption.** The workflow graph is designed for one Intake row
  per trigger execution; several nodes reference the first validated item.
  If bulk rows are added between trigger polls, extend the graph with a
  batching/loop node before relying on it. Submit synthetic test rows one at a
  time.
- **Whole-tab reads.** Duplicate lookup reads the full `Ledger` tab and weekly
  digest reads full `Ledger` and `Run_Log` tabs. This is simple for synthetic
  volumes but does not paginate; large sheets need filtered ranges or a
  database.
- **No Intake write-back.** `processing_status` is not updated in the Intake
  tab by these workflows. Outcomes are in Ledger and Run_Log.
- **Notifications are off.** No external email is sent by default. Enabling
  the optional node requires explicit configuration and credentials.
- **Not live-external-I/O-tested.** Import and isolated mocked-IO runtime
  execution succeeded in n8n 2.50.11 (see above), including real retry/error
  branch behaviour, but no Google Sheets credentials, approved LLM endpoint or
  notification account were bound. Run the synthetic test procedure in a
  configured test instance and record results before claiming live end-to-end
  operation.
