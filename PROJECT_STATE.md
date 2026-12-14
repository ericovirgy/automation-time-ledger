# Project state

## Objective
- Deliver a tested, documented portfolio MVP that automates operations-request triage in n8n and Zapier (with Google Sheets) and rigorously measures human time saved, with honest separation between verified, mocked, partial, blocked and unmeasured claims.

## Architecture
- Python package `automation_time_ledger` owns strict input validation, LLM proposal parsing, deterministic rules, review gating, duplicate handling, savings and weekly metrics; schemas/examples are packaged as data for installed wheels.
- n8n is the primary implementation (`request-intake.json`, `weekly-digest.json`); Zapier has equivalent Code steps, payloads, local tests and a build guide/checklist.
- `templates/automation-time-ledger-template.xlsx` is the Sheets/Excel ledger interface with Intake, Ledger, Run_Log, Baselines, Weekly_Report, Dashboard, Methodology and Data_Dictionary.
- LLM access is via an explicit OpenAI-compatible adapter or deterministic stubs; no paid provider or credentials included.
- Qualification harnesses: `scripts/qualify_n8n_runtime.py`, `scripts/qualify_llm_mock.py`, `scripts/qualify_workbook.py`; sanitized evidence under `docs/evidence/`.

## Branch and commits
- Published main commit: `d0c928d16f94fefabed4802ac959660ce7aa2f9a` (`ci: skip gitleaks initial-root push edge`), matching `origin/main`.
- Public repository: https://github.com/ericovirgy/automation-time-ledger (public, default branch `main`).
- Remote CI for `d0c928d`: run 49277648818 completed success (`python-and-workbook`, `zapier-node`, `secret-scan`).
- Current work branch: `feat/live-qualification-hardening`, based on `d0c928d`; qualification batch committed locally as `2deaeac` plus this state-doc follow-up; push/PR pending authenticated GitHub access in this shell.

## State
- Python core, schemas, fixtures, workbook builder, docs, CI, n8n workflows and Zapier assets are implemented and previously verified.
- Live qualification hardening completed locally:
  - n8n 2.50.11 isolated temporary runtime harness: production workflows import + round-trip; production-derived copies with external I/O mocked (`MOCKED_EXTERNAL_IO`) passed 10 intake scenarios + weekly digest (execution IDs 1-11 in temporary SQLite; HTTP 500 caused 3 real attempts and `retry_count=2`).
  - LLM adapter qualified against localhost mock OpenAI-compatible server: `VERIFIED_MOCKED_ONLY` (53/53 checks). Ollama 0.40.21 lists 4 models; no model loaded/called (`BLOCKED`/`NOT TESTED` live inference due shared-iGPU safety and unavailable remote tunnel).
  - Workbook static qualification: 21/21 checks; `FORMULA RECALCULATION: NOT TESTED` (no calculation engine installed).
  - Zapier guide and evidence checklist hardened; local Node tests remain 49 passed. Live Zapier `BLOCKED`/`NOT TESTED` (no authorised account).
  - Docs corrected: no "prompt-injection-resistant" absolute wording; GitHub publication state updated; synthetic 21.00 minutes consistently labelled `SYNTHETIC DEMO DATA — NOT MEASURED`.

## Tests and evidence
- `.venv/bin/python -m pytest -q` -> 270 passed.
- `.venv/bin/ruff check .` -> All checks passed.
- `.venv/bin/mypy automation_time_ledger` -> Success: no issues in 12 source files.
- `node --test zapier/tests/*.test.mjs` -> 49 passed.
- `python3 scripts/qualify_n8n_runtime.py` -> PASS (10 intake + weekly_digest), evidence `docs/evidence/n8n-runtime-qualification-2026-12-14.json`.
- `.venv/bin/python scripts/qualify_llm_mock.py` -> VERIFIED_MOCKED_ONLY (53/53), evidence `docs/evidence/llm-qualification-2026-12-14.json`.
- `.venv/bin/python scripts/qualify_workbook.py` -> VERIFIED_STATIC_RECALCULATION_NOT_TESTED (21/21), evidence `docs/evidence/workbook-qualification-2026-12-14.json`.
- `gitleaks detect --source . --no-git --redact` -> no leaks found; published-history scan clean at `d0c928d`; final qualification commit scanned by CI secret-scan after push.
- `python scripts/validate_examples.py`, `generate_demo_report.py`, `build_workbook.py` -> expected outputs; workflow/schema JSON parse and schema checks passed; CI YAML validated locally.
- Remote CI on the qualification branch commit is pending push (this shell has no GitHub auth).

## Limitations and risks
- Live Google Sheets `BLOCKED — OAuth/test spreadsheet unavailable`; no Google resources touched.
- Live LLM inference `BLOCKED`/`NOT TESTED`; local Ollama models not loaded due GPU-reset risk and unavailable remote tunnel.
- Live Zapier `BLOCKED`/`NOT TESTED`; no account, no active Zaps, no task/latency/setup measurements.
- Workbook formula recalculation `NOT TESTED` (no engine installed).
- Real time-savings `NOT MEASURED`; 21.00 min demo and 28 min harness fixture are synthetic/mocked, not benchmarks.
- Semgrep and `~/agent-stack/scripts/semgrep-gate.sh` unavailable; gitleaks/hygiene/review used instead.
- n8n idempotency remains check-then-write (non-transactional under concurrency); internal successful retries are not counted in `retry_count`.
- This shell lacks GitHub authentication; pushing the qualification branch/PR requires user-authenticated Git/GitHub CLI.

## Next action
- Run final full verification, commit the qualification batch on `feat/live-qualification-hardening`, then push/PR with authenticated GitHub access; afterwards execute the manual Google Sheets/OAuth, live LLM, workbook recalculation, Zapier account and stopwatch trials listed in `docs/live-qualification.md`.
