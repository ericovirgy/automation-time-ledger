"""Static checks for the Excel/Google Sheets template workbook.

Formula recalculation requires Excel or Google Sheets; these tests verify
structure, validations, mappings and cross-sheet references without evaluating
the workbook in a spreadsheet engine.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import openpyxl

from automation_time_ledger.metrics import aggregate_weekly

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "templates" / "automation-time-ledger-template.xlsx"
REQUESTS = ROOT / "examples" / "requests.jsonl"
DEMO_LEDGER = ROOT / "examples" / "demo_ledger.jsonl"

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
ALLOWED_FUNCTIONS = {
    "IF",
    "OR",
    "AND",
    "IFERROR",
    "COUNTIF",
    "COUNTIFS",
    "SUMIFS",
}
SHEET_NAMES = {
    "Dashboard",
    "Intake",
    "Ledger",
    "Run_Log",
    "Baselines",
    "Weekly_Report",
    "Methodology",
    "Data_Dictionary",
}


def _jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _load() -> openpyxl.Workbook:
    return openpyxl.load_workbook(WORKBOOK, data_only=False)


def test_workbook_has_required_sheets_headers_and_validations() -> None:
    wb = _load()
    assert set(wb.sheetnames) >= SHEET_NAMES
    assert [c.value for c in wb["Intake"][1][:7]] == INTAKE_HEADERS
    assert [c.value for c in wb["Ledger"][1][:20]] == LEDGER_HEADERS
    assert [c.value for c in wb["Run_Log"][1][:7]] == RUN_LOG_HEADERS
    assert [c.value for c in wb["Baselines"][1][:9]] == BASELINE_HEADERS
    assert [c.value for c in wb["Weekly_Report"][1][:22]] == WEEKLY_HEADERS

    def dv_formulas(sheet: str) -> str:
        return " | ".join(
            str(dv.formula1) for dv in wb[sheet].data_validations.dataValidation
        )

    assert "form,email,manual_test" in dv_formulas("Intake")
    assert "NEW,PROCESSING,PROCESSED,FAILED,DUPLICATE" in dv_formulas("Intake")
    assert "SUCCESS,NEEDS_REVIEW,FAILED,RETRYING" in dv_formulas("Ledger")
    assert "access_request,software_request,incident_report" in dv_formulas("Ledger")
    assert "low,normal,high,critical" in dv_formulas("Ledger")
    assert "manual_assignment" in dv_formulas("Ledger")
    assert "duplicate,validation_error,llm_error" in dv_formulas("Run_Log")
    assert "runtime,synthetic_demo" in dv_formulas("Run_Log")
    assert "runtime,synthetic_demo" in dv_formulas("Ledger")
    assert "access_request,software_request,incident_report" in dv_formulas("Baselines")
    assert "runtime,synthetic_demo" in dv_formulas("Weekly_Report")


def test_intake_and_ledger_match_synthetic_fixtures() -> None:
    wb = _load()
    requests = _jsonl(REQUESTS)
    intake = wb["Intake"]
    for index, request in enumerate(requests, start=2):
        assert intake.cell(index, 1).value == request["request_id"]
        assert intake.cell(index, 2).value == request["received_at"]
        assert intake.cell(index, 3).value == request["source"]
        assert intake.cell(index, 4).value == request["subject"]
        assert intake.cell(index, 5).value == request["message"]
        assert intake.cell(index, 7).value == "NEW"

    records = _jsonl(DEMO_LEDGER)
    ledger = wb["Ledger"]
    for index, record in enumerate(records, start=2):
        assert ledger.cell(index, 1).value == record["request_id"]
        assert ledger.cell(index, 2).value == record["processed_at_utc"]
        assert ledger.cell(index, 3).value == "demo_stub"
        assert ledger.cell(index, 4).value == record["status"]
        assert ledger.cell(index, 11).value == (
            "Yes" if record["needs_human_review"] else "No"
        )
        assert ledger.cell(index, 13).value == record.get("baseline_manual_minutes")
        assert ledger.cell(index, 14).value == record.get("human_touch_minutes")
        assert ledger.cell(index, 19).value == "synthetic_demo"
        assert "SYNTHETIC_DEMO" in ledger.cell(index, 20).value
        assert ledger.cell(index, 16).value == (
            f'=IF(OR(A{index}="",M{index}="",N{index}=""),"",M{index}-N{index})'
        )

    # The only demo run-log event must be marked synthetic so runtime reports exclude it.
    run_log = wb["Run_Log"]
    assert run_log["A2"].value == "demo-duplicate-001"
    assert run_log["G2"].value == "synthetic_demo"

    # Baselines must not be prefilled with illustrative or inferred values.
    assert all(
        wb["Baselines"].cell(row, 1).value is None
        for row in range(2, 40)
    )


def test_synthetic_weekly_row_matches_metrics_and_reconciles() -> None:
    records = _jsonl(DEMO_LEDGER)
    from datetime import UTC, datetime

    metrics = aggregate_weekly(
        records,
        window_start=datetime(2026, 11, 30, 0, 0, tzinfo=UTC),
        window_end=datetime(2026, 12, 7, 0, 0, tzinfo=UTC),
        duplicate_requests=1,
        data_origin="synthetic_demo",
    )
    data = metrics.to_dict() if hasattr(metrics, "to_dict") else metrics  # type: ignore[union-attr]
    wb = _load()
    ws = wb["Weekly_Report"]
    assert ws["E2"].value == "synthetic_demo"
    assert "SYNTHETIC_DEMO" in ws["V2"].value
    assert "NOT MEASURED" in ws["V2"].value
    assert ws["F2"].value == data["total_requests"]
    assert ws["G2"].value == data["processed_requests"]
    assert ws["H2"].value == data["pending_requests"]
    assert ws["I2"].value == data["successful_requests"]
    assert ws["K2"].value == data["human_review_requests"]
    assert ws["L2"].value == data["duplicate_requests"]
    assert ws["M2"].value == data["failed_requests"]
    assert ws["N2"].value == data["retry_count"]
    assert ws["O2"].value == data["automation_runtime_seconds_total"]
    assert ws["P2"].value == data["baseline_total_minutes"]
    assert ws["Q2"].value == data["human_touch_total_minutes"]
    assert ws["S2"].value == data["eligible_records"]
    assert ws["T2"].value == data["excluded_records"]
    assert ws["J2"].value == '=IF(OR(F2="",G2="",G2=0),"",I2/G2)'
    assert ws["R2"].value == '=IF(OR(P2="",Q2=""),"",P2-Q2)'
    assert ws["U2"].value == (
        '=IF(F2="","",IF(AND(F2=G2+H2+L2,S2+T2=G2+H2),"OK","CHECK"))'
    )
    # Identity: total = processed + pending + duplicates; eligible + excluded = ledger rows.
    assert data["total_requests"] == (
        data["processed_requests"] + data["pending_requests"] + data["duplicate_requests"]
    )
    assert data["eligible_records"] + data["excluded_records"] == (
        data["processed_requests"] + data["pending_requests"]
    )


def test_dashboard_measured_formulas_use_runtime_only_and_separate_runtime() -> None:
    wb = _load()
    ws = wb["Dashboard"]
    formulas = {
        ws.cell(row, 2).value
        for row in range(5, 19)
    }
    assert all(isinstance(value, str) and value.startswith("=") for value in formulas)
    text = "\n".join(formulas)
    assert '"runtime"' in text
    assert '"synthetic_demo"' in text
    # Human savings must come from baseline minus human touch, never machine runtime.
    assert ws["B12"].value == "=B10-B11"
    assert "O2:O" not in ws["B12"].value
    assert "runtime" in ws["A2"].value.lower()
    assert "synthetic_demo" in ws["A2"].value


def test_all_formulas_use_excel_and_google_sheets_compatible_functions() -> None:
    wb = _load()
    function_pattern = re.compile(r"([A-Z][A-Z0-9.]*)\s*\(")
    formula_count = 0
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                value = cell.value
                if not isinstance(value, str) or not value.startswith("="):
                    continue
                formula_count += 1
                assert "_xlfn" not in value
                functions = set(function_pattern.findall(value))
                assert functions <= ALLOWED_FUNCTIONS, (
                    f"{ws.title}!{cell.coordinate}: unsupported formula functions {functions}"
                )
                for sheet_ref in re.findall(r"'?([A-Za-z_][A-Za-z0-9_]*)'?!", value):
                    assert sheet_ref in wb.sheetnames, (
                        f"{ws.title}!{cell.coordinate}: unknown sheet {sheet_ref}"
                    )
    assert formula_count >= 20
