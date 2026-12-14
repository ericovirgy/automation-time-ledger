"""Time savings and weekly ledger metrics.

Rules:
* Missing values are never coerced to zero. ``compute_savings`` returns ``None``
  when either side is missing, while an explicit zero touch time is valid.
* Savings may be negative. There is deliberately no ``max(0, ...)`` clamp.
* Records missing either baseline or human touch time are excluded from
  minutes totals. ``FAILED`` records with both values present remain eligible,
  because human effort already spent on a failed run is still real effort.
* Automation runtime is reported separately and is never subtracted from
  human minutes saved.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .contracts import DATA_ORIGINS
from .validation import format_utc, is_finite_number, parse_iso_datetime

PROCESSED_STATUSES = frozenset({"SUCCESS", "NEEDS_REVIEW", "FAILED"})
PENDING_STATUSES = frozenset({"RETRYING", "PROCESSING"})
VALID_STATUSES = PROCESSED_STATUSES | PENDING_STATUSES
BASELINE_MAX_MINUTES = 240.0
HUMAN_TOUCH_MAX_MINUTES = 1440.0


def _require_non_negative_number(value: object, name: str) -> float:
    if not is_finite_number(value) or value < 0:  # type: ignore[operator]
        raise ValueError(f"{name} must be a finite non-negative number")
    return float(value)  # type: ignore[arg-type]


def compute_savings(
    baseline_manual_minutes: float | int | None,
    human_touch_minutes: float | int | None,
) -> float | None:
    """Compute human minutes saved, preserving negatives and explicit zeros."""

    if baseline_manual_minutes is None or human_touch_minutes is None:
        return None
    baseline = _require_non_negative_number(
        baseline_manual_minutes, "baseline_manual_minutes"
    )
    human_touch = _require_non_negative_number(
        human_touch_minutes, "human_touch_minutes"
    )
    return baseline - human_touch


def _require_aware_datetime(value: object, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be a timezone-aware datetime")
    return value.astimezone(timezone.utc)


def week_window(anchor: datetime, offset_weeks: int = 0) -> tuple[datetime, datetime]:
    """Return the ISO calendar week [Monday 00:00 UTC, next Monday 00:00 UTC).

    ``offset_weeks=-1`` returns the previous week.
    """

    if not isinstance(offset_weeks, int) or isinstance(offset_weeks, bool):
        raise ValueError("offset_weeks must be an integer")
    anchor_utc = _require_aware_datetime(anchor, "anchor")
    monday = anchor_utc.date() - timedelta(days=anchor_utc.weekday())
    start_date = monday + timedelta(weeks=offset_weeks)
    start = datetime(
        start_date.year,
        start_date.month,
        start_date.day,
        tzinfo=timezone.utc,
    )
    end = start + timedelta(days=7)
    return start, end


def _record_timestamp(record: Mapping[str, Any], index: int) -> datetime:
    raw = record.get("processed_at_utc")
    if not isinstance(raw, str):
        raise ValueError(f"record {index}: processed_at_utc must be an ISO 8601 string")
    try:
        parsed = parse_iso_datetime(raw)
    except ValueError as exc:
        raise ValueError(f"record {index}: processed_at_utc {exc}") from exc
    return parsed.astimezone(timezone.utc)


def _record_origin(record: Mapping[str, Any], index: int) -> str:
    origin = record.get("data_origin")
    if not isinstance(origin, str) or origin not in DATA_ORIGINS:
        raise ValueError(
            f"record {index}: data_origin must be one of: {', '.join(DATA_ORIGINS)}"
        )
    return origin


def _optional_timing_minutes(
    record: Mapping[str, Any], field: str, maximum: float, index: int
) -> float | None:
    raw = record.get(field)
    if raw is None:
        return None
    if not is_finite_number(raw):
        raise ValueError(f"record {index}: {field} must be a finite number or null")
    value = float(raw)
    if value < 0 or value > maximum:
        raise ValueError(f"record {index}: {field} must be between 0 and {maximum:g}")
    return value


def _record_retry_count(record: Mapping[str, Any], index: int) -> int:
    value = record.get("retry_count", 0)
    if value is None:
        return 0
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"record {index}: retry_count must be a non-negative integer")
    return value


@dataclass(frozen=True)
class WeeklyMetrics:
    """Aggregated metrics for one reporting window."""

    window_start_utc: str
    window_end_utc: str
    total_requests: int
    processed_requests: int
    pending_requests: int
    successful_requests: int
    success_rate: float | None
    human_review_requests: int
    duplicate_requests: int
    failed_requests: int
    retry_count: int
    automation_runtime_seconds_total: float
    automation_runtime_records: int
    eligible_records: int
    excluded_records: int
    baseline_total_minutes: float
    human_touch_total_minutes: float
    human_minutes_saved: float

    @property
    def is_reconciled(self) -> bool:
        """Check request and eligible-record reconciliation identities."""

        in_window = self.processed_requests + self.pending_requests
        return (
            self.total_requests == in_window + self.duplicate_requests
            and self.eligible_records + self.excluded_records == in_window
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dictionary with all metric fields."""

        return {
            "window_start_utc": self.window_start_utc,
            "window_end_utc": self.window_end_utc,
            "total_requests": self.total_requests,
            "processed_requests": self.processed_requests,
            "pending_requests": self.pending_requests,
            "successful_requests": self.successful_requests,
            "success_rate": self.success_rate,
            "human_review_requests": self.human_review_requests,
            "duplicate_requests": self.duplicate_requests,
            "failed_requests": self.failed_requests,
            "retry_count": self.retry_count,
            "automation_runtime_seconds_total": self.automation_runtime_seconds_total,
            "automation_runtime_records": self.automation_runtime_records,
            "eligible_records": self.eligible_records,
            "excluded_records": self.excluded_records,
            "baseline_total_minutes": self.baseline_total_minutes,
            "human_touch_total_minutes": self.human_touch_total_minutes,
            "human_minutes_saved": self.human_minutes_saved,
            "is_reconciled": self.is_reconciled,
        }


def aggregate_weekly(
    records: Iterable[Mapping[str, Any]],
    *,
    window_start: datetime,
    window_end: datetime,
    duplicate_requests: int = 0,
    data_origin: str = "runtime",
) -> WeeklyMetrics:
    """Aggregate ledger records whose ``processed_at_utc`` falls in [start, end).

    Only records whose ``data_origin`` matches the requested report origin are
    included. This prevents synthetic demo rows from being mixed into a
    runtime report (and vice versa). Every record must declare a non-empty
    ``data_origin`` of ``runtime`` or ``synthetic_demo``; missing or invalid
    values raise ``ValueError`` rather than silently entering measured totals.
    """

    start = _require_aware_datetime(window_start, "window_start")
    end = _require_aware_datetime(window_end, "window_end")
    if start >= end:
        raise ValueError("window_start must be earlier than window_end")
    if data_origin not in DATA_ORIGINS:
        raise ValueError(f"data_origin must be one of: {', '.join(DATA_ORIGINS)}")
    if (
        not isinstance(duplicate_requests, int)
        or isinstance(duplicate_requests, bool)
        or duplicate_requests < 0
    ):
        raise ValueError("duplicate_requests must be a non-negative integer")

    in_window: list[Mapping[str, Any]] = []
    for index, record in enumerate(records, 1):
        if not isinstance(record, Mapping):
            raise ValueError(f"record {index}: must be an object")
        if _record_origin(record, index) != data_origin:
            continue
        timestamp = _record_timestamp(record, index)
        if start <= timestamp < end:
            in_window.append(record)

    processed_requests = 0
    pending_requests = 0
    successful_requests = 0
    failed_requests = 0
    human_review_requests = 0
    retry_total = 0
    runtime_total = 0.0
    runtime_records = 0
    eligible_records = 0
    excluded_records = 0
    baseline_total = 0.0
    human_touch_total = 0.0

    for index, record in enumerate(in_window, 1):
        status = record.get("status")
        if not isinstance(status, str) or status not in VALID_STATUSES:
            raise ValueError(f"record {index}: invalid status")
        if status in PROCESSED_STATUSES:
            processed_requests += 1
        else:
            pending_requests += 1
        if status == "SUCCESS":
            successful_requests += 1
        if status == "FAILED":
            failed_requests += 1
        if record.get("needs_human_review") is True:
            human_review_requests += 1
        retry_total += _record_retry_count(record, index)

        runtime = record.get("automation_runtime_seconds")
        if runtime is not None:
            if not is_finite_number(runtime) or runtime < 0:
                raise ValueError(
                    f"record {index}: automation_runtime_seconds must be non-negative"
                )
            runtime_total += float(runtime)
            runtime_records += 1

        baseline = _optional_timing_minutes(
            record, "baseline_manual_minutes", BASELINE_MAX_MINUTES, index
        )
        touch = _optional_timing_minutes(
            record, "human_touch_minutes", HUMAN_TOUCH_MAX_MINUTES, index
        )
        if baseline is not None and touch is not None:
            eligible_records += 1
            baseline_total += baseline
            human_touch_total += touch
        else:
            excluded_records += 1

    record_count = len(in_window)
    total_requests = record_count + duplicate_requests
    success_rate = (
        successful_requests / processed_requests if processed_requests > 0 else None
    )
    human_minutes_saved = baseline_total - human_touch_total

    return WeeklyMetrics(
        window_start_utc=format_utc(start),
        window_end_utc=format_utc(end),
        total_requests=total_requests,
        processed_requests=processed_requests,
        pending_requests=pending_requests,
        successful_requests=successful_requests,
        success_rate=success_rate,
        human_review_requests=human_review_requests,
        duplicate_requests=duplicate_requests,
        failed_requests=failed_requests,
        retry_count=retry_total,
        automation_runtime_seconds_total=runtime_total,
        automation_runtime_records=runtime_records,
        eligible_records=eligible_records,
        excluded_records=excluded_records,
        baseline_total_minutes=baseline_total,
        human_touch_total_minutes=human_touch_total,
        human_minutes_saved=human_minutes_saved,
    )


def _format_number(value: float | int | None) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    formatted = f"{value:.4f}".rstrip("0").rstrip(".")
    return "0" if formatted in ("", "-0") else formatted


def _format_minutes(value: float) -> str:
    formatted = f"{value:.2f}"
    return "0.00" if formatted == "-0.00" else formatted


def render_weekly_report_markdown(
    metrics: WeeklyMetrics,
    *,
    title: str = "Weekly Report",
    data_origin: str = "runtime",
) -> str:
    """Render a Markdown weekly report for the given metrics."""

    if data_origin not in DATA_ORIGINS:
        raise ValueError(f"data_origin must be one of: {', '.join(DATA_ORIGINS)}")
    lines: list[str] = [f"# {title}", ""]
    if data_origin == "synthetic_demo":
        lines.extend(
            [
                "> **SYNTHETIC DEMO DATA — NOT MEASURED**",
                ">",
                "> This report uses synthetic fixture records for demonstration only.",
                "",
            ]
        )
    lines.extend(
        [
            f"- Data origin: `{data_origin}`",
            f"- Window start (UTC): `{metrics.window_start_utc}`",
            f"- Window end (UTC): `{metrics.window_end_utc}`",
            f"- `window_start_utc`: {metrics.window_start_utc}",
            f"- `window_end_utc`: {metrics.window_end_utc}",
            "",
            "## Request volume and outcomes",
            "",
            f"- `total_requests`: {metrics.total_requests}",
            f"- `processed_requests`: {metrics.processed_requests}",
            f"- `pending_requests`: {metrics.pending_requests}",
            f"- `successful_requests`: {metrics.successful_requests}",
            f"- `success_rate`: {_format_number(metrics.success_rate)}",
            f"- `human_review_requests`: {metrics.human_review_requests}",
            f"- `duplicate_requests`: {metrics.duplicate_requests}",
            f"- `failed_requests`: {metrics.failed_requests}",
            f"- `retry_count`: {metrics.retry_count}",
            "",
            "## Automation runtime (tracked separately)",
            "",
            f"- `automation_runtime_seconds_total`: {_format_minutes(metrics.automation_runtime_seconds_total)}",
            f"- `automation_runtime_records`: {metrics.automation_runtime_records}",
            "",
            "## Human time and savings",
            "",
            f"- `eligible_records`: {metrics.eligible_records}",
            f"- `excluded_records`: {metrics.excluded_records}",
            f"- `baseline_total_minutes`: {_format_minutes(metrics.baseline_total_minutes)}",
            f"- `human_touch_total_minutes`: {_format_minutes(metrics.human_touch_total_minutes)}",
            f"- `human_minutes_saved`: {_format_minutes(metrics.human_minutes_saved)}",
            "",
            "## Reconciliation",
            "",
            f"- `is_reconciled`: {_format_number(metrics.is_reconciled)}",
            "",
            "## Notes",
            "",
            "- Automation runtime is reported separately and is not subtracted from human minutes saved.",
            "- Human minutes saved can be negative when human touch time exceeds the manual baseline.",
            "- Records with missing baseline or human touch minutes are excluded from minute totals; missing values are never treated as zero.",
            "",
        ]
    )
    return "\n".join(lines)


def load_jsonl(path: str | Path) -> list[dict[str, Any]]:
    """Read UTF-8 JSONL records, skipping blank lines."""

    file_path = Path(path)
    records: list[dict[str, Any]] = []
    with file_path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                parsed = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{file_path}: line {line_number}: invalid JSON") from exc
            if not isinstance(parsed, dict):
                raise ValueError(f"{file_path}: line {line_number}: record must be an object")
            records.append(parsed)
    return records


def write_jsonl(path: str | Path, records: Iterable[Mapping[str, Any]]) -> None:
    """Write records as UTF-8 JSONL with one compact object per line."""

    file_path = Path(path)
    if file_path.parent and not file_path.parent.exists():
        file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            if not isinstance(record, Mapping):
                raise ValueError("JSONL records must be objects")
            handle.write(
                json.dumps(dict(record), ensure_ascii=False, sort_keys=True) + "\n"
            )
