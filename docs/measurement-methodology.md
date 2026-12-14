# Measurement methodology

## What is measured

| Metric | Definition | Source |
|---|---|---|
| Manual baseline (minutes) | Human time to read, classify, identify missing information, route and log a request without automation. | Timed manual trial. |
| Human touch time (minutes) | Actual human time spent reviewing or correcting the automated result. | Reviewer-entered timer measurement. |
| Automation runtime (seconds) | Elapsed machine time from trigger to completed workflow. | Workflow execution timestamps. |
| Human minutes saved | Manual baseline minus human touch time. | Formula in the ledger. |
| Processing success rate | Successfully completed requests divided by requests attempted. | Ledger statuses. |
| Human review rate | Requests flagged for human review divided by processed requests. | Ledger flags. |

## Baseline protocol

1. Prepare a representative synthetic test set before testing either platform.
2. Process each case manually using the exact same task definition: read, classify, identify missing fields, choose a team and record the result.
3. Start the timer when the case is opened and stop it when the record is complete.
4. Record the observed time for each case. Do not estimate retrospectively.
5. Report sample size, median and mean. Keep category-level results where the sample is large enough.
6. Use the same cases for both automation platforms.

## Automated trial protocol

1. Reset only the test spreadsheet data, not the platform account or unrelated workflows.
2. Submit the same synthetic request set to the selected platform.
3. Record machine runtime from workflow execution metadata.
4. For requests requiring human review, time the actual review/correction work and enter `human_touch_minutes`.
5. Verify that every request ID has exactly one final ledger result.
6. Export execution evidence and record platform plan, task/API consumption and test date.

## Formulas

```text
human_minutes_saved = baseline_manual_minutes - human_touch_minutes
net_human_hours_saved = SUM(human_minutes_saved) / 60
processing_success_rate = successful_requests / attempted_requests
human_review_rate = requests_flagged_for_review / processed_requests
```

Negative savings are valid and must remain visible. Automation runtime is reported separately; it is not subtracted from human labour time because machine elapsed time is not necessarily staff effort.

## Reporting rules

- Always include the test date and sample size.
- Never claim production savings based on synthetic tests.
- Do not extrapolate monthly or annual ROI without a stated request volume and cost model.
- Separate measured results from assumptions and projections.
- Disclose failed, retried and excluded runs.
