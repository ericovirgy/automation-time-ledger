from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from automation_time_ledger.metrics import (
    aggregate_weekly,
    load_jsonl,
    render_weekly_report_markdown,
    write_jsonl,
)

UTC = timezone.utc
WINDOW_START = datetime(2026, 11, 30, 0, 0, tzinfo=UTC)
WINDOW_END = datetime(2026, 12, 7, 0, 0, tzinfo=UTC)


def sample_metrics() -> Any:
    records: list[dict[str, Any]] = [
        {
            "request_id": "req-1",
            "processed_at_utc": "2026-12-01T09:00:00Z",
            "data_origin": "runtime",
            "status": "SUCCESS",
            "needs_human_review": False,
            "retry_count": 0,
            "automation_runtime_seconds": 12.5,
            "baseline_manual_minutes": 15,
            "human_touch_minutes": 22,
        },
        {
            "request_id": "req-2",
            "processed_at_utc": "2026-12-01T10:00:00Z",
            "data_origin": "runtime",
            "status": "NEEDS_REVIEW",
            "needs_human_review": True,
            "retry_count": 1,
            "automation_runtime_seconds": 1.5,
            "baseline_manual_minutes": None,
            "human_touch_minutes": 4,
        },
    ]
    return aggregate_weekly(
        records,
        window_start=WINDOW_START,
        window_end=WINDOW_END,
        duplicate_requests=1,
    )


def test_markdown_contains_all_fields_and_notes() -> None:
    metrics = sample_metrics()
    markdown = render_weekly_report_markdown(metrics)
    assert "# Weekly Report" in markdown
    assert "`runtime`" in markdown
    assert "SYNTHETIC DEMO DATA" not in markdown
    for field in (
        "window_start_utc",
        "window_end_utc",
        "total_requests",
        "processed_requests",
        "pending_requests",
        "successful_requests",
        "success_rate",
        "human_review_requests",
        "duplicate_requests",
        "failed_requests",
        "retry_count",
        "automation_runtime_seconds_total",
        "automation_runtime_records",
        "eligible_records",
        "excluded_records",
        "baseline_total_minutes",
        "human_touch_total_minutes",
        "human_minutes_saved",
        "is_reconciled",
    ):
        assert f"`{field}`" in markdown
    assert "`human_minutes_saved`: -7.00" in markdown
    assert "`automation_runtime_seconds_total`: 14.00" in markdown
    assert "not subtracted" in markdown
    assert "negative" in markdown
    assert "`total_requests`: 3" in markdown
    assert "`duplicate_requests`: 1" in markdown


def test_markdown_synthetic_warning_and_custom_title() -> None:
    metrics = sample_metrics()
    markdown = render_weekly_report_markdown(
        metrics,
        title="Demo Report",
        data_origin="synthetic_demo",
    )
    assert "# Demo Report" in markdown
    assert "SYNTHETIC DEMO DATA — NOT MEASURED" in markdown
    assert "`synthetic_demo`" in markdown


def test_markdown_none_success_rate_and_invalid_origin() -> None:
    empty = aggregate_weekly([], window_start=WINDOW_START, window_end=WINDOW_END)
    markdown = render_weekly_report_markdown(empty)
    assert "`success_rate`: n/a" in markdown
    assert "`human_minutes_saved`: 0.00" in markdown
    with pytest.raises(ValueError):
        render_weekly_report_markdown(empty, data_origin="unknown")


def test_to_dict_json_round_trip() -> None:
    metrics = sample_metrics()
    payload = metrics.to_dict()
    assert payload["is_reconciled"] is True
    assert payload["human_minutes_saved"] == -7.0
    round_tripped = json.loads(json.dumps(payload))
    assert round_tripped == payload
    assert set(round_tripped) == {
        "window_start_utc",
        "window_end_utc",
        "total_requests",
        "processed_requests",
        "pending_requests",
        "successful_requests",
        "success_rate",
        "human_review_requests",
        "duplicate_requests",
        "failed_requests",
        "retry_count",
        "automation_runtime_seconds_total",
        "automation_runtime_records",
        "eligible_records",
        "excluded_records",
        "baseline_total_minutes",
        "human_touch_total_minutes",
        "human_minutes_saved",
        "is_reconciled",
    }


def test_jsonl_round_trip_utf8_and_blank_lines(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "ledger.jsonl"
    records = [
        {"request_id": "a", "summary": "Ação com acentos e\nquebras"},
        {"request_id": "b", "summary": "日本語"},
    ]
    write_jsonl(path, records)
    assert load_jsonl(path) == records
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n   \n")
    assert load_jsonl(path) == records


def test_load_jsonl_rejects_invalid_lines(tmp_path: Path) -> None:
    path = tmp_path / "bad.jsonl"
    path.write_text("{not json}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 1"):
        load_jsonl(path)
    path.write_text("[1, 2, 3]\n", encoding="utf-8")
    with pytest.raises(ValueError, match="object"):
        load_jsonl(path)
