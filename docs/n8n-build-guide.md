# n8n implementation guide

n8n is the primary implementation. The repository ships two sanitised, importable workflow exports:

- `n8n/workflows/request-intake.json`: trigger, validation, duplicate check, LLM classification, deterministic rules, single ledger append, review/error branches and safe run-log events.
- `n8n/workflows/weekly-digest.json`: weekly schedule, previous UTC ISO week window, ledger/run-log reads, aggregation with reconciliation, `Weekly_Report` append and a disabled optional notification node.

Detailed node references, exact field mappings, verified node `typeVersion` values and operational limitations are in [n8n/workflows/README.md](../n8n/workflows/README.md).

## Verification status

- **Import: VERIFIED on 2026-12-14** with n8n 2.50.11 in a temporary local instance (SQLite data folder outside the repository). Both files imported with `Successfully imported 1 workflow.`, were listed by `n8n list:workflow`, and passed round-trip export with nodes/connections preserved; both remained `active: false`.
- **Runtime with mocked external I/O: VERIFIED (`MOCKED_EXTERNAL_IO`) on 2026-12-14.** `scripts/qualify_n8n_runtime.py` executed production-derived copies in the isolated n8n instance while replacing Google Sheets trigger/read/append and the LLM endpoint with local mocks. All 10 intake scenarios passed (valid, duplicate, invalid input, prompt injection, low confidence, missing information, critical urgency, invalid JSON, invalid enum, HTTP error) plus the weekly digest (34/34 checks). HTTP 500 exercised 3 real attempts and recorded `retry_count=2`. Execution IDs 1-11 are temporary SQLite IDs; evidence is in `docs/evidence/n8n-runtime-qualification-2026-12-14.json`.
- **Live external execution: BLOCKED / NOT TESTED.** No Google Sheets credentials/test spreadsheet, approved LLM endpoint, or notification recipient was bound. Running the acceptance procedure below in a configured test instance is still required before claiming live end-to-end operation. The optional email node remained disabled and no email was sent.

## Import and configuration

1. Use a clean n8n test instance and a dedicated test spreadsheet. Keep the tabs and headers from `templates/automation-time-ledger-template.xlsx` (`Intake`, `Ledger`, `Run_Log`, `Weekly_Report`). Keep `received_at` as plain text ISO 8601 with timezone.
2. Import both JSON files through **Workflows → Import from File** or the CLI:
   ```bash
   n8n import:workflow --input=n8n/workflows/request-intake.json
   n8n import:workflow --input=n8n/workflows/weekly-digest.json
   ```
   Both workflows are inactive after import.
3. Replace placeholders in the imported copies:
   - `REPLACE_WITH_GOOGLE_SHEET_ID` in every Google Sheets trigger/node.
   - `https://REPLACE_WITH_LLM_HOST/v1/chat/completions` with the approved OpenAI-compatible endpoint.
   - `REPLACE_WITH_LLM_MODEL` with the tested model (or expose `LLM_MODEL` if your instance allows it for Code nodes).
   - Optional `LLM_REVIEW_CONFIDENCE_THRESHOLD` override; the default constant is `0.70`. Confidence is an uncalibrated model indicator, not a probability.
4. Bind managed credentials after import. Never paste credentials into JSON files:
   - Google Sheets OAuth2/service credential with access to the test spreadsheet tabs.
   - Header Auth credential for the LLM endpoint if it requires a key; use authentication `None` for a local no-header endpoint.
   - Leave **Send Weekly Email (Optional, Disabled)** disabled; it has no credentials and placeholder sender/recipient.
5. Confirm workflow timezone is `UTC`. The weekly schedule is Monday 07:00 UTC.
6. Do not enable real notifications or connect production data.

## Acceptance test on a configured test instance

Use only synthetic payloads from `zapier/payloads/` as guidance and submit one row at a time:

1. Valid new request → one `Ledger` row, `SUCCESS` or `NEEDS_REVIEW` matching deterministic rules, `human_touch_minutes` blank, `human_minutes_saved` blank, `data_origin = runtime`.
2. Same `request_id` again → no second `Ledger` row; one `Run_Log` row with `event_type = duplicate`; LLM not called.
3. Prompt-injection request → `NEEDS_REVIEW`, `prompt_injection_suspected` in `review_reasons`, `suggested_team = manual_assignment`.
4. Invalid incoming row → no `Ledger` row; one `Run_Log` row `validation_error` with safe code-only detail.
5. Malformed or schema-invalid LLM output → one `Ledger` row `NEEDS_REVIEW` with blank classification fields, `invalid_llm_output`, safe `error_code`; one `Run_Log` row `llm_error`.
6. Repeated HTTP failure after bounded retries (`maxTries: 3`, `waitBetweenTries: 1000`) → `NEEDS_REVIEW` with `llm_error`, `llm_client_error` in notes, `retry_count = 2`, and one `Run_Log` row `llm_error`. This workflow records LLM client errors as review cases to avoid invented classifications; `FAILED` remains valid in the schema/metrics for other failures.
7. Weekly digest with synthetic Ledger/Run_Log rows → previous complete ISO week [Monday 00:00 UTC, next Monday 00:00 UTC), `Weekly_Report` row appended, `reconciliation_status = OK` (or investigate `CHECK`). No email sent.

Record execution IDs, dates, results and screenshots in your private evidence. Do not publish synthetic output as measured ROI.

## Reliability and limitations

- **Idempotency:** duplicate lookup is check-then-write; two concurrent executions for the same new `request_id` can both write. Google Sheets is not transactional. Use a transactional store with a unique constraint or an external lock in production.
- **Retries:** bounded (`maxTries: 3` = 2 retries) and coarse: all HTTP failures are retried, invalid JSON/schema is not retried, individual retry attempts are not emitted as separate `Run_Log` events, and a run that succeeds after an internal retry still records `retry_count = 0`; only the exhausted branch records `retry_count = 2`. The isolated mocked-IO harness observed 3 real HTTP attempts on HTTP 500 and `retry_count=2` on the error branch. Exact retry/failure accounting needs additional execution-level instrumentation.
- **Data origin:** `Run_Log` includes `data_origin`; the weekly aggregator filters Ledger rows and Run_Log events to the report origin and rejects malformed timestamps, unknown statuses or out-of-range timing values on matching-origin rows.
- **Runtime is partial:** the timer runs from the validation Code node to the parse/error Code node before the Ledger append; it excludes trigger polling/wait and spreadsheet write time. It is never subtracted from human savings.
- **Single-row assumption:** the current graph expects one `Intake` row per trigger execution; add batching/looping before bulk insertion.
- **Whole-tab reads:** duplicate lookup and weekly digest read full tabs; large sheets need filtered ranges or a database.
- **No Intake write-back:** `processing_status` is not updated by the workflow; outcomes live in `Ledger` and `Run_Log`.
- **No external notifications by default:** optional email node is disabled and has no credentials.
- **Not live-execution-tested:** import is verified, but Google Sheets/LLM execution must be exercised in a configured test account before production-like claims.
