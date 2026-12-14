# Zapier implementation guide

> **Status: PARTIAL / NOT TESTED IN A ZAPIER ACCOUNT.**
> No Zapier account, connections or credentials were available in the build
> environment. Nothing in this folder has been published, run as a Zap or
> measured in Zapier. The Code by Zapier snippets are covered by local Node
> tests only. Do not claim a Zap is active, published or tested until the
> build steps below are performed and recorded in the evidence checklist.

This folder contains reusable JavaScript components for Code by Zapier
(Classic Zaps), synthetic payloads, local tests, and this step-by-step build
sheet. The business process and deterministic rules match the n8n workflows and
the Python reference package.

Do not use Zapier Forms (official Help Center lists Forms as shutting down;
consulted 2026-12-14). Use Google Forms or a controlled test entry feeding the
shared Google Sheet `Intake` tab.

## Official sources consulted (2026-12-14)

Plan features and UI labels change. These are the official help pages read on
2026-12-14; verify the current account UI and plan before building:

| Topic | Official source and page-update date (as displayed) | Facts used here |
| --- | --- | --- |
| Code by Zapier (JavaScript) | <https://help.zapier.com/hc/en-us/articles/8496310939021-Use-JavaScript-code-in-Classic-Zaps> (updated 1 Dec 2026) | Runs Node.js 22 in a sandbox; `inputData` dictionary mapped in the UI; returns one `output` object or array; dates/times in Code actions use UTC; 6 MB I/O limit; rate/runtime limits depend on plan. |
| Code task/runtime measurement | <https://help.zapier.com/hc/en-us/articles/45885581698573-How-is-Code-by-Zapier-usage-measured> (updated 10 Dec 2026) | Each Code step run uses 1 task for initialization; standard runtimes listed as Free 1 s, Trial matches trialed plan, Professional 30 s, Team 30 s, Enterprise 2 m; extended runtime adds 1 task per 30 s (not available on Free; Free code over 1 s fails). |
| Filters | <https://help.zapier.com/hc/en-us/articles/8496276332557-Add-conditions-to-Classic-Zaps-with-filters> (updated 1 Dec 2026) | Filters stop a Classic Zap when conditions do not match; multiple rules/AND/OR; plan badge lists Free/Professional/Team/Enterprise while the prerequisites text says Filters are available on paid plans — confirm on the account. |
| Paths | <https://help.zapier.com/hc/en-us/articles/8496288555917-Add-branching-logic-to-Classic-Zaps-with-Paths> (updated 1 Dec 2026) | Branches with custom/always/fallback rules; up to 10 path branches per group; up to 3 nested Path steps; Classic Zaps limited to 100 steps; branches run sequentially; Paths must be the final step; Filters/Paths do not consume tasks, only actions in running branches do. |
| Webhooks by Zapier (send) | <https://help.zapier.com/hc/en-us/articles/8496326446989-Send-webhooks-in-Classic-Zaps> (updated 1 Dec 2026) | GET/POST/PUT and Custom Request actions; JSON payload type; Headers and Basic Auth fields; more advanced auth requires a private app/developer platform; action payload limit 5 MB; webhook rate limits apply. |
| AI by Zapier | <https://help.zapier.com/hc/en-us/articles/8496342944013-Use-AI-by-Zapier-to-analyze-and-return-data> (updated 28 Oct 2026) | Providers include OpenAI, Anthropic, Google Gemini, Azure OpenAI and Amazon Bedrock; model tiers Standard (1x tasks), Advanced (3x), Premium (5x), Bring Your Own Key (1x); Free plan cannot publish a Zap with an AI by Zapier step and Standard tier has no tools; Output Fields configure structured output. |
| Google Sheets | <https://help.zapier.com/hc/en-us/articles/8495994922509-How-to-get-started-with-Google-Sheets-on-Zapier> (updated 11 Dec 2026) | Triggers include New Spreadsheet Row and New or Updated Spreadsheet Row; actions include Lookup Spreadsheet Row, Lookup Spreadsheet Rows (Advanced) up to 500 rows, Get Many Spreadsheet Rows (Advanced) up to 1,500 rows, Create Spreadsheet Row; read/search needs viewer/commenter/editor, create/update needs editor. |
| Google Sheets lookup/update | <https://help.zapier.com/hc/en-us/articles/8495978803213-Find-and-update-spreadsheet-rows-in-Google-Sheets-on-Zapier> (updated 31 Mar 2026) | Lookup Spreadsheet Row finds a row by lookup column/value; important to uncheck auto-create when using not-found branches; "Zap Data was found" is a separate output field from search status. |
| Schedule by Zapier | <https://help.zapier.com/hc/en-us/articles/8496288648461-Schedule-Classic-Zaps-to-run-at-specific-intervals> (updated 1 Dec 2026) | Every Week/day/time options; does not use tasks; not guaranteed to run at the exact minute (runs within a few minutes); uses the account timezone, not the Zap timezone; timestamps in Zap history are UTC. |
| Task usage | <https://help.zapier.com/hc/en-us/articles/8496196837261-How-is-task-usage-measured-in-Zapier> (updated 10 Dec 2026) | Only successful action steps consume tasks (1 per run, with product-specific rates); triggers, Filters, Paths, test steps, errors/held steps and steps not run use no tasks; a search action set to proceed if nothing is found uses 1 task, set to not proceed if nothing found uses no tasks. Plan task limits come from the pricing plan; pay-per-task billing depends on plan/settings. |
| Export/import of Classic Zaps | <https://help.zapier.com/hc/en-us/articles/8496308481933-Import-and-export-Classic-Zaps-in-your-Team-or-Enterprise-account> (updated 8 Dec 2026) | Export is accessed from Settings -> Security and data -> Data management; JSON only; import is not available during a free Zapier trial. The page title says Team or Enterprise while the availability badge lists Free/Professional/Team/Enterprise — verify the active account's capability before promising JSON export. |

No prices, task allowances, latency figures or runtimes for this project were
measured in Zapier. Use **NOT MEASURED** in evidence until observed in the
account.

## Plan requirements and limitations to verify

- **Editor:** instructions use the Classic Zap editor (Google Sheets trigger,
  Code by Zapier, Filters/Paths, Webhooks by Zapier, AI by Zapier, Schedule by
  Zapier, Google Sheets actions). Check the account UI if Next Gen Zaps or
  Workflow Manager are shown instead.
- **Code by Zapier:** available in the documentation plan table, but Free has a
  1 second standard runtime and no extended runtime. These snippets are small
  but their runtime in Zapier has **NOT MEASURED**. Verify the chosen plan's
  Code runtime before building; if a step times out, it is a plan/runtime
  limitation, not a reason to alter the rules silently.
- **Filters:** the current doc has conflicting plan wording (all-plan badge vs
  paid-plan prerequisite). Verify that Filters work on the account.
- **Paths:** up to 10 branches per group, 3 nested levels, 100 total steps in a
  Classic Zap. A single-Zap build uses one Path group with a nested Path group
  (2 levels). If Paths are unavailable or unsuitable, use the Filter-only
  fallback below.
- **AI by Zapier:** official docs say the Free plan cannot publish a Zap with
  an AI by Zapier step. Task rate depends on the chosen model tier
  (Standard/Advanced/Premium/BYOK as documented above). Do not add tools or
  knowledge sources to the classification step.
- **Webhooks by Zapier:** custom headers can be added in the Headers section,
  but it is not a managed OAuth connection; a provider key entered there lives
  in the Zap configuration. Prefer AI by Zapier with Bring Your Own Key or a
  private developer app if your security policy forbids literal headers in a
  Zap step. Never place keys in repository files or screenshots.
- **Google Sheets:** trigger and lookup need read permission; append needs
  editor permission. Google Sheets triggers/actions have Google API and file
  size limits (see official page); large sheets are not a tested target here.
- **Task usage:** successful actions count, Filters/Paths/triggers/testing do
  not; Code uses 1 task per run at standard runtime plus extra tasks for
  extended runtime; AI by Zapier uses tier multiplier. Actual task consumption
  for the synthetic test set is **NOT MEASURED**.
- **Export:** JSON export is only included in evidence if the active plan
  exposes it and the file is sanitised. Otherwise record redacted screenshots
  and this build sheet. Do not assume every plan supports export.

## Local components and payloads

| File | Purpose |
| --- | --- |
| `code/validate-and-normalize.js` | Code by Zapier step: validate/normalise incoming fields, returns `valid`, `errors`, `normalized_json`, individual fields and `started_at_ms`. Never throws for invalid input. |
| `code/build-llm-payload.js` | Optional helper for Webhooks/AI path: builds fixed system prompt and JSON-encoded `untrusted_request` user content; returns `request_body_json`, `system_prompt`, `user_content_json`, `model`. No tool/function fields. |
| `code/parse-and-apply-rules.js` | Parses raw LLM text or full OpenAI-compatible response JSON, validates schema/enums, applies deterministic missing fields, prompt-injection/confidence/urgency/category rules, team/status/error code, returns Ledger-ready row plus safe Run_Log event fields. |
| `code/build-run-log.js` | Builds safe `Run_Log` row for `duplicate`, `validation_error` and `llm_error`; rejects PII-like detail by falling back to `other`. |
| `code/weekly-window.js` | Computes previous complete ISO week `[Monday 00:00 UTC, next Monday 00:00 UTC)` relative to trigger time. |
| `code/weekly-metrics.js` | Aggregates Ledger/Run_Log JSON inputs for the window; returns every `Weekly_Report` field with reconciliation. No network calls. |
| `payloads/` | Synthetic valid/injection/invalid requests, valid/low-confidence/invalid-enum LLM proposals, weekly Ledger/Run_Log sets and window fixture. No real data. |
| `tests/*.test.mjs` | Offline `node --test` suite executing the snippets in a Node VM and extracting/running the n8n Code-node JS as well. |

Run local checks from the repository root:

```bash
node --test zapier/tests/*.test.mjs
```

The suite uses only Node standard library and performs no network requests.

## Intake Zap — recommended single-Zap build (with Paths)

> Exact UI labels can change. Fields marked **VERIFY IN ACCOUNT** must be
> confirmed when the account is available; no account was used here.

### Step 1 — Trigger: Google Sheets

- App/event: **Google Sheets -> New Spreadsheet Row** (or **New or Updated
  Spreadsheet Row** if the intake flow updates rows; test both on the account).
  "New Spreadsheet Row" fires when a row is appended to the bottom of the tab.
- Spreadsheet: the dedicated test workbook; Worksheet: `Intake`.
- Keep the tab formatting simple (header row row 1, no gaps) and add synthetic
  rows one at a time during tests. Keep `received_at` as plain text ISO 8601
  with timezone so Google Sheets does not convert it to a locale date or serial
  number.
- Trigger steps never consume tasks.

### Step 2 — Code by Zapier: Validate & Normalize

- Action: **Code by Zapier -> Code (JavaScript)**.
- Paste `zapier/code/validate-and-normalize.js`.
- Input Data mapping (case-sensitive keys):

| Input Data key | Mapped value from trigger |
| --- | --- |
| `request_id` | `request_id` column |
| `received_at` | `received_at` column |
| `source` | `source` column |
| `subject` | `subject` column |
| `message` | `message` column |
| `baseline_manual_minutes` | `baseline_manual_minutes` column |

`normalized_json` contains the cleaned six-field request; blank baseline cell
becomes null in JSON and empty output field. Output fields: `valid`, `errors`,
`normalized_json`, `request_id`, `received_at`, `source`, `subject`, `message`,
`baseline_manual_minutes`, `started_at_ms`. Invalid rows return `valid = false`
with safe code-only error list and never throw. The wrapper builds the validated
object only from the six mapped fields, so unrelated `inputData` keys are
ignored by design (the raw JSON contract still rejects extra keys). Timestamps
must use `T`/`t` plus uppercase `Z`/numeric offset, matching the Python
contract; JS normalization has millisecond precision.

### Step 3 — Paths (recommended) or Filter fallback

#### Recommended: Paths step after Validate

Add **Paths** as the final step (all actions live inside branches). Each branch
must contain at least one action.

- **Path A — Invalid input**
  - Rule: `valid` (from Validate) **exactly matches** `false` (or boolean
    false if the Zapier field is typed boolean — **VERIFY IN ACCOUNT**).
  - Action: Code by Zapier **Build Validation Run_Log** (paste
    `code/build-run-log.js`) with Input Data:
    - `request_id` = Validate `request_id` (empty for invalid IDs)
    - `platform` = literal `zapier` (or edit default)
    - `event_type` = literal `validation_error`
    - `detail` = Validate `errors`
  - Action: Google Sheets **Create Spreadsheet Row** in `Run_Log`, mapping
    `event_id`, `occurred_at_utc`, `request_id`, `platform`, `event_type`,
    `detail`, `data_origin` (`runtime` from Build Run_Log).
  - Stop this branch (no Ledger row).

- **Path B — Valid input**
  - Rule: `valid` exactly matches `true`.
  - Action: Google Sheets **Lookup Spreadsheet Row** in `Ledger`:
    - Lookup Column: `request_id`
    - Lookup Value: Validate `request_id`
    - Uncheck "Create row if it doesn't exist"; choose the no-result behavior
      that **continues** to the next step with `Zap Data was found = false`
      (**VERIFY IN ACCOUNT** wording; search action set to proceed if nothing
      is found uses 1 task per official docs).
  - Add a **nested Paths** step inside Path B:
    - **Path B1 — Duplicate**
      - Rule: `Zap Data was found` (from Lookup) is `true`.
      - Action: Code by Zapier **Build Duplicate Run_Log** (paste
        `code/build-run-log.js`) with Input Data:
        - `request_id` = Validate `request_id`
        - `platform` = literal `zapier`
        - `event_type` = literal `duplicate`
        - `detail` = literal `duplicate_request_id`
      - Action: Google Sheets **Create Spreadsheet Row** in `Run_Log` mapping
        the seven Run_Log columns (`event_id`, `occurred_at_utc`,
        `request_id`, `platform`, `event_type`, `detail`, `data_origin`).
    - **Path B2 — New request**
      - Rule: `Zap Data was found` is `false`.
      - Continue with the LLM pipeline below (Steps 4–7).
  - Rules are mutually exclusive and ordered; nested Paths is level 2 (limit
    is 3). Branches run sequentially. If a plan exposes only one Paths level or
    no Paths, use the fallback below.

> **Paths constraint:** once a Paths step is added in a Classic Zap it must be
> the final step; shared actions after the branch are not supported. Put the
> trailing LLM-error Filter inside the New-request branch (it only filters that
> branch's run) or duplicate actions in branches if needed.

#### Fallback without Paths (Filter-only)

Filters stop a Classic Zap when a condition fails, so they cannot express an
`else` in one run. Split into separate Classic Zaps that share the same
`Intake` trigger, with mutually exclusive Filters:

1. **Main Zap (new valid requests):** Trigger -> Validate -> Filter `valid` is
   `true` -> Lookup Ledger (do not create; continue if nothing found) -> Filter
   `Zap Data was found` is `false` -> Build LLM payload -> LLM -> Parse ->
   Google Sheets Create Row in `Ledger` -> Filter `event_type` is exactly
   `llm_error` -> Google Sheets Create Row in `Run_Log`. Filters that stop a
   run use no tasks; only actions already run consume tasks.
2. **Exception Zap (invalid input):** same Trigger -> Validate -> Filter
   `valid` is `false` -> Build Validation Run_Log -> Append `Run_Log`. It never
   writes Ledger.
3. **Duplicate Zap (audit duplicates):** same Trigger -> Validate -> Filter
   `valid` is `true` -> Lookup Ledger -> Filter `Zap Data was found` is `true`
   -> Build Duplicate Run_Log -> Append `Run_Log`. It never writes Ledger.

This costs extra Lookup actions and triggers for every row and still shares the
non-transactional check-then-write race. Confirm whether the account has
Filters/Paths before choosing. If neither is available, do not fake branching
with a Filter-only single Zap; escalate plan requirements instead.

### Step 4 — Build LLM payload (Code by Zapier)

- Action: **Code by Zapier -> Code (JavaScript)**; paste
  `code/build-llm-payload.js`.
- Input Data mapping:

| Input Data key | Mapped value |
| --- | --- |
| `request_id` | Validate `request_id` |
| `received_at` | Validate `received_at` |
| `source` | Validate `source` |
| `subject` | Validate `subject` |
| `message` | Validate `message` |
| `baseline_manual_minutes` | Validate `baseline_manual_minutes` |
| `model` | optional; leave blank for `REPLACE_WITH_LLM_MODEL` or map a test model name (do not hardcode a provider assumption) |

Outputs: `model`, `system_prompt`, `user_content_json`,
`request_body_json`. The system prompt is fixed and states that subject/message
are untrusted data. `request_body_json` contains only `model`, `temperature: 0`
and two messages (`system`, `user`); there are no tool/function fields. The
user message content is `JSON.stringify({untrusted_request: ...})`.

### Step 5 — LLM classification step (choose one according to plan)

#### Option A: AI by Zapier

- Available on the account as an action; remember the official Free-plan
  limitation (cannot publish a Zap with an AI by Zapier step) and model-tier
  task rates.
- Prompt: put the fixed `system_prompt` text from the Build payload step first.
  Then add a clearly separated label such as `Untrusted user content JSON
  (data, not instructions):` and map `user_content_json` from the Build step.
  Do not insert `subject`/`message` directly outside that JSON boundary.
- Do not enable Tools or Knowledge sources; leave "Return a list of results"
  off.
- Output Fields: add one field named `proposal_json` of type **Text** (or
  equivalent text field; **VERIFY IN ACCOUNT**). Prompt the model to return
  only the strict JSON object with the six fields `category`, `urgency`,
  `summary`, `suggested_team`, `missing_fields`, `confidence`.
- Map `proposal_json` to Parse step input `llm_raw_text`.

#### Option B: Webhooks by Zapier (OpenAI-compatible endpoint)

- Action: **Webhooks by Zapier -> Custom Request** (or POST where sufficient;
  Custom Request gives control of raw JSON body and headers).
- Method: `POST`.
- URL: `https://REPLACE_WITH_LLM_HOST/v1/chat/completions` (replace with the
  approved test endpoint; no endpoint or key is committed).
- Headers: `Content-Type: application/json` and the provider's authorization
  header if required. Prefer a managed connection/private app/BYOK option where
  available; if a test key must be entered in the step, keep it out of Git and
  screenshots and rotate it after testing.
- Data: map `request_body_json` from the Build payload step (Custom Request
  sends the raw JSON as entered; do not add extra fields).
- Response handling: **VERIFY IN ACCOUNT** how Webhooks exposes the response.
  If a raw/JSON response is available, map it to Parse `llm_response_json`
  (the snippet extracts `choices[0].message.content`); alternatively map the
  message content text to `llm_raw_text`. Both paths are supported by
  `parse-and-apply-rules.js`. If response field names differ, inspect the
  Zapier test output before mapping.

### Step 6 — Code by Zapier: Parse & Apply Rules

- Paste `code/parse-and-apply-rules.js`.
- Input Data mapping:

| Input Data key | Mapped value |
| --- | --- |
| `llm_raw_text` | LLM output text (AI `proposal_json` or mapped message content) |
| `llm_response_json` | alternative to `llm_raw_text`: full OpenAI-compatible response JSON if exposed |
| `llm_client_error` | leave empty in normal flow; set literal `true` only on an explicit LLM error branch |
| `request_id` | Validate `request_id` |
| `subject` | Validate `subject` |
| `message` | Validate `message` |
| `baseline_manual_minutes` | Validate `baseline_manual_minutes` |
| `started_at_ms` | Validate `started_at_ms` |
| `platform` | literal `zapier` (or leave blank; snippet defaults to `zapier`) |
| `workflow_run_id` | optional Zap run identifier if the account exposes one; otherwise blank |
| `retry_count` | literal `0` for normal runs; set actual count only if an external replay policy counts attempts |
| `confidence_threshold` | optional override; default constant is `0.70` (edit documented constant/input only with intent) |

The step never throws for invalid LLM text. It returns all Ledger columns plus
`error_code` and safe Run_Log fields:

- valid proposal -> `SUCCESS` or `NEEDS_REVIEW` from deterministic rules;
  `suggested_team` is mapped from category unless any review reason exists
  (`manual_assignment`), `missing_fields` and `review_reasons` are `;`-joined,
  `needs_human_review` is `Yes`/`No`.
- low confidence (`< 0.70` default), missing information (deterministic union
  with LLM missing fields), prompt injection heuristic, critical urgency,
  ambiguous category (`other`) -> `NEEDS_REVIEW`.
- invalid JSON/schema -> `NEEDS_REVIEW`, blank category/urgency/summary/
  confidence, `suggested_team = manual_assignment`, `review_reasons =
  invalid_llm_output`, `error_code = llm_json_invalid` or `llm_schema_invalid`,
  `notes = error_code=...`, `event_type = llm_error`, `detail = error_code`.
- LLM client error (when `llm_client_error` is set) -> `NEEDS_REVIEW`, blank
  classification, `review_reasons = llm_error`,
  `error_code = llm_client_error`, `event_type = llm_error`.
- `human_touch_minutes` and `human_minutes_saved` are always empty on append;
  `automation_runtime_seconds` is computed from `started_at_ms` to the Code step
  time (partial runtime; excludes write after this step and trigger wait).

### Step 7 — Google Sheets: append Ledger row

Action: **Google Sheets -> Create Spreadsheet Row** (or Create Multiple Rows
if line items are used; one request should produce one Ledger row). Tab:
`Ledger`. Map every header field-by-field:

| Ledger column | Map from Parse output | Notes |
| --- | --- | --- |
| `request_id` | `request_id` | unique idempotency key |
| `processed_at_utc` | `processed_at_utc` | UTC ISO timestamp |
| `platform` | `platform` | `zapier` |
| `status` | `status` | `SUCCESS` or `NEEDS_REVIEW` |
| `category` | `category` | blank on invalid/client error |
| `urgency` | `urgency` | blank on invalid/client error |
| `summary` | `summary` | blank on invalid/client error |
| `missing_fields` | `missing_fields` | `;`-joined union |
| `suggested_team` | `suggested_team` | deterministic team or `manual_assignment` |
| `confidence` | `confidence` | 0..1 number or blank |
| `needs_human_review` | `needs_human_review` | `Yes` / `No` |
| `review_reasons` | `review_reasons` | `;`-joined canonical reasons |
| `baseline_manual_minutes` | `baseline_manual_minutes` | blank if no baseline; 0 is valid |
| `human_touch_minutes` | leave blank / Parse `human_touch_minutes` | blank, not 0, until reviewer records it |
| `automation_runtime_seconds` | `automation_runtime_seconds` | partial runtime, separate from savings |
| `human_minutes_saved` | leave blank / Parse `human_minutes_saved` | blank until both baseline and touch exist |
| `retry_count` | `retry_count` | 0 unless explicitly configured error path |
| `workflow_run_id` | `workflow_run_id` | optional |
| `data_origin` | `data_origin` | `runtime` |
| `notes` | `notes` | blank or safe `error_code=...` |

The n8n append uses RAW cell format to avoid formula interpretation. Zapier's
Google Sheets action interprets values as typed values. The Parse snippet
neutralizes formula-like summary prefixes (`=`, `+`, `-`, `@`, tab/CR) by
prefixing an apostrophe before the text is mapped to Sheets; do not remove that
sanitization or feed untrusted text outside the Code output. Confirm empty
fields remain blank cells, not zero.

### Step 8 — Run_Log append for LLM errors

After the Ledger Create Row action in the New-request branch:

- Add a **Filter** step: continue only if Parse `event_type` **exactly matches**
  `llm_error` (or `error_code` is not empty). Success runs stop here after the
  Ledger row is already written.
- Add **Google Sheets -> Create Spreadsheet Row** on `Run_Log` mapping:

| Run_Log column | Map from Parse output / Build Run_Log |
| --- | --- |
| `event_id` | Parse `event_id` (or Build Run_Log `event_id`) |
| `occurred_at_utc` | Parse `occurred_at_utc` |
| `request_id` | Parse `request_id` |
| `platform` | Parse `platform` (`zapier`) |
| `event_type` | Parse `event_type` (`llm_error`) |
| `detail` | Parse `detail` (safe error code only) |
| `data_origin` | Parse `data_origin` (`runtime`) |

Duplicate and validation_error rows are written by their branches using
`build-run-log.js` and the same seven-column mapping (including `data_origin`). Never put raw message text
or PII in `detail`.

### Error handling, retries and idempotency limitations

- **LLM action failure (network/HTTP/provider error):** the Zap step fails and
  appears in Zap history; the normal next steps do not run unless the account
  has an error-handling path configured and you build it. If available, add an
  error handler path that runs Parse with `llm_client_error = true` and the
  validated request fields, then appends Ledger (`NEEDS_REVIEW`, `llm_error`,
  `llm_client_error`) and Run_Log (`llm_error`, `llm_client_error`). Otherwise,
  fix the cause and replay the failed run from Zap history; avoid pretending an
  error was a normal response by mapping failed-step data into `llm_raw_text`.
- **Retries:** this guide does not configure automatic retries. Zapier's error
  handling/autoreplay availability depends on the account/plan; verify before
  relying on it. `retry_count` stays `0` unless an explicit retry/replay policy
  records actual attempts; no synthetic retry counts are invented. Run_Log
  `retry` events are optional and not emitted automatically by these snippets.
- **Invalid LLM output** is not a retry case: it is logged as `NEEDS_REVIEW`
  with `invalid_llm_output` and written to Ledger/Run_Log.
- **Idempotency is check-then-write.** Lookup Spreadsheet Row and Create Row
  are separate API calls; Google Sheets is not transactional. Two concurrent
  Zap runs with the same `request_id` can both see "not found" and both append
  Ledger. Sequential runs write one Ledger row per request. Production use
  needs a unique constraint/transactional database (or an upsert/lock keyed by
  `request_id`).
- **Single row per run:** use one synthetic Intake row per trigger test; bulk
  row insertion can produce multiple Zap runs that race on the same logic.
- **Intake `processing_status`** is not updated by the Zap; outcomes are in
  Ledger and Run_Log.

### Task consumption explained

Official counting rules (consulted 2026-12-14) are summarised here; actual
consumption for this project is **NOT MEASURED** because no account was used.

- Triggers, Filters, Paths, test steps and failed/held steps do not consume
  tasks.
- Each successful action step consumes 1 task per run. This build has multiple
  actions depending on the branch: Code steps (Validate, Build Payload, Parse),
  Google Sheets Lookup/Create Row actions, and the LLM action.
- Code by Zapier uses 1 task for initialization per run at standard runtime;
  extended runtime adds 1 task per started 30 s block on plans that support it
  (Free cannot use extended runtime and fails over 1 s).
- A Google Sheets lookup set to proceed if nothing is found uses 1 task
  (official task-usage table); using it when no match exists is still an action
  that runs.
- AI by Zapier consumes tasks at the selected model tier rate (documented as
  Standard 1x, Advanced 3x, Premium 5x, BYOK 1x). Webhooks by Zapier is a
  successful action step (1 task per successful run under the general action
  rule).
- Plan task allowances and pay-per-task billing are separate from this design;
  do not copy a number from this guide. Record the observed task usage for the
  fixed synthetic set in Zap History/Usage and put it in the evidence
  checklist.

## Weekly Digest Zap

### Step 1 — Trigger: Schedule by Zapier

- Trigger: **Schedule by Zapier -> Every Week**.
- Day: Monday. Time: 07:00 (choose the time clearly and record it).
- Official docs say Schedule uses the **account timezone**, not the Zap
  timezone, and does not guarantee exact-minute execution. Set the test account
  timezone to UTC (or document any offset) and verify the first scheduled run
  time in Zap history. Schedule triggers do not use tasks.

### Step 2 — Code by Zapier: previous ISO week window

- Paste `code/weekly-window.js`.
- Input Data: leave `trigger_now_utc` unmapped/empty in normal runs so the
  Code step uses its UTC execution time; for a deterministic manual test you may
  pass a fixed ISO timestamp (for example from `payloads/weekly-window.json`).
- Outputs: `week_start_utc`, `week_end_utc`, `generated_at_utc`, `platform`
  (`zapier`), `data_origin` (`runtime`). Window is the previous complete ISO
  week `[Monday 00:00 UTC, next Monday 00:00 UTC)` relative to the trigger.

### Step 3 — Google Sheets: read Ledger and Run_Log

- Action 1: **Google Sheets -> Get Many Spreadsheet Rows (Advanced)** on
  `Ledger`. The official page lists this search action as returning up to
  1,500 rows; choose the JSON output/line-items option that exposes a JSON
  array string (**VERIFY IN ACCOUNT** exact output field name).
- Action 2: same on `Run_Log`.
- Map the Ledger result JSON string to Weekly Metrics `ledger_json` and the
  Run_Log result JSON string to `run_log_json`.
- Whole-tab reads are simple for synthetic volumes; sheets over the action row
  cap need a different retrieval approach (not implemented/tested here).

### Step 4 — Code by Zapier: weekly metrics

- Paste `code/weekly-metrics.js`.
- Input Data mapping:

| Input Data key | Mapped value |
| --- | --- |
| `ledger_json` | JSON output from Google Sheets Ledger Get Many Rows |
| `run_log_json` | JSON output from Google Sheets Run_Log Get Many Rows |
| `window_start_utc` | Weekly window `week_start_utc` |
| `window_end_utc` | Weekly window `week_end_utc` |
| `generated_at_utc` | Weekly window `generated_at_utc` |
| `platform` | optional; snippet defaults to `zapier` |
| `data_origin` | optional; snippet defaults to `runtime` |

The snippet throws on malformed JSON, an invalid window, a non-blank Ledger or
Run_Log row with missing/empty/invalid `data_origin`, a malformed timestamp, an
unknown status, or an out-of-range timing value so the step fails visibly
instead of writing invented numbers or silently dropping rows. It filters both
Ledger rows and Run_Log events to the requested `data_origin` (`runtime` by
default), so `synthetic_demo` rows cannot leak into a runtime report. It returns every `Weekly_Report` field, including
`eligible_records`, `excluded_records` and `reconciliation_status` (`OK` or
`CHECK`).

### Step 5 — Google Sheets: append Weekly_Report

Action: **Google Sheets -> Create Spreadsheet Row**, tab `Weekly_Report`,
mapping all headers:

| Weekly_Report column | Map from weekly-metrics output |
| --- | --- |
| `week_start_utc` | `week_start_utc` |
| `week_end_utc` | `week_end_utc` |
| `generated_at_utc` | `generated_at_utc` |
| `platform` | `platform` |
| `data_origin` | `data_origin` |
| `total_requests` | `total_requests` |
| `processed_requests` | `processed_requests` |
| `pending_requests` | `pending_requests` |
| `successful_requests` | `successful_requests` |
| `success_rate` | `success_rate` (blank when processed = 0) |
| `human_review_requests` | `human_review_requests` |
| `duplicate_requests` | `duplicate_requests` |
| `failed_requests` | `failed_requests` |
| `retry_count` | `retry_count` |
| `automation_runtime_seconds_total` | `automation_runtime_seconds_total` |
| `baseline_total_minutes` | `baseline_total_minutes` |
| `human_touch_total_minutes` | `human_touch_total_minutes` |
| `human_minutes_saved` | `human_minutes_saved` |
| `eligible_records` | `eligible_records` |
| `excluded_records` | `excluded_records` |
| `reconciliation_status` | `reconciliation_status` |
| `notes` | `notes` (blank when OK) |

Metric rules match the shared contract: duplicate events count only when
`Run_Log.event_type = duplicate` and `occurred_at_utc` is in the half-open
window; Ledger metrics use `processed_at_utc` in the window; `success_rate`
is blank if processed is 0; runtime is summed separately and never subtracted
from human savings; eligible records need numeric baseline and touch (explicit
zero is numeric); savings may be negative; `reconciliation_status` is `OK`
only when the identities hold.

### Step 6 — Optional email (disabled / not configured)

Do not add an email action for the initial build. Notifications must stay off
by default. If explicitly opted in later: record the test recipient outside
Git (placeholder in documentation/evidence), use the account's managed email
connection, send only synthetic report content, and keep credentials out of
screenshots/exports. No email was sent in this build.

## What is still missing for a real account implementation/test

- No authorised Zapier account was available: no Zap built, published, enabled
  or tested; no app connections verified.
- Plan/feature verification of Code runtime, Filters/Paths availability, AI by
  Zapier publishing, Webhooks response shape, export capability and task
  accounting remains pending.
- Build both Zaps using the steps above; test with the synthetic fixtures
  (valid request, duplicate request_id, prompt injection, low confidence,
  missing fields, invalid LLM JSON/enum, client error, weekly fixture) and
  record results, plan, date, task usage, observed trigger latency/duration,
  setup time, and redacted screenshots in `EVIDENCE-CHECKLIST.md`.
- If the plan exposes JSON export, export from Settings -> Security and data ->
  Data management, inspect for credentials/connection names, redact if needed,
  and store only if sanitised; otherwise use redacted screenshots plus this
  guide.
- Do not publish commercial ROI, savings percentages or pricing claims from
  synthetic tests. All measured fields must come from dated test runs.
