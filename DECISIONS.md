# Decisions

## D-001: Use the task's closed contract and field names
- Context: Starter used `submitted_at_utc`/`channel` and billing-oriented categories, while the mission specifies `received_at`/`source` and a different category set.
- Alternatives considered: Keep starter names and add aliases; rewrite fixtures to the new contract.
- Decision: Adopt `request_id`, `received_at`, `source`, `subject`, `message`, optional `baseline_manual_minutes`; categories `access_request`, `software_request`, `incident_report`, `information_request`, `other`.
- Justification: One strict contract across Python, n8n, Zapier and Sheets avoids lossy mappings.
- Consequences: Existing starter fixtures/schema/workbook headers are migrated; starter commit remains in Git history.

## D-002: Deterministic routing and review gate
- Context: The LLM must not control routing or make consequential decisions.
- Alternatives considered: Trust LLM team suggestion; deterministic mapping with review override.
- Decision: Category-to-team mapping is deterministic; any review condition forces `manual_assignment`, `NEEDS_REVIEW` and `needs_human_review=true`. Invalid LLM output produces null classification fields, never a guessed category.
- Justification: Safe, auditable and testable.
- Consequences: n8n Code node and Zapier Code step mirror the Python rules; contract tests keep them aligned.

## D-003: Human-time measurement excludes missing values
- Context: An unrecorded review must not be treated as zero human effort.
- Alternatives considered: Default missing touch time to zero; exclude records missing baseline or touch from confirmed totals.
- Decision: `human_minutes_saved = baseline_manual_minutes - human_touch_minutes`; blank/null values stay blank; eligible records require both numbers; negative savings remain visible; machine runtime is reported separately.
- Justification: Matches mission measurement rules and avoids hidden effort or inflated ROI.
- Consequences: Weekly report must expose eligible and excluded counts and reconcile totals with the Ledger.

## D-004: Synthetic demo data is separate from runtime measurements
- Context: Workbook and demo report need illustrative rows without presenting them as measured results.
- Alternatives considered: Leave everything blank; label demo rows explicitly via `data_origin`.
- Decision: `data_origin` is `runtime` or `synthetic_demo`. Dashboard measured metrics and published claims use runtime rows only. Demo report is explicitly marked `SYNTHETIC DEMO DATA — NOT MEASURED`.
- Justification: Demonstrates the reporting mechanics without inventing ROI.
- Consequences: No baseline values are prefilled in `Baselines`; only illustrative rows in Ledger/Run_Log/Weekly_Report are labelled synthetic.

## D-005: LLM HTTP/client errors are recorded as human review
- Context: Invalid model output and endpoint failure must not produce an invented classification.
- Alternatives considered: Write FAILED without review; write NEEDS_REVIEW with null classification and an explicit safe error code.
- Decision: The n8n/Zapier flows record exhausted LLM client errors as NEEDS_REVIEW with `llm_error`, null classification fields, `manual_assignment`, safe `llm_client_error` note and an `llm_error` Run_Log event; n8n exhausted retries record `retry_count=2`. FAILED remains valid in the schema and weekly metrics for other failures.
- Justification: Keeps the request visible for human action instead of silently dropping it or guessing.
- Consequences: Live execution must be checked against the accepted policy; test procedure documents the expected row/event.

## D-006: n8n import verified locally; live execution remains not tested
- Context: The mission requires real importable workflows without fabricating verification.
- Alternatives considered: Leave exports untested because n8n/Docker were absent initially; install n8n locally in `/tmp` with npm and attempt a real CLI import.
- Decision: Install n8n 2.50.11 and SQLite driver in `/tmp` only, import both workflows into a temporary SQLite user folder, list and export them. Record the exact evidence. Keep status PARTIAL because no Google Sheets/LLM execution was run.
- Justification: Real import evidence raises confidence while preserving honesty about untested live integrations.
- Consequences: `n8n/workflows/README.md` and public docs state import verified, live execution NOT TESTED; no service is left running and no global package was installed.

## D-007: Independent-review hardening fixes
- Context: The first independent review found a risk of mixing `synthetic_demo` rows into runtime weekly reports, `processed_at` vs `processed_at_utc` naming drift, unvalidated negative/out-of-range timing values, packaging data unavailable outside editable installs, formula-like Zapier summaries, and fragile n8n error-branch wiring.
- Alternatives considered: Document the limitations only; or fix the contract/aggregators/workflows and add regression tests.
- Decision: Standardize on `processed_at_utc` everywhere; add `data_origin` filtering and strict status/timing/timestamp validation to Python and JS weekly aggregators; add `data_origin` to `Run_Log`; package schema/example data with fallback resolution and verify a non-editable wheel install; sanitize formula-like Zapier summary text; wire n8n's Parse node directly to both Ledger append and the LLM-error check (not through the Sheets append output); include prompt-injection reason on invalid LLM/client-error results in JS; tighten timestamp syntax parity. After the second review round, make `data_origin` strictly required and validated (missing/empty/invalid raises in both Python and JS instead of defaulting or silently skipping) and fix JS date construction for years 0001–0099.
- Justification: Fixes correctness, data-integrity, packaging and security issues rather than hiding them in documentation.
- Consequences: Tests expanded; runtime reports cannot include synthetic demo data; workbook Ledger runtime appends still leave per-row `human_minutes_saved` blank by design (documented), while Dashboard/Weekly_Report compute from raw baseline/touch values.

## D-008: Live qualification uses isolated mocks where external access is unavailable
- Context: The public repository and CI are verified, but Google Sheets OAuth/test spreadsheet, Zapier account and a safe live LLM endpoint are not available in this environment. Local Ollama lists models but loading them risks the shared iGPU; the remote fallback tunnel is unavailable.
- Alternatives considered: Attempt local model inference anyway, fabricate live evidence, or stop all qualification until credentials arrive.
- Decision: Keep live external integrations blocked where no authorised credentials exist. Execute production-derived n8n workflow copies only in a temporary isolated n8n instance with external Google Sheets/LLM nodes replaced by deterministic local mocks, labelled `MOCKED_EXTERNAL_IO`; production workflow files remain unchanged. Qualify the Python OpenAI-compatible adapter over real localhost HTTP against a deterministic mock server (`MOCKED_ONLY`). Record workbook static/reconciliation evidence and mark formula recalculation `NOT TESTED` because no calculation engine is installed. Do not load local Ollama models without explicit approval; do not treat synthetic 21.00 minutes as measured savings.
- Justification: Produces reproducible, honest evidence for the layers that can be tested without credentials or GPU risk, while keeping blocked/not-tested states explicit.
- Consequences: n8n runtime evidence demonstrates Code/IF/HTTP/error-branch behaviour but not live Google Sheets/LLM. Zapier stays `BLOCKED / NOT TESTED`. Live qualification docs and evidence files must always state the mock or blocked mode.
