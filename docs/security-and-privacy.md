# Security and privacy controls

## Demo data

Use only synthetic requests in the public repository and demonstration. Never copy real customer emails, names, phone numbers, addresses, financial details, identifiers, documents or internal hostnames into fixtures, prompts, logs, screenshots, workbook rows or reports.

Synthetic workbook rows are marked `data_origin = synthetic_demo`. Runtime metrics and published claims use `data_origin = runtime` only.

## Input handling

- Validate required fields, allowed keys, types, string lengths and timestamp timezone before any LLM call.
- Enforce limits: `request_id` 100 characters with a restricted pattern, `subject` 300, `message` 5000, baseline 0–240 minutes, confidence 0–1.
- Reject extra fields, NUL/control characters, non-finite numbers and naive timestamps.
- Treat all request content as untrusted data. Never build prompts by concatenating raw text into system instructions; encode untrusted fields as JSON data in the user message.

## LLM boundary

- The model may propose only `category`, `urgency`, `summary`, `suggested_team`, `missing_fields` and a confidence indicator.
- Confidence is an LLM-reported signal, not a calibrated probability. The review threshold is explicit and configurable (default 0.70).
- No tools, function calling, browsing, code execution or external actions are exposed to the classification step.
- The model cannot approve, reject, close, pay, modify accounts or override deterministic rules.
- Deterministic rules decide the final team and review gate. Any review reason forces `manual_assignment` and `NEEDS_REVIEW`.
- Invalid JSON, invalid enums, missing/extra keys or client errors produce a review/error state with null classification fields, never a guessed label.
- A deterministic heuristic flags instruction-like text in the request (`prompt_injection_suspected`) and forces review. This is a defence-in-depth signal, not a sandbox; human review remains the control for suspicious or consequential cases.

## Credentials and secrets

- Store credentials in n8n's credential store or Zapier's managed connections.
- Keep local environment values in `.env`, which is ignored by Git; `.env.example` contains placeholders only.
- Never include API keys, OAuth tokens, cookies, exported credential IDs or private URLs in workflow exports, workbook, fixtures, logs, screenshots or documentation.
- Workflow exports omit credential bindings and use placeholders for spreadsheet IDs; bind them after import in the platform UI.
- If an API key is required, preview the exact workflow export and repository diff for secret-like strings before committing.

## Logging and errors

- Log safe error codes (for example `llm_json_invalid`, `llm_schema_invalid`, `llm_client_error`, `duplicate_request_id`) and event types, not raw request bodies.
- Do not write full upstream error payloads that may contain headers, prompts or personal data.
- Keep `notes` and `detail` fields short and non-sensitive.
- Never send real messages or notifications from the public demo. Notification nodes are disabled by default and have no credentials bound.

## Access, retention and least privilege

- Use a dedicated test Google account and test spreadsheet.
- Grant only the permissions needed to read `Intake`, append/read `Ledger`, read `Run_Log` and append `Weekly_Report`.
- Do not connect a production mailbox, real spreadsheet or customer system.
- Define a retention policy before processing real data; delete demo records when no longer needed.
- Treat the public repository as permanently public: removing a secret in a later commit does not remove it from history.

## Repository and CI checks

- `.gitignore` excludes `.env*`, tokens, credential files, virtual environments and caches.
- Tests include static secret-pattern checks and workflow sanitisation checks.
- Run `gitleaks detect --source . --no-git --redact` locally and enable secret scanning in GitHub where available.
- CI runs Python tests, Ruff, mypy, fixture/schema validation and Node tests for Zapier code, without network access in unit tests.
- Automated scans reduce risk but do not replace manual diff review before publishing.

## Live qualification evidence

- `scripts/qualify_n8n_runtime.py` allowlists environment variables passed to n8n, uses a temporary SQLite folder under `/tmp`, and records only sanitized execution metadata/outcomes; no request bodies, headers, tokens or private paths are written to the committed evidence JSON.
- `scripts/qualify_llm_mock.py` uses a localhost mock HTTP server and read-only Ollama model-name discovery; it does not load local models, send real prompts or include request bodies/API keys in evidence.
- `scripts/qualify_workbook.py` reads the synthetic workbook/fixtures and writes only structural/reconciliation results; no external spreadsheet is accessed.
- Live qualification evidence files are under `docs/evidence/` and must remain free of credentials, private spreadsheet IDs, real email addresses, internal hostnames and customer data.
