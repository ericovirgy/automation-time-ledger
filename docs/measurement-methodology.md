# Measurement methodology

## Purpose

The project measures whether automation reduces human effort on a repeated triage task. It separates true human labour from machine elapsed time and refuses to fill gaps with assumptions.

## Metrics

| Metric | Definition | Source |
|---|---|---|
| `baseline_manual_minutes` | Human time to read, classify, identify missing information, route and record a request manually. | Stopwatch-timed manual trial for the same task definition. |
| `human_touch_minutes` | Actual human time spent reviewing, correcting or completing the automated result. | Reviewer-entered timed measurement. Blank when not measured; `0` only when verified no human touch was needed. |
| `automation_runtime_seconds` | Elapsed machine time for the automation run. | Workflow execution timestamps; reported separately. |
| `human_minutes_saved` | `baseline_manual_minutes - human_touch_minutes`. | Computed only when both inputs are present. Negative values remain visible. |
| `processing_success_rate` | `successful_requests / processed_requests`. | Ledger statuses in the reporting window. Blank when the denominator is zero. |
| `human_review_rate` | Requests flagged for human review divided by recorded requests. | Ledger `needs_human_review`. |
| `eligible_records` | Ledger rows in the window with both baseline and human touch recorded. | Numeric validation of both timing fields. |
| `excluded_records` | Ledger rows in the window missing baseline and/or human touch. | Ledger window count minus eligible count. |

## Rules that must not be broken

1. **Machine runtime is not human effort.** `automation_runtime_seconds` is never subtracted from `human_minutes_saved`.
2. **Savings may be negative.** Do not use `max(0, ...)` or hide additional human work.
3. **No implicit zero.** A request without a recorded review time is not assumed to have zero human touch. Blank/null values stay blank.
4. **Exclusions are explicit.** Records without sufficient timing data are excluded from confirmed totals, and the report states both eligible and excluded counts.
5. **Baselines require timed trials.** Baselines must come from stopwatch measurements of the same task, not estimates or model output.
6. **Synthetic data is labelled.** Illustrative rows use `data_origin = synthetic_demo` and are reported as `SYNTHETIC DEMO DATA — NOT MEASURED`.
7. **No invented ROI.** Do not publish saving percentages, ROI or extrapolated annual savings without dated evidence and a stated volume/cost model. The 21.00-minute figure in `examples/demo-weekly-report.md` and the 28-minute figure in the n8n qualification harness fixture are synthetic/mocked demonstration values, not human trials or benchmarks.
8. **Live measurement status (2026-12-14):** `NOT MEASURED`. No stopwatch manual baseline or actual human-touch trial was run; follow the baseline and automated trial protocols below before making any savings claim.

## Baseline protocol

1. Prepare a representative synthetic test set before testing either platform.
2. Define the manual task precisely: open the case, read it, classify it, identify missing information, choose the team, and record the result.
3. Start the stopwatch when the case is opened and stop when the record is complete.
4. Record the observed time for each case, the date, the trial/task identifier and a non-personal observer identifier in `Baselines`. Never record names, emails or customer data.
5. Report sample size, median and mean. Keep category-level results only where the sample is large enough.
6. Use the same cases and manual task definition for both platforms.

## Automated trial protocol

1. Reset only the test spreadsheet data; never reset platform accounts or unrelated workflows.
2. Submit the synthetic request set to the selected platform.
3. Record runtime from workflow execution metadata or the measured workflow timer. State clearly if trigger latency or final write time is excluded.
4. For requests flagged for review, measure actual review/correction time with a timer and enter `human_touch_minutes`. Leave it blank if the review was not timed.
5. Verify each `request_id` has at most one final ledger row and every duplicate attempt appears in `Run_Log`.
6. Verify weekly totals against an independent calculation (the Python package and workbook/Google Sheets formulas or code).
7. Record platform plan, test date, tasks/API consumption and any failed/retried runs.

## Weekly window and reconciliation

- Reporting windows are ISO calendar weeks in UTC: Monday `00:00:00Z` inclusive to the following Monday `00:00:00Z` exclusive.
- Reports filter Ledger rows and `Run_Log` events to the report `data_origin` (`runtime` by default). A runtime report never includes `synthetic_demo` rows or demo run-log events.
- Ledger rows are filtered by `processed_at_utc`; duplicate events are filtered by `occurred_at_utc` in `Run_Log`.
- Matching-origin non-blank rows with malformed timestamps, unknown statuses or out-of-range timing values fail explicitly in the aggregator instead of being silently dropped or counted as zero. Blank/header rows are ignored.
- `total_requests = processed_requests + pending_requests + duplicate_requests`.
- `processed_requests` counts Ledger rows with final status `SUCCESS`, `NEEDS_REVIEW` or `FAILED`.
- `pending_requests` counts Ledger rows still in `RETRYING` or `PROCESSING`.
- `duplicate_requests` counts `Run_Log` rows with `event_type = duplicate`.
- `failed_requests` counts Ledger `FAILED`; `retry_count` sums Ledger `retry_count`.
- `eligible_records + excluded_records = processed_requests + pending_requests` for the Ledger window.
- `baseline_total_minutes`, `human_touch_total_minutes` and `human_minutes_saved` use eligible records only.
- `automation_runtime_seconds_total` sums non-null runtime values across Ledger rows in the window and is reported separately.
- `reconciliation_status`/`is_reconciled` is an internal arithmetic consistency guard over the selected window (count identities and explicit status/eligibility validation), not an independent audit of source data. Keep the source Ledger/Run_Log and dated trial evidence for external verification.
- `FAILED` records with both baseline and touch recorded remain eligible for human-minute totals because human effort already spent on a failed run is real work.

## Retry and failure accounting limitations

The n8n workflow retries failed HTTP requests up to three total attempts (two retries), but a run that succeeds after an internal retry still records `retry_count = 0`; only the exhausted retry branch records `retry_count = 2`. Individual internal retry attempts are not emitted as `Run_Log.retry` events, and exhausted LLM client errors are written as `NEEDS_REVIEW` plus an `llm_error` event (not `FAILED`). Zapier's build guide does not configure automatic retries; platform error handling/autoreplay depends on plan and must be verified. `failed_requests` and `retry_count` in this public implementation therefore reflect recorded data, not an exhaustive platform-level retry audit; exact accounting in production requires execution-level instrumentation. These values are never used to inflate human savings, and machine runtime remains separate.

## Reporting checklist

- Include the window, generation time, platform and `data_origin`.
- Include total, processed, pending, successful, review, duplicate, failed and retry counts.
- Include success rate only when the denominator is non-zero.
- Include runtime separately from human minutes.
- Include eligible and excluded counts and the reconciliation status (`OK` or `CHECK`).
- Disclose failed, retried and excluded runs.
- Keep measured results separate from synthetic examples and projections.
