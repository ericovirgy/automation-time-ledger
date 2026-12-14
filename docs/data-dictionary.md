# Data dictionary

## Incoming request

| Field | Type | Required | Rules |
|---|---|---|---|
| `request_id` | string | yes | 1–100 chars, pattern `^[A-Za-z0-9][A-Za-z0-9._:-]{0,99}$`; idempotency key |
| `received_at` | string | yes | ISO 8601 with timezone; normalised to UTC `...Z` |
| `source` | string | yes | `form`, `email` or `manual_test` |
| `subject` | string | yes | 1–300 characters, non-whitespace |
| `message` | string | yes | 1–5000 characters, non-whitespace; untrusted data |
| `baseline_manual_minutes` | number or null | no | 0–240; timed manual baseline; blank/null if not measured |

Extra fields are rejected by the raw JSON/Python contract. Zapier's Code wrapper maps only its six declared input keys, so unrelated `inputData` keys are ignored by design there. Timestamps require `T`/`t` and uppercase `Z` or numeric offset; Python preserves fractional precision up to microseconds, while JS Date normalization is millisecond precision. NUL/C0 control characters other than newline, carriage return and tab are rejected; NaN/Infinity and booleans used as numbers are rejected.

## LLM proposal

Strict JSON object; no extra keys, no markdown fences or surrounding text.

| Field | Type | Required | Allowed values |
|---|---|---|---|
| `category` | string | yes | `access_request`, `software_request`, `incident_report`, `information_request`, `other` |
| `urgency` | string | yes | `low`, `normal`, `high`, `critical` |
| `summary` | string | yes | 1–500 characters |
| `suggested_team` | string | yes | `identity_and_access`, `it_service_desk`, `incident_response`, `customer_support`, `operations`, `manual_assignment` |
| `missing_fields` | array of unique strings | yes | `account_identifier`, `application_or_software`, `device_or_environment`, `affected_service`, `incident_time`, `request_details`, `contact_method` |
| `confidence` | number | yes | 0–1; LLM-reported indicator, not a calibrated probability |

The LLM `suggested_team` is validated but is not authoritative. Final routing is deterministic.

## Processed record / Ledger

| Field | Type | Required | Notes |
|---|---|---|---|
| `request_id` | string | yes | Stable idempotency key |
| `processed_at_utc` | string | yes | ISO 8601 with timezone (UTC `Z`) |
| `status` | string | yes | `SUCCESS`, `NEEDS_REVIEW`, `FAILED`, `RETRYING` |
| `category` | string or null | yes | Closed category enum; null if LLM output invalid |
| `urgency` | string or null | yes | Closed urgency enum; null if LLM output invalid |
| `summary` | string or null | yes | 1–500 chars; null if LLM output invalid |
| `suggested_team` | string | yes | Deterministic team; `manual_assignment` whenever review is required |
| `missing_fields` | array of unique strings | yes | Union of deterministic heuristic findings and validated LLM proposals |
| `confidence` | number or null | yes | 0–1; null if LLM output invalid |
| `needs_human_review` | boolean | yes | True when any review reason exists |
| `review_reasons` | array of unique strings | yes | `invalid_llm_output`, `llm_error`, `low_confidence`, `missing_information`, `prompt_injection_suspected`, `critical_urgency`, `ambiguous_category` |
| `prompt_injection_suspected` | boolean | no | Heuristic review signal from subject/message |
| `baseline_manual_minutes` | number or null | yes | 0–240; null if not measured |
| `human_touch_minutes` | number or null | yes | 0–1440; null initially; `0` only when verified |
| `automation_runtime_seconds` | number or null | yes | >= 0; reported separately from human labour |
| `human_minutes_saved` | number or null | computed | `baseline - touch`; blank/null unless both present; may be negative |
| `retry_count` | integer | yes | >= 0 |
| `workflow_run_id` | string or null | no | Safe execution reference |
| `error_code` | string or null | no | Safe code such as `llm_json_invalid`, `llm_schema_invalid`, `llm_client_error` |
| `data_origin` | string | yes | `runtime` or `synthetic_demo` |

Workbook Ledger additionally carries `platform`, `human_minutes_saved` and free-text `notes` that must not contain request bodies or personal data. The template pre-fills the `human_minutes_saved` formula in existing synthetic demo rows; appended runtime rows leave it blank because Google Sheets append cannot safely inherit a row-relative formula. Dashboard and Weekly_Report compute human savings from the raw baseline and human touch columns, so metrics remain correct; copy the formula down if you want the per-row Ledger convenience column populated.

## Deterministic rules

| Condition | Result |
|---|---|
| `confidence < 0.70` (configurable) | `low_confidence` |
| `missing_fields` non-empty | `missing_information` |
| `urgency == critical` | `critical_urgency` |
| `category == other` | `ambiguous_category` |
| Prompt-injection heuristic matches subject/message | `prompt_injection_suspected` |
| LLM JSON/schema invalid or client error | `invalid_llm_output` and/or `llm_error`; classification fields `null` |
| Any review reason | `needs_human_review = true`, `status = NEEDS_REVIEW`, team `manual_assignment` |

Category-to-team mapping when no review reason exists: `access_request` → `identity_and_access`; `software_request` → `it_service_desk`; `incident_report` → `incident_response`; `information_request` → `customer_support`; `other` → `operations`.

Missing-field heuristics (case-insensitive regex on subject and message):

| Category | Required tokens |
|---|---|
| `access_request` | `account_identifier`: account, username, user name, login, email, user id; `application_or_software`: portal, app, application, system, website, vpn, tool, software, password |
| `software_request` | `application_or_software`: app, application, software, tool, install, licence/license, program; `device_or_environment`: laptop, desktop, windows, macos, mac, linux, ios, android, device, browser, computer |
| `incident_report` | `affected_service`: website, site, page, portal, service, system, app, application, email, network, server; `incident_time`: today, yesterday, since, morning, afternoon, evening, last week, this week, now, HH:MM |
| `information_request`, `other` | `request_details`: invoice, document, copy, status, policy, deadline, requirement(s), response time, how, what, when, where, which, who, help, contact, update, detail(s), information |

## Run_Log

| Field | Description |
|---|---|
| `event_id` | Unique event identifier |
| `occurred_at_utc` | ISO 8601 UTC timestamp |
| `request_id` | Request identifier when available |
| `platform` | `n8n`, `zapier` or `demo_stub` |
| `event_type` | `duplicate`, `validation_error`, `llm_error`, `retry`, `failure`, `other` |
| `detail` | Short safe diagnostic code; no raw request text or personal data |
| `data_origin` | `runtime` or `synthetic_demo`; runtime weekly reports only count matching-origin events |

## Baselines

`baseline_id`, `category`, `task_description`, `trial_date_utc`, `observer_id`, `manual_minutes`, `evidence_reference`, `notes`, `data_origin`. Only stopwatch-timed manual trials count as baselines. No baseline values are prefilled in the workbook.

## Weekly_Report

| Field | Description |
|---|---|
| `week_start_utc`, `week_end_utc` | ISO week window, Monday 00:00 UTC inclusive to next Monday 00:00 UTC exclusive |
| `generated_at_utc` | Report generation timestamp |
| `platform`, `data_origin` | Source platform and data classification; only matching-origin Ledger rows and Run_Log events are included |
| `total_requests` | Ledger rows in window + duplicate events in `Run_Log` window |
| `processed_requests` | Ledger rows with status `SUCCESS`, `NEEDS_REVIEW` or `FAILED` |
| `pending_requests` | Ledger rows with status `RETRYING` or `PROCESSING` |
| `successful_requests` | Ledger rows with status `SUCCESS` |
| `success_rate` | `successful_requests / processed_requests`; blank when denominator is zero |
| `human_review_requests` | Ledger rows with `needs_human_review = true` |
| `duplicate_requests` | Matching-origin `Run_Log` events with `event_type = duplicate` in window |
| `failed_requests` | Ledger rows with status `FAILED` |
| `retry_count` | Sum of Ledger `retry_count` in window |
| `automation_runtime_seconds_total` | Sum of non-null machine runtime in window; separate from human savings |
| `baseline_total_minutes`, `human_touch_total_minutes` | Sums over eligible records only |
| `human_minutes_saved` | Baseline total minus touch total over eligible records; may be negative |
| `eligible_records` | Ledger window rows with both baseline and touch numeric |
| `excluded_records` | Ledger window rows missing baseline and/or touch |
| `reconciliation_status` | `OK` when internal count identities hold over validated rows, otherwise `CHECK`; an arithmetic consistency guard, not an independent audit |
| `notes` | Safe operational notes, including synthetic-data warnings |

## Data origin and ethics labels

- `runtime`: produced by an actual local or platform run. Only these rows feed measured Dashboard metrics, runtime weekly reports and published claims.
- `synthetic_demo`: synthetic fixture/illustrative row, excluded from measured Dashboard metrics, runtime weekly reports and clearly marked in synthetic reports.
- Weekly aggregation throws/rejects malformed timestamps, missing/empty/invalid `data_origin`, unknown statuses and out-of-range timing values on non-blank rows instead of silently dropping them; blank spreadsheet rows and header rows are ignored. Every non-blank Ledger/Run_Log row must declare `data_origin`.
