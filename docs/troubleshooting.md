# Troubleshooting

## Local setup

### `python -m pytest` cannot import `automation_time_ledger`

Install the project in an editable virtual environment from the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
```

Do not install project packages globally. If `openpyxl` is missing when running `scripts/build_workbook.py` or workbook tests, install the workbook extra in the same virtual environment:

```bash
python -m pip install -e ".[workbook]"
```

### Ruff or mypy fails

Run both from the repository root after installing the dev extra:

```bash
ruff check .
mypy automation_time_ledger
```

Keep annotations on public functions and avoid catching broad exceptions without recording a safe error code.

## Input and LLM failures

### A request is marked `NEEDS_REVIEW` with null category/urgency/summary

This is expected when the LLM returns malformed JSON, invalid enums, missing/extra fields, invalid confidence or a client error. The system does not guess a classification. Inspect the safe `error_code` and `review_reasons`; review the request manually and correct the prompt/model configuration if needed.

### A request is flagged `prompt_injection_suspected`

Request text contained instruction-like phrases (for example "ignore previous instructions" or "system prompt"). The request is data, never an instruction; the flag forces human review. Confirm the model did not alter routing and handle the request manually. This heuristic can produce false positives; it is a review signal, not a sandbox.

### Confidence is high but the request still needs review

Review reasons are independent: `critical_urgency`, `ambiguous_category` (`other`), `missing_information`, prompt-injection suspicion or invalid output override confidence. The threshold is configurable, default `0.70`.

### LLM endpoint fails

- Python callers pass `base_url`, `model` and optional `api_key` explicitly to `OpenAICompatibleLLMClient` (the repository does not auto-load `.env`). In n8n, replace the endpoint/model placeholders and bind a managed Header Auth credential; in Zapier, configure the approved endpoint/key outside Git. References in `.env.example` are configuration hints, not auto-loaded secrets.
- Confirm the endpoint implements an OpenAI-compatible `/chat/completions` response.
- Check that the model is actually available locally or remotely; unit tests use stubs and never call the network.
- Bounded retries apply to transient failures. Persistent failures become a visible review/failure state, not silent drops.

## Google Sheets and workbook

### Google Sheets append writes a row without a `human_minutes_saved` formula

The template places the Ledger formula only in existing synthetic demo rows so Google Sheets append does not skip prefilled formula rows (and runtime workflow appends leave `human_minutes_saved` blank). Dashboard and Weekly_Report calculations use the raw baseline and touch columns, so metrics remain correct. Copy the Ledger formula down if you want the per-row convenience value after reviewing; do not assume an appended blank touch means zero. The n8n/Zapier weekly digest computes `human_minutes_saved` itself from eligible rows and writes it to `Weekly_Report`.

### A record is excluded from weekly totals

Both `baseline_manual_minutes` and `human_touch_minutes` must be numeric for a record to be eligible. A blank touch value means "not measured", not zero. Record `0` only when a reviewer verified that no human touch was needed. The weekly report lists eligible and excluded counts separately.

### Weekly totals show `CHECK` or the digest fails with an invalid-row error

`reconciliation_status = CHECK` means at least one count identity failed: `total_requests = processed + pending + duplicates`, or `eligible + excluded = processed + pending`. Check for ledger rows outside the UTC week window, duplicate events outside the same window, or manual edits that broke formulas. The Python/JS aggregators fail explicitly (instead of silently dropping rows) when a matching-origin non-blank row has a malformed `processed_at_utc`, unknown status, or out-of-range timing value. Blank spreadsheet rows and header rows are ignored. Runtime reports exclude `synthetic_demo` rows/events by design; if totals look empty, check `data_origin`.

### Timezone confusion at week boundaries

Windows are ISO calendar weeks in UTC: Monday `00:00:00Z` inclusive to next Monday `00:00:00Z` exclusive. Convert local test times to UTC before comparing. Naive timestamps are rejected by the Python metrics code.

### `formulas` do not recalculate in a headless check

Excel/Google Sheets formulas are verified statically for syntax, sheet/column references and function compatibility (`IF`, `OR`, `AND`, `IFERROR`, `COUNTIF`, `COUNTIFS`, `SUMIFS`). Recalculation requires opening the workbook in Excel or Google Sheets; LibreOffice is not assumed in this environment.

## n8n

### Import fails or credentials are missing

Exports intentionally omit credentials and private spreadsheet IDs. Import into a clean compatible n8n instance, then bind the Google Sheets credential, set `GOOGLE_SHEET_ID`/spreadsheet placeholders and configure the HTTP header credential for the LLM endpoint. Check the n8n version and node type versions documented in `n8n/workflows/README.md`. If import cannot be exercised locally, the status remains `PARTIAL`/`NOT TESTED`; never claim a workflow works just because a JSON file exists.

### Duplicate rows under concurrent execution

The idempotency check is check-then-write. Google Sheets is not transactional, so two simultaneous executions for the same new `request_id` can both pass the lookup. Use a unique constraint in a transactional database, a queue/lock or single-concurrency execution for production.

## Zapier

### Features missing on the current plan

Paths, Webhooks by Zapier, AI steps, multi-step Zaps, task allowances and Zap export availability vary by plan and account. The build guide documents fallbacks and marks unavailable capabilities as account-dependent. Do not upgrade or consume paid credits for the public demo; record actual plan evidence in `zapier/EVIDENCE-CHECKLIST.md`.

### Re-running a test consumes tasks

Zapier task accounting is plan-dependent and has not been measured for this repo. Record observed task usage from the account after an authorised test; do not publish invented task counts or latency.

## Secrets and hygiene

### Gitleaks reports a finding

Inspect the exact path and line. Do not suppress real findings. For synthetic placeholders, ensure the value is obviously non-functional and not copied from a real environment. Rotate any real secret that was ever committed, then remove it from history before publishing.

### GitHub authentication or pushing a qualification branch

The repository is already public at <https://github.com/ericovirgy/automation-time-ledger> with default branch `main`. If a shell reports that it is not logged in when pushing a new branch/PR, authenticate interactively in the user's own terminal with `gh auth login` or configure an approved credential helper. Never paste tokens into files, workflow exports, evidence or chat. Local commits remain ready for normal push once authenticated.

### n8n qualification harness cannot find the binary

`scripts/qualify_n8n_runtime.py` requires `N8N_BIN=/path/to/n8n` or an `n8n` executable on `PATH`. It creates a fresh temporary SQLite folder under the system temp directory and never touches an existing n8n instance; if n8n is not installed it exits with a clear error and the runtime qualification remains `NOT TESTED`.
