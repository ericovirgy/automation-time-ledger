# Live qualification status

**Qualification date:** 2026-12-14 (UTC)
**Repository:** <https://github.com/ericovirgy/automation-time-ledger>
**Baseline commit before this qualification batch:** `d0c928d16f94fefabed4802ac959660ce7aa2f9a`
**Environment:** Python 3.14.10 in project `.venv`, Node 26.14.0, n8n 2.50.11 in a temporary isolated directory outside the repository, Ollama 0.40.21 service detected. Docker and LibreOffice/Gnumeric/other spreadsheet calculation engines were not installed.

This page separates what was actually executed from what remains blocked or untested. Evidence JSON files contain only synthetic IDs, execution metadata and sanitized outcomes, never request bodies, headers, credentials or private paths.

## Component status

| Component | Status | Evidence and restriction |
|---|---|---|
| Python core | `VERIFIED` | `pytest` 270 passed; Ruff and mypy clean; non-editable wheel/CLI check passed. |
| n8n import | `VERIFIED` | Both production JSON files imported into n8n 2.50.11, stayed `active=false`, and round-trip export preserved nodes/connections. |
| n8n runtime | `VERIFIED` (`MOCKED_EXTERNAL_IO`) | Production-derived copies executed in a temporary isolated n8n instance: 10 intake scenarios plus weekly digest passed all assertions. Google Sheets and LLM endpoints were local mocks; not live external I/O. |
| Google Sheets live | `BLOCKED` | No authorised OAuth/service account or uniquely identified dedicated test spreadsheet was available. No Google resource was created, read or modified. |
| LLM adapter | `VERIFIED` (`MOCKED_ONLY`) | 53/53 checks passed against a real localhost HTTP mock OpenAI-compatible server. |
| LLM live inference | `BLOCKED` / `NOT TESTED` | Ollama lists four installed models, but no model was loaded or called: local inference risks the shared iGPU and the remote fallback tunnel was unavailable. No paid endpoint configured. |
| Workbook | `PARTIAL` | 21/21 static/reconciliation checks passed against independent Python metrics. Formula recalculation: `NOT TESTED` because no calculation engine is installed in this environment. |
| Zapier | `BLOCKED` / `NOT TESTED` | 49 local Node tests pass and the guide/checklist were hardened. No authorised Zapier account, connection or test spreadsheet was available; no Zap was built, published or activated. |
| Time savings measurement | `NOT MEASURED` | No stopwatch manual baseline or human touch trial was run. The 21.00 minutes in the demo report is `SYNTHETIC DEMO DATA — NOT MEASURED`; it is not ROI or a benchmark. |
| Security | `VERIFIED` with limitations | Gitleaks clean on working tree and previously published history; repository hygiene tests pass; Semgrep gate unavailable in this environment; CI secret-scan runs on push. |
| GitHub | `VERIFIED` | Public repository, branch `main`, commit `d0c928d`, CI run 49277648818 with all three jobs successful. |

## n8n runtime qualification (`MOCKED_EXTERNAL_IO`)

Command (requires an installed n8n binary; pass `N8N_BIN` or have `n8n` on `PATH`):

```bash
N8N_BIN=/path/to/n8n python3 scripts/qualify_n8n_runtime.py
```

The harness imports the real production workflows into a fresh temporary SQLite n8n user folder, verifies inactive import and export round-trip, then executes derived copies with only external I/O replaced:

- Google Sheets trigger/read/append nodes -> local Code nodes with synthetic data and passthrough capture;
- LLM endpoint -> localhost mock OpenAI-compatible HTTP server;
- an extra `Harness Manual Trigger` node in the test copy only (n8n CLI requires a start node);
- HTTP Request node logic, `retryOnFail`, `maxTries=3`, `onError`, and body expression preserved; `waitBetweenTries` reduced to 50 ms only in the test copy;
- optional email node remained disabled, had no credentials, and was not invoked.

### Intake scenarios

Execution IDs below are local temporary SQLite IDs from the isolated n8n instance, not production execution IDs.

| Scenario | Exec ID | Result | Key assertions |
|---|---:|---|---|
| `valid_ok` | 1 | PASS 21/21 | `SUCCESS`, team `identity_and_access`, 1 Ledger append, 0 Run_Log events, 1 mock LLM request, 0 retries. |
| `duplicate` | 2 | PASS 17/17 | No Ledger append, Run_Log `duplicate/duplicate_request_id`, 0 LLM requests. |
| `invalid_input` | 3 | PASS 17/17 | No Ledger append, Run_Log `validation_error/invalid_source`, 0 LLM requests. |
| `prompt_injection` | 4 | PASS 23/23 | `NEEDS_REVIEW`, `prompt_injection_suspected`, `manual_assignment`; injection text remained inside untrusted user JSON, not system message. |
| `low_confidence` | 5 | PASS 20/20 | `NEEDS_REVIEW`, `low_confidence`, `manual_assignment`. |
| `missing_info` | 6 | PASS 21/21 | `NEEDS_REVIEW`, `missing_information`, `manual_assignment`. |
| `critical` | 7 | PASS 20/20 | `NEEDS_REVIEW`, `critical_urgency`, `manual_assignment`. |
| `invalid_json` | 8 | PASS 22/22 | `NEEDS_REVIEW`, blank classification, `invalid_llm_output`, Run_Log `llm_error/llm_json_invalid`, Ledger append 1. |
| `invalid_enum` | 9 | PASS 22/22 | `NEEDS_REVIEW`, blank classification, `invalid_llm_output`, Run_Log `llm_error/llm_schema_invalid`, Ledger append 1. |
| `http_error` | 10 | PASS 22/22 | HTTP 500 produced 3 real mock attempts, `NEEDS_REVIEW`, `llm_error`, `llm_client_error` in notes, `retry_count=2`, Ledger append 1, Run_Log `llm_error/llm_client_error`. |

All intake scenarios also asserted: `human_touch_minutes` and `human_minutes_saved` blank, `data_origin=runtime`, no `tools`/`functions` in LLM payloads, untrusted request wrapped as JSON, and no request body/subject/message in Run_Log details or notes.

### Weekly digest scenario

Execution ID 11: PASS 34/34. Workflow window was `2026-12-07T00:00:00Z` to `2026-12-14T00:00:00Z` (half-open) using a synthetic fixture, not measured production data. Observed metrics: total 5, processed 4, successful 2, human review 2, duplicates 1, failed 1, retries 2, machine runtime 10.7 s (kept separate), baseline 55 min, human touch 27 min, saved 28 min (mocked qualification fixture, **not a real measurement**), eligible 3, excluded 1, reconciliation `OK`; `synthetic_demo` rows/events were excluded; disabled email node was not invoked.

Evidence: [`docs/evidence/n8n-runtime-qualification-2026-12-14.json`](evidence/n8n-runtime-qualification-2026-12-14.json).

## LLM qualification

### Mocked adapter qualification

Command:

```bash
.venv/bin/python scripts/qualify_llm_mock.py
```

The script starts a localhost mock OpenAI-compatible server and exercises the real `OpenAICompatibleLLMClient` and pipeline for: valid proposal, prompt injection, low confidence, missing information, critical urgency, invalid JSON, invalid enum and HTTP 500. All 53 checks passed. It verifies no `tools`/`functions`, `temperature=0`, JSON `untrusted_request` wrapping, injection kept in user data, and no Authorization header without a key.

### Live LLM discovery

- Read-only discovery via `http://127.0.0.1:11434/api/tags` and `http://127.0.0.1:11434/v1/models` returned the same four installed model names (`bge-m3:latest`, `qwen4:35b-a3b`, `ornith-1.5:9b`, `hf.co/ornith-ai/Ornith-1.5-35B-A3B-GGUF:Q4_K_M`).
- No model was loaded or called. The local Ollama service shares the workstation iGPU; project safety rules forbid loading local models without explicit user approval because of GPU-reset risk. The remote fallback tunnel was unavailable due an SSH configuration permission error. No paid endpoint is configured.
- **Live LLM inference: `BLOCKED` / `NOT TESTED`.** Mock results must not be described as a live model evaluation.

Evidence: [`docs/evidence/llm-qualification-2026-12-14.json`](evidence/llm-qualification-2026-12-14.json).

## Workbook qualification

Command:

```bash
.venv/bin/python scripts/qualify_workbook.py
```

Result: 21/21 checks passed, `VERIFIED_STATIC_RECALCULATION_NOT_TESTED`.

- Checked exact sheet/header layout, formula functions (`IF`, `OR`, `AND`, `IFERROR`, `COUNTIF`, `COUNTIFS`, `SUMIFS`), no `_xlfn`, and no `MAX(...)` clamp in savings formulas.
- Verified missing baseline/touch values remain blank and are not converted to zero; negative savings record exists in synthetic demo data.
- Verified Dashboard measured formulas filter `data_origin="runtime"`, count synthetic demo rows separately, require numeric baseline and touch for eligible/savings totals, and keep machine runtime separate from human minutes saved.
- Verified Weekly_Report demo raw values match independent Python `aggregate_weekly` output for the same synthetic records; synthetic row is labelled `synthetic_demo` and `NOT MEASURED`.
- Verified Run_Log has `data_origin` validation, demo log event is marked `synthetic_demo`, and Baselines has no prefilled estimates.
- **Formula recalculation: `NOT TESTED`.** No LibreOffice, Gnumeric, `ssconvert`, `formulas`, `pycel` or other calculation engine is installed; no suite was installed. Opening the workbook in Excel or Google Sheets and recording recalculation evidence remains a manual step.

Evidence: [`docs/evidence/workbook-qualification-2026-12-14.json`](evidence/workbook-qualification-2026-12-14.json).

## Google Sheets live: BLOCKED

No authorised Google OAuth/service credential or uniquely identified dedicated test spreadsheet was available. No Google authentication, spreadsheet creation, read or write was attempted. The workbook template and static checks are verified, but live Google Sheets read/append/digest integration is **BLOCKED — OAuth/test spreadsheet unavailable**.

Manual steps required in the official UI:

1. Create or select a dedicated Google test spreadsheet (never production data). Import `templates/automation-time-ledger-template.xlsx` and keep the exact tabs/headers.
2. In the n8n test instance, create a managed Google Sheets OAuth2/service credential limited to that test spreadsheet; bind it to the trigger and Google Sheets nodes.
3. Replace every `REPLACE_WITH_GOOGLE_SHEET_ID` placeholder with the test spreadsheet ID (do not commit IDs if private; keep test evidence redacted).
4. Run the synthetic acceptance procedure in `n8n/workflows/README.md` and `docs/n8n-build-guide.md`, using request IDs `ATL-TEST-<timestamp>-<scenario>`; verify Ledger/Run_Log/Weekly_Report, sequential duplicate handling, blank unmeasured timing, and reconciliation.
5. Keep email/notifications disabled. Clean up only rows created by the test and record sanitized evidence.

## Zapier live: BLOCKED / NOT TESTED

No authorised Zapier session/account was available. No account, trial, Zap or paid credit was created or used. Local components remain verified only by the 49 offline Node tests. The updated [`zapier/BUILD-GUIDE.md`](../zapier/BUILD-GUIDE.md) and [`zapier/EVIDENCE-CHECKLIST.md`](../zapier/EVIDENCE-CHECKLIST.md) provide exact UI steps, field mappings, Paths/Filters rules, expected outcomes, error handling, task-accounting caveats and evidence requirements. Building and executing the Zaps in a dedicated test account remains manual and is required before any `VERIFIED` claim.

## Real time-savings measurement: NOT MEASURED

- The generated demo report's **21.00 minutes** is synthetic (`SYNTHETIC DEMO DATA — NOT MEASURED`) and must never be used as a benchmark, ROI or commercial claim.
- The n8n weekly harness fixture's 28-minute figure is also synthetic/mocked qualification data, not a human trial.
- No stopwatch manual baseline or human-touch trial was run. Use `Baselines` in the workbook and `docs/measurement-methodology.md`: time each synthetic case manually with a stopwatch, then measure actual review time after automation, leave blank when unmeasured, and use `0` only when verified no human touch was needed. Record platform runtime, setup time, trigger latency and task/API consumption separately; use `NOT MEASURED` until observed.

## Manual actions still required

1. **Google Sheets test account/OAuth**: dedicated test spreadsheet + managed n8n Google credential; execute live acceptance cases and record sanitized evidence.
2. **LLM live endpoint**: either provide explicit approval to load a local Ollama model (accepting shared-GPU risk) or restore an approved remote tunnel/provider endpoint; then run the acceptance set and evaluate real model outputs separately from the mock evidence.
3. **Workbook recalculation**: open in Excel or Google Sheets, verify formulas recalculate correctly (including missing-touch blank, negative savings, runtime separation) and save evidence.
4. **Zapier account**: build/test the intake and weekly Zaps in a dedicated test account using the guide/checklist; keep notifications off.
5. **Real time trials**: stopwatch manual baselines and actual human review times before any savings claim.
6. **Git push/PR**: this branch was prepared locally; pushing/opening a PR requires authenticated GitHub access in the execution shell.
