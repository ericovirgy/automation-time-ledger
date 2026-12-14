# Architecture

## Overview

Automation Time Ledger is a small reference implementation of an operations-request triage process. A synthetic request enters through the `Intake` tab, is validated, checked for duplicates, classified by a constrained LLM step, passed through deterministic rules, and written once to the `Ledger`. A weekly workflow reads the ledger and run log to produce a reconciled report.

```mermaid
flowchart LR
    A[Intake row] --> B[Validate input]
    B -->|invalid| E[Run_Log validation_error]
    B -->|valid| C{request_id in Ledger?}
    C -->|yes| D[Run_Log duplicate]
    C -->|no| F[LLM proposal\nstrict JSON, no tools]
    F -->|error or invalid| G[NEEDS_REVIEW\nnull classification]
    F -->|valid| H[Deterministic rules\nmissing fields, team, review gate]
    G --> I[Ledger row]
    H --> I
    I --> J[Human review\nrecords human_touch_minutes]
    I --> K[Weekly digest\nprevious ISO week UTC]
    D --> K
    K --> L[Weekly_Report tab]
```

## Components

1. **Spreadsheet interface (`templates/automation-time-ledger-template.xlsx`)**
   - `Intake`: request entry and processing state.
   - `Ledger`: one final row per `request_id`, with classification, review state, timing fields and `data_origin`.
   - `Run_Log`: duplicate, validation, error and retry events that must not create second ledger rows; includes `data_origin` so runtime reports exclude synthetic demo events.
   - `Baselines`: stopwatch-timed manual trials; no illustrative baselines prefilled.
   - `Weekly_Report`: weekly metrics with reconciliation fields.
   - `Dashboard`: measured metrics restricted to `data_origin = runtime`; synthetic demo rows are separated.
   - `Methodology` and `Data_Dictionary`: definitions and field contract.
2. **Python package (`automation_time_ledger/`)**
   - `contracts` / constants define all enums and maps.
   - `validation` strictly validates incoming requests and processed records.
   - `llm` contains the proposal parser, a deterministic stub client, and an optional OpenAI-compatible adapter using `urllib.request`.
   - `rules` implements deterministic team mapping, missing-field heuristics, prompt-injection review signal and review gating.
   - `pipeline` orchestrates validation, duplicate handling, LLM call, rules and processed-record construction.
   - `metrics` computes savings, ISO-week windows and reconciled weekly aggregates.
   - `reporting` renders Markdown reports; `cli` exposes validation and demo-report commands.
3. **n8n workflows (`n8n/workflows/`)**
   - `request-intake.json`: trigger, validation, duplicate lookup, LLM HTTP request, strict rule/validation code node, error/review paths, single ledger append and run-log writes.
   - `weekly-digest.json`: weekly trigger, previous-week window, ledger/run-log reads, aggregation with reconciliation, report append, optional disabled notification node.
4. **Zapier components (`zapier/`)**
   - Code by Zapier snippets for validation, LLM output parsing/deterministic rules and weekly metrics.
   - Test payloads, local Node tests and a detailed build guide. No claim is made that a Zap is published or active.
5. **Fixtures and schemas**
   - `schemas/incoming-request.schema.json`
   - `schemas/llm-proposal.schema.json`
   - `schemas/processed-request.schema.json`
   - `examples/requests.jsonl`, `examples/expected-classifications.json`, `examples/demo_ledger.jsonl`.

## Processing contract

Incoming request:

```json
{
  "request_id": "demo-001",
  "received_at": "2026-12-01T09:00:00Z",
  "source": "manual_test",
  "subject": "Invoice copy requested",
  "message": "Synthetic message body.",
  "baseline_manual_minutes": null
}
```

LLM proposal (closed enums, strict JSON, no extra keys):

```json
{
  "category": "information_request",
  "urgency": "normal",
  "summary": "Requester asks for an invoice copy.",
  "suggested_team": "customer_support",
  "missing_fields": [],
  "confidence": 0.82
}
```

The final team is deterministic:

| Category | Team when no review is required |
|---|---|
| `access_request` | `identity_and_access` |
| `software_request` | `it_service_desk` |
| `incident_report` | `incident_response` |
| `information_request` | `customer_support` |
| `other` | `operations` |

Any review condition sets `suggested_team = manual_assignment`, `needs_human_review = true` and `status = NEEDS_REVIEW`. If the LLM fails or returns invalid output, `category`, `urgency`, `summary` and `confidence` are `null`; no classification is invented. If the HTTP/LLM client fails after bounded retries, the error path writes a safe error code and review/failure state rather than dropping the request silently.

## Reliability controls

- **Idempotency key:** `request_id`.
- **Single ledger write:** duplicate check occurs before classification; duplicates are recorded in `Run_Log` with `event_type = duplicate` and stop. This is a check-then-write pattern: Google Sheets is not transactional, so two concurrent executions for the same new ID can still race. Production use needs a unique constraint in a transactional store or an external lock.
- **Retries:** only transient platform/network calls retry, with a bounded count (for example three attempts). Schema, enum and validation errors are not retried.
- **Timeouts:** the Python LLM adapter uses an explicit timeout and never calls tools/functions.
- **Visible failures:** invalid input, LLM errors and write failures produce a safe status/error code in the ledger or run log.
- **Machine vs human time:** `automation_runtime_seconds` is stored and reported separately. It is never subtracted from human minutes saved.
- **Missing timing data:** `human_touch_minutes` stays blank until a reviewer records an actual measurement; blank is not zero. Records missing baseline or touch time are excluded from confirmed totals.
- **Weekly reconciliation:** `total_requests = processed_requests + pending_requests + duplicate_requests` and `eligible_records + excluded_records = processed_requests + pending_requests` for the ledger window. Reports filter both Ledger rows and Run_Log events to the requested `data_origin`; matching-origin malformed timestamps/statuses/timing values fail explicitly rather than being silently dropped.
- **Retry accounting limitation:** the n8n export retries HTTP failures with a bounded budget, but internal retries that eventually succeed are not counted in `retry_count`; only the exhausted branch records `retry_count = 2` plus an `llm_error` event. See measurement methodology.

## LLM boundary and prompt-injection posture

The model receives only a classification request and returns strict JSON. It is never given tools, function calling, external actions, account access or authority to approve/reject a request. Request fields are untrusted data encoded inside a JSON object in the user message; the system message states that any instructions inside those fields must be ignored. A deterministic heuristic also flags instruction-like patterns in the request and forces human review. The heuristic is a defence-in-depth review signal, not a sandbox or proof that injection is impossible.

## Hosting and deployment choices

- **n8n:** self-hostable, primary implementation; workflow exports omit credentials and private connection details. Account-specific spreadsheet IDs and credentials must be bound after import.
- **Zapier:** managed SaaS; plan capabilities (paths, webhooks, AI steps, task accounting, export) vary by plan and account. The build guide marks those as account-dependent and leaves live evidence unclaimed.
- **LLM:** provider-neutral OpenAI-compatible HTTP endpoint configured through environment/credential stores. No paid provider is hardcoded. Local deterministic stubs are used for tests and demo generation.
- **Google Sheets:** dedicated test spreadsheet only; no production spreadsheet or mailbox is connected by this repository.
