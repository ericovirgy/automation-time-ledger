from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from automation_time_ledger.metrics import (
    aggregate_weekly,
    compute_savings,
    week_window,
)

UTC = timezone.utc
WINDOW_START = datetime(2026, 11, 30, 0, 0, tzinfo=UTC)
WINDOW_END = datetime(2026, 12, 7, 0, 0, tzinfo=UTC)


def ledger_record(**overrides: Any) -> dict[str, Any]:
    record: dict[str, Any] = {
        "request_id": "req-1",
        "processed_at_utc": "2026-12-01T09:00:00Z",
        "data_origin": "runtime",
        "status": "SUCCESS",
        "needs_human_review": False,
        "retry_count": 0,
        "automation_runtime_seconds": None,
        "baseline_manual_minutes": None,
        "human_touch_minutes": None,
    }
    record.update(overrides)
    return record


@pytest.mark.parametrize(
    ("baseline", "touch", "expected"),
    [
        (10, 3, 7.0),
        (10.5, 3.25, 7.25),
        (10, 10, 0.0),
        (15, 22, -7.0),
        (12, 0, 12.0),
        (0, 0, 0.0),
        (10, None, None),
        (None, 0, None),
        (None, None, None),
    ],
)
def test_compute_savings_values(
    baseline: float | int | None,
    touch: float | int | None,
    expected: float | None,
) -> None:
    assert compute_savings(baseline, touch) == expected


@pytest.mark.parametrize(
    ("baseline", "touch"),
    [
        (-1, 0),
        (0, -1),
        (True, 0),
        (0, False),
        (math.nan, 1),
        (1, math.nan),
        (math.inf, 1),
        (1, -math.inf),
        ("10", 0),
        (0, "0"),
    ],
)
def test_compute_savings_rejects_invalid_numbers(
    baseline: object, touch: object
) -> None:
    with pytest.raises(ValueError):
        compute_savings(baseline, touch)  # type: ignore[arg-type]


def test_week_window_monday_to_monday() -> None:
    start, end = week_window(datetime(2026, 12, 2, 15, 30, tzinfo=UTC))
    assert start == WINDOW_START
    assert end == WINDOW_END
    assert start.tzinfo is UTC
    assert end.tzinfo is UTC
    start_monday, end_monday = week_window(datetime(2026, 11, 30, 0, 0, tzinfo=UTC))
    assert (start_monday, end_monday) == (WINDOW_START, WINDOW_END)


def test_week_window_sunday_belongs_to_current_week() -> None:
    start, end = week_window(datetime(2026, 12, 6, 23, 59, 59, tzinfo=UTC))
    assert start == WINDOW_START
    assert end == WINDOW_END


def test_week_window_next_monday_starts_new_week() -> None:
    start, end = week_window(datetime(2026, 12, 7, 0, 0, tzinfo=UTC))
    assert start == WINDOW_END
    assert end == datetime(2026, 12, 14, 0, 0, tzinfo=UTC)


def test_week_window_converts_timezone_offsets_to_utc() -> None:
    plus_two = timezone(timedelta(hours=2))
    minus_two = timezone(timedelta(hours=-2))
    start, end = week_window(datetime(2026, 12, 7, 1, 30, tzinfo=plus_two))
    assert (start, end) == (WINDOW_START, WINDOW_END)
    start, end = week_window(datetime(2026, 12, 6, 23, 30, tzinfo=minus_two))
    assert start == WINDOW_END
    assert end == datetime(2026, 12, 14, 0, 0, tzinfo=UTC)


def test_week_window_offset_weeks() -> None:
    anchor = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
    prev_start, prev_end = week_window(anchor, offset_weeks=-1)
    assert prev_start == datetime(2026, 11, 23, 0, 0, tzinfo=UTC)
    assert prev_end == WINDOW_START
    next_start, next_end = week_window(anchor, offset_weeks=1)
    assert next_start == WINDOW_END
    assert next_end == datetime(2026, 12, 14, 0, 0, tzinfo=UTC)


def test_week_window_rejects_naive_anchor_and_bool_offset() -> None:
    with pytest.raises(ValueError):
        week_window(datetime(2026, 12, 2, 12, 0))
    with pytest.raises(ValueError):
        week_window(datetime(2026, 12, 2, 12, 0, tzinfo=UTC), offset_weeks=True)


def test_aggregate_empty_window_returns_zeros() -> None:
    metrics = aggregate_weekly([], window_start=WINDOW_START, window_end=WINDOW_END)
    assert metrics.window_start_utc == "2026-11-30T00:00:00Z"
    assert metrics.window_end_utc == "2026-12-07T00:00:00Z"
    assert metrics.total_requests == 0
    assert metrics.processed_requests == 0
    assert metrics.pending_requests == 0
    assert metrics.successful_requests == 0
    assert metrics.success_rate is None
    assert metrics.human_review_requests == 0
    assert metrics.duplicate_requests == 0
    assert metrics.failed_requests == 0
    assert metrics.retry_count == 0
    assert metrics.automation_runtime_seconds_total == 0.0
    assert metrics.automation_runtime_records == 0
    assert metrics.eligible_records == 0
    assert metrics.excluded_records == 0
    assert metrics.baseline_total_minutes == 0.0
    assert metrics.human_touch_total_minutes == 0.0
    assert metrics.human_minutes_saved == 0.0
    assert metrics.is_reconciled is True


def test_aggregate_window_is_half_open_and_handles_offsets() -> None:
    records = [
        ledger_record(
            processed_at_utc="2026-11-29T23:59:59Z",
            baseline_manual_minutes=100,
            human_touch_minutes=0,
        ),
        ledger_record(
            processed_at_utc="2026-11-30T00:00:00Z",
            baseline_manual_minutes=10,
            human_touch_minutes=3,
        ),
        ledger_record(
            processed_at_utc="2026-12-07T00:00:00Z",
            baseline_manual_minutes=100,
            human_touch_minutes=0,
        ),
        ledger_record(
            processed_at_utc="2026-12-07T01:00:00+02:00",
            baseline_manual_minutes=5,
            human_touch_minutes=2,
        ),
        ledger_record(
            processed_at_utc="2026-12-07T02:00:00+02:00",
            baseline_manual_minutes=50,
            human_touch_minutes=0,
        ),
    ]
    metrics = aggregate_weekly(records, window_start=WINDOW_START, window_end=WINDOW_END)
    assert metrics.total_requests == 2
    assert metrics.processed_requests == 2
    assert metrics.success_rate == 1.0
    assert metrics.eligible_records == 2
    assert metrics.baseline_total_minutes == 15.0
    assert metrics.human_touch_total_minutes == 5.0
    assert metrics.human_minutes_saved == 10.0
    assert metrics.is_reconciled is True


def test_aggregate_accepts_offset_window_and_normalizes_strings() -> None:
    plus_two = timezone(timedelta(hours=2))
    records = [
        ledger_record(baseline_manual_minutes=10, human_touch_minutes=4),
    ]
    metrics = aggregate_weekly(
        records,
        window_start=datetime(2026, 11, 30, 2, 0, tzinfo=plus_two),
        window_end=datetime(2026, 12, 7, 2, 0, tzinfo=plus_two),
    )
    assert metrics.window_start_utc == "2026-11-30T00:00:00Z"
    assert metrics.window_end_utc == "2026-12-07T00:00:00Z"
    assert metrics.human_minutes_saved == 6.0


def test_aggregate_statuses_pending_duplicates_and_failed_eligibility() -> None:
    records = [
        ledger_record(
            status="SUCCESS",
            retry_count=0,
            automation_runtime_seconds=2.5,
            baseline_manual_minutes=10,
            human_touch_minutes=4,
        ),
        ledger_record(
            status="NEEDS_REVIEW",
            needs_human_review=True,
            retry_count=2,
            automation_runtime_seconds=None,
            baseline_manual_minutes=5,
            human_touch_minutes=5,
        ),
        ledger_record(
            status="FAILED",
            retry_count=1,
            automation_runtime_seconds=1.5,
            baseline_manual_minutes=8,
            human_touch_minutes=10,
        ),
        ledger_record(
            status="RETRYING",
            retry_count=0,
            automation_runtime_seconds=0.5,
            baseline_manual_minutes=7,
            human_touch_minutes=None,
        ),
        ledger_record(
            status="PROCESSING",
            baseline_manual_minutes=None,
            human_touch_minutes=3,
        ),
    ]
    metrics = aggregate_weekly(
        records,
        window_start=WINDOW_START,
        window_end=WINDOW_END,
        duplicate_requests=2,
    )
    assert metrics.total_requests == 7
    assert metrics.processed_requests == 3
    assert metrics.pending_requests == 2
    assert metrics.successful_requests == 1
    assert metrics.success_rate == pytest.approx(1 / 3)
    assert metrics.human_review_requests == 1
    assert metrics.duplicate_requests == 2
    assert metrics.failed_requests == 1
    assert metrics.retry_count == 3
    assert metrics.automation_runtime_seconds_total == 4.5
    assert metrics.automation_runtime_records == 3
    assert metrics.eligible_records == 3
    assert metrics.excluded_records == 2
    assert metrics.baseline_total_minutes == 23.0
    assert metrics.human_touch_total_minutes == 19.0
    assert metrics.human_minutes_saved == 4.0
    assert metrics.is_reconciled is True
    assert metrics.total_requests == (
        metrics.processed_requests + metrics.pending_requests + metrics.duplicate_requests
    )
    assert metrics.eligible_records + metrics.excluded_records == 5


def test_explicit_zero_touch_counts_and_missing_touch_is_excluded() -> None:
    records = [
        ledger_record(baseline_manual_minutes=10, human_touch_minutes=0),
        ledger_record(baseline_manual_minutes=10, human_touch_minutes=None),
        ledger_record(baseline_manual_minutes=None, human_touch_minutes=0),
    ]
    metrics = aggregate_weekly(records, window_start=WINDOW_START, window_end=WINDOW_END)
    assert metrics.eligible_records == 1
    assert metrics.excluded_records == 2
    assert metrics.baseline_total_minutes == 10.0
    assert metrics.human_touch_total_minutes == 0.0
    assert metrics.human_minutes_saved == 10.0


def test_aggregate_allows_negative_savings() -> None:
    records = [
        ledger_record(baseline_manual_minutes=15, human_touch_minutes=22),
    ]
    metrics = aggregate_weekly(records, window_start=WINDOW_START, window_end=WINDOW_END)
    assert metrics.human_minutes_saved == -7.0
    assert metrics.is_reconciled is True


def test_runtime_is_tracked_separately_and_does_not_affect_savings() -> None:
    records = [
        ledger_record(
            automation_runtime_seconds=120.0,
            baseline_manual_minutes=10,
            human_touch_minutes=3,
        ),
        ledger_record(automation_runtime_seconds=None),
    ]
    metrics = aggregate_weekly(records, window_start=WINDOW_START, window_end=WINDOW_END)
    assert metrics.automation_runtime_seconds_total == 120.0
    assert metrics.automation_runtime_records == 1
    assert metrics.human_minutes_saved == 7.0


def test_duplicates_only_still_reconciles() -> None:
    metrics = aggregate_weekly(
        [], window_start=WINDOW_START, window_end=WINDOW_END, duplicate_requests=2
    )
    assert metrics.total_requests == 2
    assert metrics.duplicate_requests == 2
    assert metrics.processed_requests == 0
    assert metrics.pending_requests == 0
    assert metrics.success_rate is None
    assert metrics.is_reconciled is True


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"processed_at_utc": "2026-12-01T09:00:00"}, "timezone"),
        ({"processed_at_utc": "not-a-date"}, "processed_at_utc"),
        ({"processed_at_utc": None}, "processed_at_utc"),
    ],
)
def test_aggregate_rejects_naive_or_invalid_record_timestamps(
    overrides: dict[str, Any], message: str
) -> None:
    rule = ledger_record(**overrides)
    with pytest.raises(ValueError, match=message):
        aggregate_weekly([rule], window_start=WINDOW_START, window_end=WINDOW_END)


def test_aggregate_rejects_invalid_window_and_duplicates() -> None:
    with pytest.raises(ValueError):
        aggregate_weekly(
            [],
            window_start=datetime(2026, 11, 30, 0, 0),
            window_end=WINDOW_END,
        )
    with pytest.raises(ValueError):
        aggregate_weekly(
            [],
            window_start=WINDOW_START,
            window_end=datetime(2026, 12, 7, 0, 0),
        )
    with pytest.raises(ValueError):
        aggregate_weekly([], window_start=WINDOW_END, window_end=WINDOW_START)
    with pytest.raises(ValueError):
        aggregate_weekly(
            [], window_start=WINDOW_START, window_end=WINDOW_START
        )
    with pytest.raises(ValueError):
        aggregate_weekly(
            [],
            window_start=WINDOW_START,
            window_end=WINDOW_END,
            duplicate_requests=-1,
        )
    with pytest.raises(ValueError):
        aggregate_weekly(
            [],
            window_start=WINDOW_START,
            window_end=WINDOW_END,
            duplicate_requests=True,
        )


def test_aggregate_filters_by_data_origin_and_never_mixes_synthetic_demo() -> None:
    records = [
        ledger_record(
            request_id="runtime-1",
            data_origin="runtime",
            baseline_manual_minutes=10,
            human_touch_minutes=4,
        ),
        ledger_record(
            request_id="synthetic-1",
            data_origin="synthetic_demo",
            baseline_manual_minutes=20,
            human_touch_minutes=5,
        ),
    ]
    runtime = aggregate_weekly(
        records,
        window_start=WINDOW_START,
        window_end=WINDOW_END,
        data_origin="runtime",
    )
    assert runtime.total_requests == 1
    assert runtime.eligible_records == 1
    assert runtime.baseline_total_minutes == 10.0
    assert runtime.human_minutes_saved == 6.0

    synthetic = aggregate_weekly(
        records,
        window_start=WINDOW_START,
        window_end=WINDOW_END,
        data_origin="synthetic_demo",
    )
    assert synthetic.total_requests == 1
    assert synthetic.eligible_records == 1
    assert synthetic.baseline_total_minutes == 20.0
    assert synthetic.human_minutes_saved == 15.0


def test_aggregate_rejects_invalid_data_origin_and_timing_ranges() -> None:
    with pytest.raises(ValueError, match="data_origin"):
        aggregate_weekly(
            [],
            window_start=WINDOW_START,
            window_end=WINDOW_END,
            data_origin="external",
        )
    missing_origin = ledger_record()
    del missing_origin["data_origin"]
    with pytest.raises(ValueError, match="data_origin"):
        aggregate_weekly(
            [missing_origin],
            window_start=WINDOW_START,
            window_end=WINDOW_END,
        )
    bad_records = [
        ledger_record(data_origin="external"),
        ledger_record(data_origin=""),
        ledger_record(data_origin=None),
        ledger_record(baseline_manual_minutes=-1, human_touch_minutes=1),
        ledger_record(baseline_manual_minutes=10, human_touch_minutes=-1),
        ledger_record(baseline_manual_minutes=241, human_touch_minutes=1),
        ledger_record(baseline_manual_minutes=10, human_touch_minutes=1441),
        ledger_record(baseline_manual_minutes=True, human_touch_minutes=1),
    ]
    for record in bad_records:
        with pytest.raises(ValueError):
            aggregate_weekly(
                [record], window_start=WINDOW_START, window_end=WINDOW_END
            )


def test_aggregate_rejects_unknown_or_blank_status() -> None:
    for bad_status in ("", "UNKNOWN", None):
        with pytest.raises(ValueError, match="status"):
            aggregate_weekly(
                [ledger_record(status=bad_status)],
                window_start=WINDOW_START,
                window_end=WINDOW_END,
            )


def test_aggregate_pending_statuses_are_explicit() -> None:
    metrics = aggregate_weekly(
        [
            ledger_record(status="RETRYING"),
            ledger_record(status="PROCESSING"),
        ],
        window_start=WINDOW_START,
        window_end=WINDOW_END,
    )
    assert metrics.processed_requests == 0
    assert metrics.pending_requests == 2
    assert metrics.success_rate is None
    assert metrics.is_reconciled is True
