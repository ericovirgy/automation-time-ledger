# Changelog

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
- GitHub publication requires authenticated credentials not present in the build environment.

## 0.1.0 — project specification

- Defined the shared operations-request triage scenario.
- Added initial input and processed-output JSON schemas.
- Added a synthetic request dataset and expected classification labels.
- Defined initial human-time measurement methodology and security boundaries.
- Added implementation guides for n8n and Zapier.
- Added a lightweight fixture validator and CI workflow.
- Live workflows and benchmark results were not yet included.
