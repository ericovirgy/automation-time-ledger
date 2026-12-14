"""Build the Automation Time Ledger Excel/Google Sheets template.

The workbook is reproducible from the synthetic fixtures in ``examples/``.
It requires ``openpyxl`` (a development-only dependency) and the project
package for the synthetic weekly-report example. No network calls are made.

Usage:
    python scripts/build_workbook.py
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from automation_time_ledger.metrics import aggregate_weekly  # noqa: E402

TEMPLATE_PATH = ROOT / "templates" / "automation-time-ledger-template.xlsx"
REQUESTS_PATH = ROOT / "examples" / "requests.jsonl"
DEMO_LEDGER_PATH = ROOT / "examples" / "demo_ledger.jsonl"

MAX_DATA_ROWS = 1000
MAX_BASELINE_ROWS = 500
MAX_WEEKLY_ROWS = 104

COLORS = {
    "navy": "17324D",
    "dark": "243B53",
    "header": "DCE6F1",
    "light": "F2F6FA",
    "note": "FFF2CC",
    "green": "E2EFDA",
    "amber": "FFF4E5",
    "red": "FCE4D6",
    "grey": "EDEDED",
    "border": "CBD5E1",
    "white": "FFFFFF",
}

SOURCES = ["form", "email", "manual_test"]
CATEGORIES = [
    "access_request",
    "software_request",
    "incident_report",
    "information_request",
    "other",
]
URGENCIES = ["low", "normal", "high", "critical"]
TEAMS = [
    "identity_and_access",
    "it_service_desk",
    "incident_response",
    "customer_support",
    "operations",
    "manual_assignment",
]
STATUSES = ["SUCCESS", "NEEDS_REVIEW", "FAILED", "RETRYING"]
INTAKE_STATUSES = ["NEW", "PROCESSING", "PROCESSED", "FAILED", "DUPLICATE"]
RUN_EVENT_TYPES = [
    "duplicate",
    "validation_error",
    "llm_error",
    "retry",
    "failure",
    "other",
]
PLATFORMS = ["n8n", "zapier", "demo_stub"]

INTAKE_HEADERS = [
    "request_id",
    "received_at",
    "source",
    "subject",
    "message",
    "baseline_manual_minutes",
    "processing_status",
]
LEDGER_HEADERS = [
    "request_id",
    "processed_at_utc",
    "platform",
    "status",
    "category",
    "urgency",
    "summary",
    "missing_fields",
    "suggested_team",
    "confidence",
    "needs_human_review",
    "review_reasons",
    "baseline_manual_minutes",
    "human_touch_minutes",
    "automation_runtime_seconds",
    "human_minutes_saved",
    "retry_count",
    "workflow_run_id",
    "data_origin",
    "notes",
]
RUN_LOG_HEADERS = [
    "event_id",
    "occurred_at_utc",
    "request_id",
    "platform",
    "event_type",
    "detail",
    "data_origin",
]
BASELINE_HEADERS = [
    "baseline_id",
    "category",
    "task_description",
    "trial_date_utc",
    "observer_id",
    "manual_minutes",
    "evidence_reference",
    "notes",
    "data_origin",
]
WEEKLY_HEADERS = [
    "week_start_utc",
    "week_end_utc",
    "generated_at_utc",
    "platform",
    "data_origin",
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
    "baseline_total_minutes",
    "human_touch_total_minutes",
    "human_minutes_saved",
    "eligible_records",
    "excluded_records",
    "reconciliation_status",
    "notes",
]

DASHBOARD_NOTE = (
    "Measured metrics below include only Ledger rows with data_origin = runtime. "
    "Rows marked synthetic_demo are illustrative and are excluded. Machine runtime "
    "is reported separately and is never subtracted from human minutes saved."
)

thin = Side(style="thin", color=COLORS["border"])
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)


def _fill(color: str) -> PatternFill:
    return PatternFill("solid", fgColor=color)


def _title(ws: Worksheet, title: str, end_column: int) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=end_column)
    cell = ws.cell(row=1, column=1, value=title)
    cell.font = Font(name="Carlito", size=16, bold=True, color=COLORS["white"])
    cell.fill = _fill(COLORS["navy"])
    cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 32


def _header_row(ws: Worksheet, row: int, headers: list[str], height: float = 36) -> None:
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        cell.font = Font(name="Carlito", size=11, bold=True, color=COLORS["white"])
        cell.fill = _fill(COLORS["navy"])
        cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[row].height = height


def _sub_header_row(ws: Worksheet, row: int, values: list[str]) -> None:
    for col, value in enumerate(values, 1):
        cell = ws.cell(row=row, column=col, value=value)
        cell.font = Font(name="Carlito", size=11, bold=True, color=COLORS["navy"])
        cell.fill = _fill(COLORS["header"])
        cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[row].height = 24


def _note(ws: Worksheet, start_row: int, end_row: int, end_column: int, text: str) -> None:
    ws.merge_cells(
        start_row=start_row,
        start_column=1,
        end_row=end_row,
        end_column=end_column,
    )
    cell = ws.cell(row=start_row, column=1, value=text)
    cell.font = Font(name="Carlito", size=10, italic=True, color=COLORS["dark"])
    cell.fill = _fill(COLORS["note"])
    cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
    cell.border = BORDER


def _set_widths(ws: Worksheet, widths: list[float]) -> None:
    for index, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(index)].width = width


def _add_list_validation(
    ws: Worksheet,
    values: list[str],
    cell_range: str,
    *,
    title: str,
    allow_blank: bool = True,
) -> None:
    validation = DataValidation(
        type="list",
        formula1='"' + ",".join(values) + '"',
        allow_blank=allow_blank,
    )
    validation.showErrorMessage = True
    validation.errorTitle = title
    validation.error = f"Allowed values: {', '.join(values)}"
    ws.add_data_validation(validation)
    validation.add(cell_range)


def _add_decimal_validation(
    ws: Worksheet,
    cell_range: str,
    *,
    minimum: float,
    maximum: float,
    title: str,
) -> None:
    validation = DataValidation(
        type="decimal",
        operator="between",
        formula1=str(minimum),
        formula2=str(maximum),
        allow_blank=True,
    )
    validation.showErrorMessage = True
    validation.errorTitle = title
    validation.error = f"Enter a number between {minimum} and {maximum}, or leave blank."
    ws.add_data_validation(validation)
    validation.add(cell_range)


def _add_whole_validation(ws: Worksheet, cell_range: str, *, title: str) -> None:
    validation = DataValidation(
        type="whole",
        operator="greaterThanOrEqual",
        formula1="0",
        allow_blank=True,
    )
    validation.showErrorMessage = True
    validation.errorTitle = title
    validation.error = "Enter a whole number greater than or equal to 0, or leave blank."
    ws.add_data_validation(validation)
    validation.add(cell_range)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _join_list(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, list):
        if not value:
            return ""
        return ";".join(str(item) for item in value)
    return str(value)


def _yes_no(value: Any) -> str | None:
    if value is None:
        return None
    return "Yes" if bool(value) else "No"


def _build_dashboard(ws: Worksheet) -> None:
    _title(ws, "AUTOMATION TIME LEDGER — DASHBOARD", 4)
    ws.merge_cells("A2:D2")
    note = ws["A2"]
    note.value = DASHBOARD_NOTE
    note.font = Font(name="Carlito", size=10, italic=True, color=COLORS["dark"])
    note.fill = _fill(COLORS["note"])
    note.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    note.border = BORDER
    ws.row_dimensions[2].height = 42

    _sub_header_row(ws, 4, ["Metric", "Value", "How calculated"])

    ledger_a = f"Ledger!A2:A{MAX_DATA_ROWS + 1}"
    ledger_d = f"Ledger!D2:D{MAX_DATA_ROWS + 1}"
    ledger_k = f"Ledger!K2:K{MAX_DATA_ROWS + 1}"
    ledger_m = f"Ledger!M2:M{MAX_DATA_ROWS + 1}"
    ledger_n = f"Ledger!N2:N{MAX_DATA_ROWS + 1}"
    ledger_o = f"Ledger!O2:O{MAX_DATA_ROWS + 1}"
    ledger_t = f"Ledger!T2:T{MAX_DATA_ROWS + 1}"
    runtime = '"runtime"'
    synthetic = '"synthetic_demo"'

    metrics: list[tuple[str, str, str, str]] = [
        (
            "Requests recorded (runtime)",
            f'=COUNTIFS({ledger_a},"?*",{ledger_t},{runtime})',
            "0",
            "Ledger rows with data_origin = runtime",
        ),
        (
            "Synthetic demo rows (illustrative, excluded)",
            f'=COUNTIFS({ledger_a},"?*",{ledger_t},{synthetic})',
            "0",
            "Ledger rows with data_origin = synthetic_demo",
        ),
        (
            "Successful requests (runtime)",
            f'=COUNTIFS({ledger_t},{runtime},{ledger_d},"SUCCESS")',
            "0",
            "Ledger status = SUCCESS",
        ),
        (
            "Processing success rate (runtime)",
            "=IFERROR(B7/B5,0)",
            "0.0%",
            "Successful requests divided by recorded runtime requests",
        ),
        (
            "Human review rate (runtime)",
            f'=IFERROR(COUNTIFS({ledger_t},{runtime},{ledger_k},"Yes")/B5,0)',
            "0.0%",
            "needs_human_review = Yes divided by recorded runtime requests",
        ),
        (
            "Measured manual baseline (minutes, eligible)",
            f'=SUMIFS({ledger_m},{ledger_t},{runtime},{ledger_m},">=0",{ledger_n},">=0")',
            "0.00",
            "Only rows that have numeric baseline and human touch recorded",
        ),
        (
            "Measured human touch (minutes, eligible)",
            f'=SUMIFS({ledger_n},{ledger_t},{runtime},{ledger_m},">=0",{ledger_n},">=0")',
            "0.00",
            "Only rows that have numeric baseline and human touch recorded",
        ),
        (
            "Net human minutes saved (runtime, eligible)",
            "=B10-B11",
            "0.00",
            "May be negative; machine runtime is never subtracted",
        ),
        (
            "Net human hours saved (runtime, eligible)",
            "=B12/60",
            "0.00",
            "Minutes saved divided by 60",
        ),
        (
            "Average automation runtime (seconds, runtime rows)",
            (
                f'=IFERROR(SUMIFS({ledger_o},{ledger_t},{runtime})/'
                f'COUNTIFS({ledger_t},{runtime},{ledger_o},">=0"),0)'
            ),
            "0.00",
            "Reported separately from human labour",
        ),
        (
            "Requests flagged for review (runtime)",
            f'=COUNTIFS({ledger_t},{runtime},{ledger_k},"Yes")',
            "0",
            "needs_human_review = Yes",
        ),
        (
            "Failed requests (runtime)",
            f'=COUNTIFS({ledger_t},{runtime},{ledger_d},"FAILED")',
            "0",
            "Ledger status = FAILED",
        ),
        (
            "Eligible measurement records (runtime)",
            (
                f'=COUNTIFS({ledger_t},{runtime},{ledger_m},">=0",'
                f'{ledger_n},">=0",{ledger_a},"?*")'
            ),
            "0",
            "Both baseline and human touch are numeric",
        ),
        (
            "Excluded records (runtime)",
            "=B5-B17",
            "0",
            "Runtime rows missing baseline and/or human touch",
        ),
    ]

    start_row = 5
    for row, (label, formula, number_format, note_text) in enumerate(metrics, start_row):
        a = ws.cell(row=row, column=1, value=label)
        a.font = Font(name="Carlito", size=11, bold=True, color=COLORS["dark"])
        a.alignment = Alignment(vertical="center", wrap_text=True)
        a.border = BORDER
        b = ws.cell(row=row, column=2, value=formula)
        b.font = Font(name="Carlito", size=11, color=COLORS["dark"])
        b.alignment = Alignment(horizontal="right", vertical="center")
        b.number_format = number_format
        b.border = BORDER
        c = ws.cell(row=row, column=3, value=note_text)
        c.font = Font(name="Carlito", size=10, color=COLORS["dark"])
        c.alignment = Alignment(vertical="center", wrap_text=True)
        c.border = BORDER
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=4)
        ws.row_dimensions[row].height = 22

    _note(
        ws,
        21,
        23,
        4,
        "Important: no ROI or time-saving percentage is claimed by this template. "
        "Publish figures only from dated timed trials. Savings = baseline manual "
        "minutes minus actual human touch minutes; negative values remain visible. "
        "A request with no recorded review time is not assumed to have zero human touch.",
    )
    _set_widths(ws, [42, 22, 38, 28])
    ws.freeze_panes = "A5"
    ws.sheet_properties.tabColor = COLORS["navy"]


def _build_intake(ws: Worksheet, requests: list[dict[str, Any]]) -> None:
    _header_row(ws, 1, INTAKE_HEADERS, height=34)
    for row in range(2, MAX_DATA_ROWS + 2):
        for col in range(1, len(INTAKE_HEADERS) + 1):
            cell = ws.cell(row=row, column=col)
            cell.font = Font(name="Carlito", size=11)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
        ws.cell(row=row, column=2).number_format = "@"
        ws.cell(row=row, column=6).number_format = "0.00"

    for index, request in enumerate(requests, start=2):
        values = [
            request["request_id"],
            str(request["received_at"]),
            request["source"],
            request["subject"],
            request["message"],
            request.get("baseline_manual_minutes"),
            "NEW",
        ]
        for col, value in enumerate(values, 1):
            ws.cell(row=index, column=col, value=value)

    last = MAX_DATA_ROWS + 1
    _add_list_validation(
        ws, SOURCES, f"C2:C{last}", title="Invalid source"
    )
    _add_list_validation(
        ws, INTAKE_STATUSES, f"G2:G{last}", title="Invalid processing status"
    )
    _add_decimal_validation(
        ws,
        f"F2:F{last}",
        minimum=0,
        maximum=240,
        title="Invalid baseline",
    )
    ws.conditional_formatting.add(
        f"G2:G{last}",
        FormulaRule(
            formula=['$G2="FAILED"'],
            fill=_fill(COLORS["red"]),
        ),
    )
    ws.conditional_formatting.add(
        f"G2:G{last}",
        FormulaRule(
            formula=['$G2="PROCESSED"'],
            fill=_fill(COLORS["green"]),
        ),
    )
    ws.conditional_formatting.add(
        f"G2:G{last}",
        FormulaRule(
            formula=['$G2="DUPLICATE"'],
            fill=_fill(COLORS["grey"]),
        ),
    )
    _set_widths(ws, [16, 24, 16, 34, 64, 24, 20])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:G{last}"
    ws.sheet_properties.tabColor = "2E86AB"


def _build_ledger(ws: Worksheet, demo_records: list[dict[str, Any]]) -> None:
    _header_row(ws, 1, LEDGER_HEADERS, height=42)
    last = MAX_DATA_ROWS + 1
    for row in range(2, last + 1):
        for col in range(1, len(LEDGER_HEADERS) + 1):
            cell = ws.cell(row=row, column=col)
            cell.font = Font(name="Carlito", size=11)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
        ws.cell(row=row, column=2).number_format = "@"
        for col in (10, 13, 14, 15, 16):
            ws.cell(row=row, column=col).number_format = "0.00"

    for index, record in enumerate(demo_records, start=2):
        values = [
            record["request_id"],
            record["processed_at_utc"],
            "demo_stub",
            record["status"],
            record.get("category"),
            record.get("urgency"),
            record.get("summary"),
            _join_list(record.get("missing_fields")),
            record["suggested_team"],
            record.get("confidence"),
            _yes_no(record["needs_human_review"]),
            _join_list(record.get("review_reasons")),
            record.get("baseline_manual_minutes"),
            record.get("human_touch_minutes"),
            record.get("automation_runtime_seconds"),
            None,  # formula below
            record.get("retry_count", 0),
            record.get("workflow_run_id"),
            record.get("data_origin", "synthetic_demo"),
            "SYNTHETIC_DEMO - illustrative only; not a measured result",
        ]
        for col, value in enumerate(values, 1):
            ws.cell(row=index, column=col, value=value)
        ws.cell(
            row=index,
            column=16,
            value=f'=IF(OR(A{index}="",M{index}="",N{index}=""),"",M{index}-N{index})',
        )

    _add_list_validation(ws, PLATFORMS, f"C2:C{last}", title="Invalid platform")
    _add_list_validation(ws, STATUSES, f"D2:D{last}", title="Invalid status")
    _add_list_validation(ws, CATEGORIES, f"E2:E{last}", title="Invalid category")
    _add_list_validation(ws, URGENCIES, f"F2:F{last}", title="Invalid urgency")
    _add_list_validation(ws, TEAMS, f"I2:I{last}", title="Invalid team")
    _add_decimal_validation(
        ws, f"J2:J{last}", minimum=0, maximum=1, title="Invalid confidence"
    )
    _add_list_validation(ws, ["Yes", "No"], f"K2:K{last}", title="Invalid review flag")
    _add_decimal_validation(
        ws, f"M2:M{last}", minimum=0, maximum=240, title="Invalid baseline"
    )
    _add_decimal_validation(
        ws, f"N2:N{last}", minimum=0, maximum=1440, title="Invalid human touch"
    )
    _add_decimal_validation(
        ws, f"O2:O{last}", minimum=0, maximum=86400, title="Invalid runtime"
    )
    _add_whole_validation(ws, f"Q2:Q{last}", title="Invalid retry count")
    _add_list_validation(
        ws, ["runtime", "synthetic_demo"], f"T2:T{last}", title="Invalid data origin"
    )

    ws.conditional_formatting.add(
        f"D2:D{last}",
        FormulaRule(formula=['$D2="FAILED"'], fill=_fill(COLORS["red"])),
    )
    ws.conditional_formatting.add(
        f"D2:D{last}",
        FormulaRule(formula=['$D2="NEEDS_REVIEW"'], fill=_fill(COLORS["amber"])),
    )
    ws.conditional_formatting.add(
        f"D2:D{last}",
        FormulaRule(formula=['$D2="SUCCESS"'], fill=_fill(COLORS["green"])),
    )
    ws.conditional_formatting.add(
        f"T2:T{last}",
        FormulaRule(formula=['$T2="synthetic_demo"'], fill=_fill(COLORS["grey"])),
    )
    ws.conditional_formatting.add(
        f"P2:P{last}",
        FormulaRule(
            formula=['AND(ISNUMBER($P2),$P2<0)'],
            font=Font(name="Carlito", size=11, bold=True, color="9C0006"),
            fill=_fill(COLORS["red"]),
        ),
    )
    _set_widths(
        ws,
        [16, 24, 14, 18, 20, 12, 42, 28, 24, 12, 18, 30, 16, 16, 18, 18, 12, 22, 16, 42],
    )
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:T{last}"
    ws.sheet_properties.tabColor = "2A9D8F"


def _build_run_log(ws: Worksheet, demo_records: list[dict[str, Any]]) -> None:
    _header_row(ws, 1, RUN_LOG_HEADERS, height=34)
    last = MAX_DATA_ROWS + 1
    for row in range(2, last + 1):
        for col in range(1, len(RUN_LOG_HEADERS) + 1):
            cell = ws.cell(row=row, column=col)
            cell.font = Font(name="Carlito", size=11)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
        ws.cell(row=row, column=2).number_format = "@"
    if demo_records:
        demo_event = [
            "demo-duplicate-001",
            "2026-12-01T10:20:00Z",
            "demo-001",
            "demo_stub",
            "duplicate",
            "SYNTHETIC_DEMO existing_record",
            "synthetic_demo",
        ]
        for col, value in enumerate(demo_event, 1):
            ws.cell(row=2, column=col, value=value)
    _add_list_validation(ws, PLATFORMS, f"D2:D{last}", title="Invalid platform")
    _add_list_validation(
        ws, RUN_EVENT_TYPES, f"E2:E{last}", title="Invalid event type"
    )
    _add_list_validation(
        ws,
        ["runtime", "synthetic_demo"],
        f"G2:G{last}",
        title="Invalid data origin",
    )
    ws.conditional_formatting.add(
        f"G2:G{last}",
        FormulaRule(formula=['$G2="synthetic_demo"'], fill=_fill(COLORS["grey"])),
    )
    _set_widths(ws, [24, 24, 18, 16, 20, 42, 16])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:G{last}"
    ws.sheet_properties.tabColor = "6C757D"


def _build_baselines(ws: Worksheet) -> None:
    _header_row(ws, 1, BASELINE_HEADERS, height=38)
    last = MAX_BASELINE_ROWS + 1
    for row in range(2, last + 1):
        for col in range(1, len(BASELINE_HEADERS) + 1):
            cell = ws.cell(row=row, column=col)
            cell.font = Font(name="Carlito", size=11)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
        ws.cell(row=row, column=4).number_format = "@"
        ws.cell(row=row, column=6).number_format = "0.00"
    _add_list_validation(ws, CATEGORIES, f"B2:B{last}", title="Invalid category")
    _add_decimal_validation(
        ws, f"F2:F{last}", minimum=0, maximum=240, title="Invalid manual minutes"
    )
    _add_list_validation(
        ws, ["runtime", "synthetic_demo"], f"I2:I{last}", title="Invalid data origin"
    )
    ws.conditional_formatting.add(
        f"I2:I{last}",
        FormulaRule(formula=['$I2="synthetic_demo"'], fill=_fill(COLORS["grey"])),
    )
    _set_widths(ws, [20, 20, 46, 22, 16, 16, 28, 42, 16])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:I{last}"
    ws.sheet_properties.tabColor = "E9C46A"
    _note(
        ws,
        last + 2,
        last + 3,
        9,
        "No baselines are pre-filled. Record only stopwatch-timed manual trials "
        "for the exact same triage task. Never estimate retrospectively and never "
        "publish illustrative values as measured baselines.",
    )


def _metric_value(data: Any, key: str, default: Any = None) -> Any:
    if isinstance(data, dict):
        return data.get(key, default)
    return getattr(data, key, default)


def _build_weekly_report(
    ws: Worksheet, demo_records: list[dict[str, Any]]
) -> None:
    _header_row(ws, 1, WEEKLY_HEADERS, height=48)
    for row in range(2, MAX_WEEKLY_ROWS + 2):
        for col in range(1, len(WEEKLY_HEADERS) + 1):
            cell = ws.cell(row=row, column=col)
            cell.font = Font(name="Carlito", size=11)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
        for col in (1, 2, 3):
            ws.cell(row=row, column=col).number_format = "@"
        for col in (10, 15, 16, 17, 18):
            ws.cell(row=row, column=col).number_format = "0.00"
        ws.cell(row=row, column=10).number_format = "0.0%"

    if demo_records:
        window_start = datetime(2026, 11, 30, 0, 0, tzinfo=UTC)
        window_end = datetime(2026, 12, 7, 0, 0, tzinfo=UTC)
        metrics = aggregate_weekly(
            demo_records,
            window_start=window_start,
            window_end=window_end,
            duplicate_requests=1,
            data_origin="synthetic_demo",
        )
        record = metrics.to_dict() if hasattr(metrics, "to_dict") else metrics
        generated_at = "2026-12-07T08:00:00Z"
        values: dict[str, Any] = {
            "week_start_utc": _metric_value(
                record, "window_start_utc", "2026-11-30T00:00:00Z"
            ),
            "week_end_utc": _metric_value(
                record, "window_end_utc", "2026-12-07T00:00:00Z"
            ),
            "generated_at_utc": generated_at,
            "platform": "demo_stub",
            "data_origin": "synthetic_demo",
            "total_requests": _metric_value(record, "total_requests"),
            "processed_requests": _metric_value(record, "processed_requests"),
            "pending_requests": _metric_value(record, "pending_requests", 0),
            "successful_requests": _metric_value(record, "successful_requests"),
            "human_review_requests": _metric_value(record, "human_review_requests"),
            "duplicate_requests": _metric_value(record, "duplicate_requests", 1),
            "failed_requests": _metric_value(record, "failed_requests", 0),
            "retry_count": _metric_value(record, "retry_count", 0),
            "automation_runtime_seconds_total": _metric_value(
                record, "automation_runtime_seconds_total", 0
            ),
            "baseline_total_minutes": _metric_value(record, "baseline_total_minutes", 0),
            "human_touch_total_minutes": _metric_value(
                record, "human_touch_total_minutes", 0
            ),
            "eligible_records": _metric_value(record, "eligible_records", 0),
            "excluded_records": _metric_value(record, "excluded_records", 0),
            "notes": (
                "SYNTHETIC_DEMO - illustrative only; NOT MEASURED. "
                "Includes one synthetic duplicate event in Run_Log. "
                "Do not present as ROI."
            ),
        }
        for col, header in enumerate(WEEKLY_HEADERS, 1):
            if header in ("success_rate", "human_minutes_saved", "reconciliation_status"):
                continue
            ws.cell(row=2, column=col, value=values.get(header))
        ws.cell(
            row=2,
            column=10,
            value='=IF(OR(F2="",G2="",G2=0),"",I2/G2)',
        )
        ws.cell(
            row=2,
            column=18,
            value='=IF(OR(P2="",Q2=""),"",P2-Q2)',
        )
        ws.cell(
            row=2,
            column=21,
            value=(
                '=IF(F2="","",IF(AND(F2=G2+H2+L2,S2+T2=G2+H2),"OK","CHECK"))'
            ),
        )

    _add_list_validation(ws, PLATFORMS, f"D2:D{MAX_WEEKLY_ROWS + 1}", title="Invalid platform")
    _add_list_validation(
        ws,
        ["runtime", "synthetic_demo"],
        f"E2:E{MAX_WEEKLY_ROWS + 1}",
        title="Invalid data origin",
    )
    _set_widths(
        ws,
        [24, 24, 24, 14, 16, 14, 16, 14, 16, 14, 18, 16, 14, 12, 22, 20, 22, 20, 14, 14, 20, 48],
    )
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:V{MAX_WEEKLY_ROWS + 1}"
    ws.sheet_properties.tabColor = "E76F51"


def _build_methodology(ws: Worksheet) -> None:
    _title(ws, "METRIC DEFINITIONS & OPERATING NOTES", 3)
    _sub_header_row(ws, 3, ["Field / metric", "Definition", "How to obtain it"])
    rows = [
        (
            "incoming request",
            (
                "Fields: request_id, received_at (ISO 8601 with timezone), source "
                "(form/email/manual_test), subject, message, optional "
                "baseline_manual_minutes."
            ),
            "Validate strictly before calling an LLM; reject malformed rows visibly.",
        ),
        (
            "LLM output",
            (
                "Strict JSON proposal: category, urgency, summary, suggested_team, "
                "missing_fields, confidence. No tools, no external actions."
            ),
            "Validate JSON and closed enums; invalid output becomes NEEDS_REVIEW, "
            "never a guessed classification.",
        ),
        (
            "suggested_team",
            (
                "Deterministic team assignment: access_request -> identity_and_access; "
                "software_request -> it_service_desk; incident_report -> "
                "incident_response; information_request -> customer_support; "
                "other -> operations; any review condition -> manual_assignment."
            ),
            "The LLM suggestion is not authoritative; deterministic rules decide.",
        ),
        (
            "review_reasons",
            (
                "invalid_llm_output, llm_error, low_confidence, missing_information, "
                "prompt_injection_suspected, critical_urgency, ambiguous_category."
            ),
            "Any review reason => needs_human_review = Yes and status = NEEDS_REVIEW.",
        ),
        (
            "confidence",
            "LLM-reported indicator, NOT a calibrated probability.",
            "Review threshold is configurable (default 0.70); use as a review signal only.",
        ),
        (
            "prompt_injection_suspected",
            "Heuristic flag for instruction-like text in untrusted request fields.",
            "Subject/message are data, never instructions; detection forces human review.",
        ),
        (
            "baseline_manual_minutes",
            "Human effort to complete the same triage task without automation.",
            "Timed manual trial with a stopwatch; never guess or use model output.",
        ),
        (
            "human_touch_minutes",
            "Actual human effort to review or correct an automated result.",
            "Reviewer records measured time; leave blank when not measured. "
            "Use 0 only when verified that no human touch was needed.",
        ),
        (
            "automation_runtime_seconds",
            "Machine elapsed time for the automation run.",
            "Workflow/execution timestamps; report separately. Never subtract from "
            "human minutes saved.",
        ),
        (
            "human_minutes_saved",
            "baseline_manual_minutes minus human_touch_minutes.",
            "Formula in existing Ledger demo rows and Weekly_Report; runtime appends "
            "leave the Ledger convenience column blank while metrics use raw baseline/touch. "
            "Negative values are valid and visible.",
        ),
        (
            "eligibility for totals",
            (
                "A record is eligible only when both baseline_manual_minutes and "
                "human_touch_minutes are numeric. Records with blank/missing timing "
                "fields are excluded from confirmed totals."
            ),
            "Report eligible_records and excluded_records explicitly; never assume "
            "an unrecorded review took zero minutes.",
        ),
        (
            "processing_success_rate",
            "successful_requests divided by processed_requests.",
            "If processed_requests is zero, leave the rate blank and report zero volume.",
        ),
        (
            "human_review_rate",
            "Requests flagged for human review divided by recorded requests.",
            "Use Ledger needs_human_review = Yes.",
        ),
        (
            "duplicates, failures, retries",
            "Duplicate requests are logged in Run_Log and never create a second Ledger row.",
            "Weekly_Report counts duplicate events in Run_Log and failed/retry fields "
            "from Ledger in the same UTC window.",
        ),
        (
            "data_origin",
            "runtime = produced by a real automation/local run; synthetic_demo = illustrative.",
            "Dashboard and reporting claims use runtime rows only. Synthetic rows are "
            "clearly labelled and excluded from measured dashboard metrics.",
        ),
        (
            "privacy",
            (
                "Use synthetic data only in the public demo. Never place real customer "
                "data, API keys, OAuth tokens or credential exports in this workbook "
                "or Git repository."
            ),
            "LLM proposes classification only; deterministic rules and human review "
            "remain in control.",
        ),
    ]
    for row, values in enumerate(rows, start=4):
        for col, value in enumerate(values, 1):
            cell = ws.cell(row=row, column=col, value=value)
            cell.font = Font(name="Carlito", size=11, color=COLORS["dark"])
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
            if col == 1:
                cell.font = Font(name="Carlito", size=11, bold=True, color=COLORS["dark"])
        ws.row_dimensions[row].height = 44
    _note(
        ws,
        len(rows) + 6,
        len(rows) + 8,
        3,
        "Do not publish ROI, saving percentages or performance claims until dated "
        "timed manual baselines and runtime records exist. Machine runtime is not "
        "staff effort and is reported separately.",
    )
    _set_widths(ws, [30, 62, 62])
    ws.freeze_panes = "A4"
    ws.sheet_properties.tabColor = "457B9D"


def _build_data_dictionary(ws: Worksheet) -> None:
    headers = [
        "field",
        "location",
        "type",
        "required",
        "description",
        "allowed_values_or_format",
    ]
    _header_row(ws, 1, headers, height=32)
    rows: list[tuple[str, str, str, str, str, str]] = [
        # Intake
        ("request_id", "Intake / Ledger", "string", "yes", "Stable idempotency key", "1-100 chars; ^[A-Za-z0-9][A-Za-z0-9._:-]{0,99}$"),
        ("received_at", "Intake", "string", "yes", "When the request was received", "ISO 8601 with timezone, e.g. 2026-12-01T09:00:00Z"),
        ("source", "Intake", "string", "yes", "Intake channel", "form | email | manual_test"),
        ("subject", "Intake", "string", "yes", "Short request subject", "1-300 characters"),
        ("message", "Intake", "string", "yes", "Untrusted request body", "1-5000 characters; treated as data, never instructions"),
        ("baseline_manual_minutes", "Intake / Ledger", "number|null", "no", "Timed manual baseline for the same task", "0-240 minutes; blank if not measured"),
        ("processing_status", "Intake", "string", "yes", "Intake processing state", "NEW | PROCESSING | PROCESSED | FAILED | DUPLICATE"),
        # Ledger
        ("processed_at_utc", "Ledger", "string", "yes", "When processing completed", "ISO 8601 UTC with Z"),
        ("platform", "Ledger / Run_Log / Weekly_Report", "string", "yes", "Execution platform", "n8n | zapier | demo_stub"),
        ("status", "Ledger", "string", "yes", "Final processing state", "SUCCESS | NEEDS_REVIEW | FAILED | RETRYING"),
        ("category", "Ledger", "string|null", "yes", "Proposed category after validation", "access_request | software_request | incident_report | information_request | other; null when invalid"),
        ("urgency", "Ledger", "string|null", "yes", "Proposed urgency after validation", "low | normal | high | critical; null when invalid"),
        ("summary", "Ledger", "string|null", "yes", "Short neutral summary", "1-500 characters; null when invalid"),
        ("missing_fields", "Ledger", "string", "no", "Semicolon-separated missing information tokens", "account_identifier; application_or_software; device_or_environment; affected_service; incident_time; request_details; contact_method"),
        ("suggested_team", "Ledger", "string", "yes", "Deterministic final team assignment", "identity_and_access | it_service_desk | incident_response | customer_support | operations | manual_assignment"),
        ("confidence", "Ledger", "number|null", "yes", "LLM-reported confidence indicator (not calibrated probability)", "0-1; null when invalid"),
        ("needs_human_review", "Ledger", "string", "yes", "Review gate result", "Yes | No"),
        ("review_reasons", "Ledger", "string", "no", "Semicolon-separated review reason codes", "invalid_llm_output; llm_error; low_confidence; missing_information; prompt_injection_suspected; critical_urgency; ambiguous_category"),
        ("human_touch_minutes", "Ledger", "number|null", "no", "Actual measured reviewer time; blank means not measured", "0-1440; 0 only when verified no human touch was needed"),
        ("automation_runtime_seconds", "Ledger", "number|null", "no", "Machine runtime reported separately", ">= 0 seconds; never subtracted from human savings"),
        ("human_minutes_saved", "Ledger", "number|null", "no", "Baseline minus human touch", "Formula in existing demo rows; runtime appends may stay blank (computed by reports); blank unless both inputs present; negative allowed"),
        ("retry_count", "Ledger", "integer", "no", "Transient retries observed", "Whole number >= 0"),
        ("workflow_run_id", "Ledger", "string|null", "no", "Execution reference", "Platform execution id; no secrets"),
        ("data_origin", "Ledger / Run_Log / Baselines / Weekly_Report", "string", "yes", "Whether the row is measured runtime or illustrative", "runtime | synthetic_demo"),
        ("notes", "Ledger / Weekly_Report", "string", "no", "Safe operational notes only", "No personal data, raw message bodies or secrets"),
        # Run_Log
        ("event_id", "Run_Log", "string", "yes", "Unique run-log event identifier", "Non-empty string"),
        ("occurred_at_utc", "Run_Log", "string", "yes", "When the event happened", "ISO 8601 UTC with Z"),
        ("event_type", "Run_Log", "string", "yes", "Duplicate/error/retry event kind", "duplicate | validation_error | llm_error | retry | failure | other"),
        ("detail", "Run_Log", "string", "no", "Safe short diagnostic code", "No request body, PII or credentials"),
        # Weekly
        ("week_start_utc", "Weekly_Report", "string", "yes", "ISO week start", "Monday 00:00:00Z inclusive"),
        ("week_end_utc", "Weekly_Report", "string", "yes", "ISO week end", "Next Monday 00:00:00Z exclusive"),
        ("total_requests", "Weekly_Report", "integer", "yes", "Ledger rows in window plus duplicate events", ">= 0"),
        ("processed_requests", "Weekly_Report", "integer", "yes", "Ledger rows with final status", ">= 0"),
        ("pending_requests", "Weekly_Report", "integer", "yes", "Ledger rows still RETRYING", ">= 0"),
        ("successful_requests", "Weekly_Report", "integer", "yes", "Ledger rows with status SUCCESS", ">= 0"),
        ("success_rate", "Weekly_Report", "number|null", "no", "Successful divided by processed", "0-1 ratio; blank when denominator is zero"),
        ("human_review_requests", "Weekly_Report", "integer", "yes", "Rows flagged needs_human_review = Yes", ">= 0"),
        ("duplicate_requests", "Weekly_Report", "integer", "yes", "Duplicate events in Run_Log within window", ">= 0"),
        ("failed_requests", "Weekly_Report", "integer", "yes", "Ledger rows with status FAILED", ">= 0"),
        ("retry_count", "Weekly_Report", "integer", "yes", "Sum of Ledger retry_count in window", ">= 0"),
        ("automation_runtime_seconds_total", "Weekly_Report", "number", "yes", "Sum of non-null machine runtimes (separate)", ">= 0; never subtracted from human savings"),
        ("baseline_total_minutes", "Weekly_Report", "number", "yes", "Sum of baseline for eligible records", ">= 0"),
        ("human_touch_total_minutes", "Weekly_Report", "number", "yes", "Sum of human touch for eligible records", ">= 0"),
        ("human_minutes_saved", "Weekly_Report", "number", "yes", "Baseline total minus human touch total for eligible records", "May be negative; formula"),
        ("eligible_records", "Weekly_Report", "integer", "yes", "Records with both baseline and touch present", ">= 0"),
        ("excluded_records", "Weekly_Report", "integer", "yes", "Ledger window records missing timing data", ">= 0"),
        ("reconciliation_status", "Weekly_Report", "string", "yes", "Identity check of weekly totals", "OK | CHECK"),
        # Baselines
        ("baseline_id", "Baselines", "string", "yes", "Unique baseline trial identifier", "Non-empty string"),
        ("task_description", "Baselines", "string", "yes", "Exact manual task definition", "No personal data"),
        ("trial_date_utc", "Baselines", "string", "yes", "Date of timed manual trial", "ISO 8601 date/time with timezone"),
        ("observer_id", "Baselines", "string", "yes", "Non-personal observer/trial identifier", "No names or emails"),
        ("manual_minutes", "Baselines", "number", "yes", "Stopwatch-measured manual time", "0-240 minutes"),
        ("evidence_reference", "Baselines", "string", "no", "Reference to private timing evidence", "No personal data or secrets"),
    ]
    for row_index, row_values in enumerate(rows, start=2):
        for col, value in enumerate(row_values, 1):
            cell = ws.cell(row=row_index, column=col, value=value)
            cell.font = Font(name="Carlito", size=11, color=COLORS["dark"])
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
    _set_widths(ws, [28, 32, 16, 12, 52, 72])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:F{len(rows) + 1}"
    ws.sheet_properties.tabColor = "8D99AE"


def build_workbook() -> Path:
    requests = _read_jsonl(REQUESTS_PATH) if REQUESTS_PATH.exists() else []
    demo_records = _read_jsonl(DEMO_LEDGER_PATH) if DEMO_LEDGER_PATH.exists() else []

    wb = Workbook()
    wb.remove(wb.active)

    dashboard = wb.create_sheet("Dashboard")
    intake = wb.create_sheet("Intake")
    ledger = wb.create_sheet("Ledger")
    run_log = wb.create_sheet("Run_Log")
    baselines = wb.create_sheet("Baselines")
    weekly = wb.create_sheet("Weekly_Report")
    methodology = wb.create_sheet("Methodology")
    dictionary = wb.create_sheet("Data_Dictionary")

    _build_dashboard(dashboard)
    _build_intake(intake, requests)
    _build_ledger(ledger, demo_records)
    _build_run_log(run_log, demo_records)
    _build_baselines(baselines)
    _build_weekly_report(weekly, demo_records)
    _build_methodology(methodology)
    _build_data_dictionary(dictionary)

    wb.properties.title = "Automation Time Ledger Template"
    wb.properties.subject = "Synthetic operations-request triage and human-time measurement"
    wb.properties.creator = "Automation Time Ledger contributors"
    wb.properties.description = (
        "Synthetic demo rows are illustrative only. Measured rows use data_origin=runtime. "
        "No ROI or saving percentage is claimed."
    )
    TEMPLATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(TEMPLATE_PATH)
    return TEMPLATE_PATH


if __name__ == "__main__":
    output = build_workbook()
    print(f"Built {output.relative_to(ROOT)}")
