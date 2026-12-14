# Project state

## Objective
- Deliver a tested, documented portfolio MVP that automates operations-request triage in n8n and Zapier (with Google Sheets) and rigorously measures human time saved.

## Architecture
- Python package `automation_time_ledger` owns strict input validation, LLM proposal parsing, deterministic rules, review gating, duplicate handling, savings and weekly metrics; schemas/examples are also packaged as data for installed wheels.
- n8n is the primary implementation (`request-intake.json`, `weekly-digest.json`); Zapier has equivalent Code steps, payloads, local tests and a build guide.
- `templates/automation-time-ledger-template.xlsx` is the Sheets/Excel ledger interface with Intake, Ledger, Run_Log, Baselines, Weekly_Report, Dashboard, Methodology and Data_Dictionary.
- LLM access is via an explicit OpenAI-compatible adapter or deterministic stubs; no paid provider or credentials included.

## Branch and commit
- Branch: `feat/automation-time-ledger-mvp`
- Base commit: `7986f42 chore: import automation-time-ledger starter`
- Changes staged/uncommitted; both independent review rounds completed; commit pending.

## State
- Python core, schemas, fixtures, workbook builder, docs, CI, n8n workflows and Zapier assets are implemented.
- Two independent review rounds completed; all high/medium findings addressed, including data_origin isolation/strict validation (missing/empty/invalid origin raises), processed_at_utc alignment, strict timing/status validation, packaging, Zapier formula sanitization, n8n error-branch wiring, JS prompt-injection parity and JS year 0001–0099 handling.
- n8n 2.50.11 import VERIFIED locally on 2026-12-14 (both workflows imported, round-trip exported, active=false); live Google Sheets/LLM execution NOT TESTED.
- Zapier remains PARTIAL: 49 local Node tests pass; no Zapier account, no active Zap, no task/latency/setup measurements.
- Workbook rebuilt and tested statically; Excel/Google Sheets recalculation is external.

## Tests
- `.venv/bin/python -m pytest -q` -> 270 passed.
- `.venv/bin/ruff check .` -> All checks passed.
- `.venv/bin/mypy automation_time_ledger` -> Success (pending final rerun after latest edits).
- `node --test zapier/tests/*.test.mjs` -> 49 passed.
- Non-editable wheel install in temporary venv -> `validate-examples` and `generate-demo-report` worked from outside repository.
- `gitleaks detect --source . --no-git --redact` -> no leaks found (rerun pending after latest edits).
- n8n import/export commands -> both workflows imported/exported successfully, active=false.

## Limitations and risks
- n8n live execution (credentials, HTTP LLM, Google Sheets) not run; internal retries that succeed are not counted in retry_count.
- No authenticated GitHub CLI, token, SSH key or git credential helper observed; publication may be blocked.
- Zapier account unavailable; plan-dependent features unverified.
- Semgrep and `~/agent-stack/scripts/semgrep-gate.sh` missing; security gate unavailable (gitleaks and hygiene checks used).
- Workbook formula recalculation not tested in Excel/Google Sheets; runtime-appended Ledger rows leave human_minutes_saved blank by design.
- CI workflow validated as YAML locally; remote GitHub Actions run requires publication/auth.

## Next action
- Commit verified work, check GitHub auth and publish if an authenticated mechanism exists; otherwise report exact blocker and remaining commands.
