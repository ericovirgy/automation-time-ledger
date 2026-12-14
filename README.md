# Automation Time Ledger

**Measure the human time saved by practical business-process automation.**

Automation Time Ledger triages recurring operations requests with a bounded LLM step plus deterministic rules, records every outcome in a spreadsheet ledger, and reports the human effort that remains. It implements the same contract in **n8n** (primary), **Zapier**, and a tested **Python** reference core.

> **Synthetic portfolio project.** All requests, demo ledger rows and examples are fictitious. No production savings, ROI or benchmark result is claimed. See [Implementation status](#implementation-status) for exactly what has been verified.

## The business problem

An operations team receives repetitive requests by form, email or manual intake. A person must read each request, pick a category and urgency, identify missing information, choose the team, log the result and report on the work.

Automating the triage is only half the question: did it actually reduce human effort? This project makes the process explicit and measures:

- the stopwatch-timed manual baseline for the same task;
- the human time actually spent reviewing or correcting the automated outcome;
- the automation's machine runtime, kept separate from human labour;
- the human minutes saved, which may be positive, zero or negative.

## Features

- Strict incoming-request validation with closed enums, size limits and timezone-aware timestamps.
- Prompt-injection-resistant LLM boundary: request text is data, no tools or external actions, strict JSON output.
- Deterministic team routing and human-review gates, independent of the LLM suggestion.
- Invalid or failed LLM output becomes `NEEDS_REVIEW` with null classification fields, never an invented category.
- Duplicate `request_id` handling with an explicit `Run_Log` event and documented concurrency limit.
- Rigorous savings formula: `baseline_manual_minutes - human_touch_minutes`; missing timing data is never treated as zero.
- Weekly digest over a UTC ISO week with eligible/excluded counts and count reconciliation.
- Excel/Google Sheets workbook with `Intake`, `Ledger`, `Run_Log`, `Baselines`, `Weekly_Report`, `Dashboard`, `Methodology` and `Data_Dictionary`.
- n8n workflow exports (`request-intake.json`, `weekly-digest.json`) and equivalent Zapier Code steps, payloads, local tests and build guide.
- CI, security notes, secret scanning, synthetic demo report and troubleshooting documentation.

## Architecture

```mermaid
flowchart TD
    A[Synthetic intake row] --> B[Strict validation]
    B -->|invalid| E[Run_Log: validation_error]
    B -->|valid| C{request_id already in Ledger?}
    C -->|yes| D[Run_Log: duplicate; stop]
    C -->|no| F[LLM proposal request\nno tools, untrusted text as JSON data]
    F -->|invalid JSON/schema or error| G[NEEDS_REVIEW\nnull classification, manual_assignment]
    F -->|valid| H[Deterministic rules\nmissing fields, review reasons, team]
    G --> I[Ledger: one row per request_id]
    H --> I
    I --> J[Human reviewer\ntimed human_touch_minutes]
    I --> K[Weekly digest\nprevious ISO week UTC]
    D --> K
    K --> L[Weekly_Report + optional disabled notification]
```

More detail: [docs/architecture.md](docs/architecture.md).

## Technology stack

- **Python 3.11+**: typed package, `jsonschema`, `pytest`, Ruff, mypy; `openpyxl` for workbook tooling.
- **n8n**: self-hostable workflow exports; Google Sheets nodes, Code nodes, HTTP Request for an OpenAI-compatible endpoint, Schedule Trigger.
- **Zapier**: Code by Zapier JavaScript components, Google Sheets, Webhooks/AI step options, build guide and local Node tests.
- **Google Sheets / Excel**: shared workbook template with validations, formulas, dictionary and reporting tabs.
- **LLM**: provider-neutral OpenAI-compatible adapter or deterministic stubs; no paid provider or key is bundled.

## Quick start

Use only synthetic data. Do not connect a real mailbox, production spreadsheet or customer system.

```bash
git clone <repository-url> automation-time-ledger
cd automation-time-ledger

python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"

python scripts/validate_examples.py
python -m pytest -q
ruff check .
mypy automation_time_ledger
```

Workbook tooling is also available separately:

```bash
python -m pip install -e ".[workbook]"
python scripts/build_workbook.py
```

Node is only needed for the Zapier component tests and n8n local tooling:

```bash
node --test zapier/tests/*.test.mjs
```

## How to run

### Python core

```bash
python -m automation_time_ledger validate-examples
python -m automation_time_ledger generate-demo-report
```

The demo command reads `examples/demo_ledger.jsonl`, writes `examples/demo-weekly-report.md` and `.json`, and labels the output **SYNTHETIC DEMO DATA — NOT MEASURED**. Use the package directly for real local runs:

- `automation_time_ledger.validation.validate_incoming_request`
- `automation_time_ledger.llm.parse_llm_proposal` / `StubLLMClient` / `OpenAICompatibleLLMClient`
- `automation_time_ledger.pipeline.process_request`
- `automation_time_ledger.metrics.compute_savings` / `aggregate_weekly`

The OpenAI-compatible client uses only the standard library, takes an explicit `base_url` and `model`, sends no tools/functions, and only adds an `Authorization` header when an API key is supplied.

### Synthetic examples

- `examples/requests.jsonl`: eight fictitious requests using the incoming contract.
- `examples/expected-classifications.json`: evaluation labels, never sent to the LLM during blind evaluation.
- `examples/demo_ledger.jsonl`: eight synthetic processed records demonstrating positive, zero and negative savings plus excluded records (`data_origin = synthetic_demo`).
- `examples/demo-weekly-report.md` / `.json`: generated synthetic weekly report.

## How to test

```bash
python -m pytest -q
ruff check .
mypy automation_time_ledger
node --test zapier/tests/*.test.mjs
gitleaks detect --source . --no-git --redact
```

Unit tests are offline: LLM clients are stubbed and no external API is called. The Python suite covers valid/invalid input, missing fields, every category and rule, malformed/enum-invalid/low-confidence LLM output, prompt injection, duplicate IDs, positive/zero/negative savings, unmeasured human time, empty periods, timezone boundaries, reconciliation, failures/retries and workbook structure/formula compatibility.

## How to configure Google Sheets

1. Create a dedicated test spreadsheet and import `templates/automation-time-ledger-template.xlsx` (File → Import → Upload). The workbook also opens in Excel.
2. Keep the sheet names and header order used in the template: `Intake`, `Ledger`, `Run_Log`, `Baselines`, `Weekly_Report`, optional `Dashboard`, `Methodology`, `Data_Dictionary`.
3. Add synthetic rows to `Intake`. `received_at` must be ISO 8601 with timezone; `source` is `form`, `email` or `manual_test`.
4. Do not prefill `Baselines` with estimates: record only stopwatch-timed manual trials in `Baselines` with `data_origin = runtime`.
5. `Ledger` has one row per `request_id`. Leave `human_touch_minutes` blank until a reviewer measures it; `0` is valid only when verified that no human touch was needed.
6. Use `Weekly_Report` for the UTC ISO week report and `Run_Log` for duplicate/validation/error/retry events. `Dashboard` measured metrics use only `data_origin = runtime` rows; synthetic demo rows are excluded.
7. The template includes data validations, conditional formatting and formulas using Excel/Google Sheets-compatible functions (`IF`, `OR`, `AND`, `IFERROR`, `COUNTIF`, `COUNTIFS`, `SUMIFS`). Formula recalculations are verified statically; open the workbook in Excel or Google Sheets to evaluate them. Ledger `human_minutes_saved` formulas are prefilled in existing demo rows; runtime appends leave that convenience column blank because Google Sheets append does not reliably inherit row formulas, while Dashboard/Weekly_Report compute savings from raw baseline/touch columns.
8. Runtime weekly reports filter Ledger rows and `Run_Log` events to `data_origin = runtime`; `synthetic_demo` rows never contribute to measured totals. Malformed timestamps, unknown statuses or out-of-range timing values on matching-origin rows fail explicitly rather than being silently dropped.

Field definitions and enums: [docs/data-dictionary.md](docs/data-dictionary.md).

## How to configure n8n

The importable exports are `n8n/workflows/request-intake.json` and `n8n/workflows/weekly-digest.json`. Full instructions, verified node/version notes and limitations are in [n8n/workflows/README.md](n8n/workflows/README.md) and [docs/n8n-build-guide.md](docs/n8n-build-guide.md).

At a high level:

1. Import each JSON into a compatible clean n8n instance.
2. Bind managed Google Sheets credentials to the Sheets nodes; do not paste credentials into JSON.
3. Set the test spreadsheet placeholder and sheet tabs (`Intake`, `Ledger`, `Run_Log`, `Weekly_Report`).
4. Replace `https://REPLACE_WITH_LLM_HOST/v1/chat/completions` and the model placeholder in the imported workflow (or expose `LLM_MODEL` to Code nodes), and bind a managed Header Auth credential if the endpoint requires a key. No key or real endpoint is in the export.
5. Keep notification nodes disabled unless you explicitly configure a test recipient.
6. Run the synthetic request set, verify one ledger row per `request_id`, inspect review/error paths and reconcile the weekly digest.

The intake workflow performs validation, duplicate lookup, LLM call, strict JSON/rules processing, ledger append and explicit error/review branches. The weekly workflow runs on a Monday schedule, computes the previous UTC ISO week, reads `Ledger` and `Run_Log`, reconciles counts and appends `Weekly_Report`.

**Idempotency and concurrency limitation:** duplicate detection is check-then-write against Google Sheets. Two concurrent runs for the same new `request_id` can race; production use requires a unique constraint in a transactional store or an external lock. Retries are bounded to transient calls only.

## How to configure Zapier

Zapier is implemented as reusable Code by Zapier JavaScript snippets, synthetic test payloads, local Node tests and a step-by-step build guide in [zapier/BUILD-GUIDE.md](zapier/BUILD-GUIDE.md). No Zapier account is connected, no Zap is claimed to be published or active, and plan-specific capabilities (Paths, Webhooks, AI steps, task accounting, JSON export) are documented as account-dependent rather than assumed.

The build guide covers the Intake Zap (Google Sheets trigger → validate Code → duplicate lookup/filter → LLM step → parse/rules Code → ledger append / duplicate Run_Log → error paths) and the Weekly Digest Zap (schedule → window Code → sheet reads → aggregation Code → `Weekly_Report` append → optional disabled notification).

## How to configure the LLM

- `.env.example` is a reference configuration only; this repository does not auto-load `.env` files. Python callers pass parameters explicitly, and imported n8n/Zapier steps use the platform credential store plus edited workflow placeholders. Never commit real `.env` values.
- For local reference, set `LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY` only if your endpoint requires one. The n8n Code node can read `LLM_REVIEW_CONFIDENCE_THRESHOLD` (default `0.70`); the Python API uses `ReviewPolicy(confidence_threshold=0.70)`.
- No paid provider is selected by default. Any tested OpenAI-compatible `/chat/completions` endpoint can be used, including a local endpoint on your own machine.
- Do not run local model tests if your environment has GPU/shared-resource constraints; the project's unit tests do not call any model.
- The model proposes only strict JSON: `category`, `urgency`, `summary`, `suggested_team`, `missing_fields`, `confidence`. Confidence is an uncalibrated model indicator, not a probability.
- If the endpoint fails or returns invalid JSON/schema/enums, the pipeline records `NEEDS_REVIEW` with null classification fields and a safe error code. It never guesses.

## Measurement methodology

```text
human_minutes_saved = baseline_manual_minutes - human_touch_minutes
```

- `baseline_manual_minutes`: stopwatch-timed manual processing of the same task.
- `human_touch_minutes`: measured review/correction time; blank when not measured, `0` only when verified.
- `automation_runtime_seconds`: machine runtime, reported separately and never subtracted from human savings.
- Savings may be negative; values are never clamped with `max(0, ...)`.
- Eligible records require both baseline and human touch; records missing either are excluded from confirmed totals. Reports state eligible and excluded counts.
- Weekly windows are UTC ISO weeks: Monday 00:00:00Z inclusive to next Monday 00:00:00Z exclusive.
- Count reconciliation: `total_requests = processed_requests + pending_requests + duplicate_requests` and `eligible_records + excluded_records = processed_requests + pending_requests`.
- Reports filter Ledger rows and Run_Log events to the report `data_origin` (`runtime` by default); `synthetic_demo` rows never mix into runtime totals. Malformed matching-origin timestamps/statuses/timing values fail explicitly instead of being silently dropped.
- Synthetic demo data is labelled `synthetic_demo`; measured claims require dated trials and `runtime` rows.

Full protocol: [docs/measurement-methodology.md](docs/measurement-methodology.md). Operating checklist: [docs/playbook.md](docs/playbook.md).

## Security and privacy

- Synthetic data only in the public repository, fixtures, workbook and reports.
- Untrusted request text is encoded as JSON data; no tools, code execution, browsing or external actions are exposed to the LLM.
- Deterministic rules decide routing and review; prompt-injection detection is a review heuristic, documented as defence in depth rather than a sandbox.
- Workflow exports contain no credentials, tokens, private URLs or real spreadsheet IDs; bind credentials after import.
- Secrets stay in `.env` or managed platform credential stores; `.gitignore` excludes `.env*`, tokens, keys and caches; gitleaks and repository hygiene tests run locally/CI.
- No automatic customer replies, account changes, financial/legal decisions or real notifications are performed.

See [SECURITY.md](SECURITY.md) and [docs/security-and-privacy.md](docs/security-and-privacy.md).

## Platform comparison: n8n vs Zapier

| Dimension | n8n (primary) | Zapier (equivalent components) |
|---|---|---|
| Configuration model | Self-hostable visual workflows with Code/HTTP/Sheets nodes; exports are JSON files in this repo. | Managed SaaS builder; Code by Zapier snippets, filters/paths, Webhooks or AI steps depending on plan. |
| Flexibility and maintenance | Full control of code, data mapping and retries; upgrades and hosting are your responsibility. | Less infrastructure to maintain; behaviour and features depend on Zapier plan and product changes. |
| Hosting | Self-hosted or managed depending on deployment; no service is started by this repo. | Vendor-hosted. |
| AI integration | Generic HTTP Request to an OpenAI-compatible endpoint; no provider lock-in. | Available AI step or Webhooks by Zapier to an OpenAI-compatible endpoint, subject to plan. |
| Error handling | Explicit error outputs, bounded retries (`maxTries: 3`), review/run-log branches; `FAILED` supported in schema/metrics. Successful internal retries are not counted in `retry_count`; live error paths not exercised. | Error handling via Zapier paths/filters and Code steps; plan-dependent; no automatic retries configured. |
| Task/execution consumption | Self-hosted executions not charged per Zapier task; infrastructure cost depends on hosting. | Task accounting depends on plan and step count; exact test consumption is `NOT MEASURED`. |
| Setup time | `NOT MEASURED` (no timed setup trial). | `NOT MEASURED` (no authorised live account test). |
| Observed latency | `NOT MEASURED` (no live platform run). | `NOT MEASURED` (no authorised live account test). |
| Reproducibility | Workflow JSON + Python/Node tests; import verification depends on compatible n8n runtime. | JS snippets and payload tests are reproducible locally; full Zap export depends on plan and is not claimed. |
| Cost | No per-task fee for self-hosted n8n; hosting cost not measured. | Plan and pricing vary; exact cost not measured. |

No setup times, benchmarks, prices or latency figures are invented. See [docs/platform-comparison.md](docs/platform-comparison.md), [n8n/workflows/README.md](n8n/workflows/README.md) and [zapier/BUILD-GUIDE.md](zapier/BUILD-GUIDE.md) for sources and limitations.

## Implementation status

| Area | Status | Evidence / limitation |
|---|---|---|
| Python core (`automation_time_ledger`) | `VERIFIED` | 270 offline pytest tests passing in project `.venv`; Ruff and mypy clean; non-editable wheel install/CLI checked. |
| Workbook template | `VERIFIED` (static/formula checks) | Built by `scripts/build_workbook.py`; validations, mappings and formula compatibility tested. Recalculation in Excel/Google Sheets not run in this headless environment. |
| n8n workflows | `PARTIAL` | Sanitised JSON files, static checks and **import + round-trip export verified in n8n 2.50.11** on 2026-12-14. Live Google Sheets/LLM execution not run. |
| Zapier implementation | `PARTIAL` | Reusable JS components + 49 local Node tests + build guide; no authorised account, no published Zap, no task/latency measurements. |
| Live LLM endpoint | `NOT TESTED` | Adapter request/response handling tested with mocks/stubs; no model or paid provider called. |
| GitHub publication | See final delivery report | Local commits created; remote creation requires authenticated GitHub access. |

## Repository map

```text
.
├── automation_time_ledger/   # Typed Python core: validation, LLM, rules, pipeline, metrics, reporting
├── docs/                     # Requirements, architecture, measurement, security, playbook, dictionaries, guides
├── examples/                 # Synthetic requests, expected labels, demo ledger and demo weekly report
├── n8n/workflows/            # Sanitised request-intake.json and weekly-digest.json exports + setup guide
├── schemas/                  # Incoming request, LLM proposal and processed-record JSON Schemas
├── scripts/                  # Example validation, demo report and workbook builder
├── templates/                # Excel/Google Sheets workbook template
├── tests/                    # Offline Python tests (core, workbook, workflows, hygiene)
├── zapier/                   # Code by Zapier snippets, payloads, local Node tests and build guide
└── .github/workflows/        # CI (Python + Node + gitleaks)
```

## Limitations

- No live n8n Google Sheets/LLM execution or Zapier account test is included in the public environment; those integrations are `PARTIAL`/`NOT TESTED` until run in a configured test account.
- Google Sheets idempotency is check-then-write; concurrent duplicate prevention is not transactional.
- Workbook formulas are verified statically for syntax/references; Excel/Google Sheets recalculation is external. Appended runtime Ledger rows leave `human_minutes_saved` blank by design; Dashboard/Weekly_Report calculate savings from raw baseline/touch.
- Retry accounting is partial: n8n bounds HTTP retries (`maxTries: 3`) but a run that succeeds after an internal retry still records `retry_count = 0`; only the exhausted branch records `retry_count = 2`. Exhausted LLM client errors are recorded as `NEEDS_REVIEW` + `llm_error` Run_Log event, not `FAILED`. Zapier automatic retries/autoreplay are plan-dependent and not configured.
- Prompt-injection detection is a heuristic review trigger, not a guarantee; human review remains mandatory for review/error/high-impact cases.
- Synthetic demo numbers demonstrate calculations only and must not be used as ROI or production savings evidence.
- Baseline values must come from stopwatch-timed manual trials; none are prefilled.

## Licence

MIT. See [LICENSE](LICENSE).
