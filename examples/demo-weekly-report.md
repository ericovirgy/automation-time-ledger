# Synthetic Demo Weekly Report

> **SYNTHETIC DEMO DATA — NOT MEASURED**
>
> This report uses synthetic fixture records for demonstration only.

- Data origin: `synthetic_demo`
- Window start (UTC): `2026-11-30T00:00:00Z`
- Window end (UTC): `2026-12-07T00:00:00Z`
- `window_start_utc`: 2026-11-30T00:00:00Z
- `window_end_utc`: 2026-12-07T00:00:00Z

## Request volume and outcomes

- `total_requests`: 9
- `processed_requests`: 8
- `pending_requests`: 0
- `successful_requests`: 3
- `success_rate`: 0.375
- `human_review_requests`: 5
- `duplicate_requests`: 1
- `failed_requests`: 0
- `retry_count`: 3

## Automation runtime (tracked separately)

- `automation_runtime_seconds_total`: 28.80
- `automation_runtime_records`: 8

## Human time and savings

- `eligible_records`: 6
- `excluded_records`: 2
- `baseline_total_minutes`: 61.00
- `human_touch_total_minutes`: 40.00
- `human_minutes_saved`: 21.00

## Reconciliation

- `is_reconciled`: true

## Notes

- Automation runtime is reported separately and is not subtracted from human minutes saved.
- Human minutes saved can be negative when human touch time exceeds the manual baseline.
- Records with missing baseline or human touch minutes are excluded from minute totals; missing values are never treated as zero.
