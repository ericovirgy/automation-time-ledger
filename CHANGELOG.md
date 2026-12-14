# Changelog

## Unreleased — live qualification & release hardening (2026-12-14)

- Corrected public state documentation: repository is published at https://github.com/ericovirgy/automation-time-ledger (`main` commit `d0c928d`, CI run 49277648818 green); removed stale commit/publication-pending text.
- Replaced absolute "prompt-injection-resistant" wording with bounded LLM processing plus heuristic prompt-injection detection and human-review controls; explicitly documented that the heuristic is not a sandbox or guarantee.
- Added `docs/live-qualification.md` with component statuses (VERIFIED / PARTIAL / BLOCKED / NOT TESTED / NOT MEASURED), commands, results, evidence links and exact manual UI/OAuth steps.
- Added `scripts/qualify_n8n_runtime.py` and evidence: isolated n8n 2.50.11 runtime execution of production-derived workflows with external I/O mocked (`MOCKED_EXTERNAL_IO`); 10 intake scenarios + weekly digest passed (execution IDs 1-11 in temporary SQLite); import/round-trip export verified; HTTP 500 exercised 3 attempts and `retry_count=2`; no live Google Sheets/LLM calls.
- Added `scripts/qualify_llm_mock.py` and evidence: real localhost HTTP mock OpenAI-compatible server exercised the adapter/pipeline (`VERIFIED_MOCKED_ONLY`, 53/53 checks); Ollama 0.40.21 model names discovered read-only, no model loaded/called (`BLOCKED`/`NOT TESTED` live inference due shared-GPU safety and unavailable remote tunnel).
- Added `scripts/qualify_workbook.py` and evidence: 21/21 static/reconciliation checks against independent Python metrics; formula recalculation explicitly `NOT TESTED` because no calculation engine is installed in this environment; 21.00-minute demo figure always labelled synthetic/not measured.
- Hardened Zapier `BUILD-GUIDE.md` and `EVIDENCE-CHECKLIST.md` with exact state, Paths/Filters rules, field mappings, acceptance phases and manual prerequisites; live Zapier remains `BLOCKED`/`NOT TESTED`; 49 local Node tests pass.
- Kept limitations explicit: Google Sheets live blocked (OAuth/test spreadsheet unavailable), workbook recalculation not tested, live Zapier blocked, Semgrep unavailable, non-transactional Sheets idempotency, partial retry accounting and synthetic-only savings figures.

## 0.2.0 — functional MVP (2026-12-14)

- Implemented the typed Python package `automation_time_ledger`: strict incoming validation, LLM proposal parsing, deterministic rules/team mapping/review gate, prompt-injection review heuristic, duplicate handling, savings math, UTC ISO-week metrics, reporting and CLI.
- Added JSON Schemas for incoming requests, LLM proposals and processed records; migrated synthetic fixtures to the mission contract (`received_at`, `source`, new category/team/review enums).
- Added synthetic demo ledger and generated `examples/demo-weekly-report.md` / `.json`, explicitly labelled **SYNTHETIC DEMO DATA — NOT MEASURED**.
- Rebuilt `templates/automation-time-ledger-template.xlsx` with `Intake`, `Ledger`, `Run_Log`, `Baselines`, `Weekly_Report`, `Dashboard`, `Methodology` and `Data_Dictionary`, validations, formulas and runtime-only measured dashboard metrics.
- Added sanitised n8n workflow exports `request-intake.json` and `weekly-digest.json`; verified import in n8n 2.50.11 on 2026-12-14 (live execution still NOT TESTED).
- Added equivalent Zapier Code by Zapier snippets, synthetic payloads, 49 local Node tests and a detailed build guide; no live Zapier account test or published Zap.
- Added public documentation: README, architecture, measurement methodology, security/privacy, requirements, playbook, data dictionary, troubleshooting, n8n guide, platform comparison and SECURITY.md.
- Added CI workflow with Python tests, Ruff, mypy, workbook/workflow checks, Node tests and gitleaks; local secret scans clean.
- Added static repository hygiene tests, project continuity notes and decisions.

### Known restrictions

- n8n import is verified; live Google Sheets/LLM execution is NOT TESTED.
- Zapier implementation is PARTIAL; no account access, no active Zap, task/latency/setup measurements NOT MEASURED.
- Workbook formula recalculation in Excel/Google Sheets is external; formulas are checked statically for syntax/references/function compatibility.
- At the time of 0.2.0 publication credentials were not present in the build environment; public GitHub publication was completed after commit `d0c928d` and is recorded in the Unreleased entry above.

## 0.1.0 — project specification

- Defined the shared operations-request triage scenario.
- Added initial input and processed-output JSON schemas.
- Added a synthetic request dataset and expected classification labels.
- Defined initial human-time measurement methodology and security boundaries.
- Added implementation guides for n8n and Zapier.
- Added a lightweight fixture validator and CI workflow.
- Live workflows and benchmark results were not yet included.
