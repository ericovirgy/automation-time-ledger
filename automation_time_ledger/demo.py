"""Synthetic demo weekly report generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .contracts import DATA_ORIGINS
from .metrics import (
    WeeklyMetrics,
    aggregate_weekly,
    load_jsonl,
    render_weekly_report_markdown,
)
from .schema_validation import SchemaValidationError, validate_against_schema
from .validation import parse_iso_datetime

DEMO_WINDOW_START = "2026-11-30T00:00:00Z"
DEMO_WINDOW_END = "2026-12-07T00:00:00Z"
PROCESSED_SCHEMA = "processed-request.schema.json"


def _write_text(path: Path, text: str) -> None:
    if path.parent and not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def generate_demo_report(
    *,
    ledger_path: str | Path,
    output_markdown: str | Path,
    output_json: str | Path | None = None,
    window_start: str = DEMO_WINDOW_START,
    window_end: str = DEMO_WINDOW_END,
    duplicate_requests: int = 1,
    title: str = "Weekly Report",
    data_origin: str = "runtime",
) -> WeeklyMetrics:
    """Generate Markdown (and optional JSON) weekly reports from a ledger file."""

    if data_origin not in DATA_ORIGINS:
        raise ValueError(f"data_origin must be one of: {', '.join(DATA_ORIGINS)}")
    records = load_jsonl(ledger_path)
    for index, record in enumerate(records, 1):
        try:
            validate_against_schema(record, PROCESSED_SCHEMA)
        except SchemaValidationError as exc:
            raise ValueError(f"ledger record {index}: {exc}") from exc

    start = parse_iso_datetime(window_start)
    end = parse_iso_datetime(window_end)
    metrics = aggregate_weekly(
        records,
        window_start=start,
        window_end=end,
        duplicate_requests=duplicate_requests,
        data_origin=data_origin,
    )
    markdown = render_weekly_report_markdown(
        metrics,
        title=title,
        data_origin=data_origin,
    )
    _write_text(Path(output_markdown), markdown)
    if output_json is not None:
        payload: dict[str, Any] = {
            "title": title,
            "data_origin": data_origin,
            **metrics.to_dict(),
        }
        _write_text(
            Path(output_json),
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
        )
    return metrics
