"""Static qualification of the workbook and independent Python reconciliation.

No spreadsheet calculation engine (LibreOffice, Gnumeric, formulas/pycel, etc.)
is assumed. The script checks formula structure and raw workbook values against
the independent Python metrics implementation, and records explicitly when
formula recalculation could not be executed.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from automation_time_ledger.metrics import aggregate_weekly, load_jsonl  # noqa: E402
from automation_time_ledger.validation import parse_iso_datetime  # noqa: E402

WORKBOOK = ROOT / "templates" / "automation-time-ledger-template.xlsx"
DEMO_LEDGER = ROOT / "examples" / "demo_ledger.jsonl"
DEMO_REPORT_MD = ROOT / "examples" / "demo-weekly-report.md"
OUTPUT = ROOT / "docs" / "evidence" / "workbook-qualification-2026-12-14.json"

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
ALLOWED_FORMULA_FUNCTIONS = {
    "IF",
    "OR",
    "AND",
    "IFERROR",
    "COUNTIF",
    "COUNTIFS",
    "SUMIFS",
}
CALCULATION_ENGINES = ["libreoffice", "soffice", "localc", "ssconvert", "gnumeric"]


def main() -> int:
    checks: list[dict[str, Any]] = []

    def check(name: str, passed: bool, evidence: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "evidence": evidence})

    wb = openpyxl.load_workbook(WORKBOOK, data_only=False)
    records = load_jsonl(DEMO_LEDGER)
    window_start = parse_iso_datetime("2026-11-30T00:00:00Z")
    window_end = parse_iso_datetime("2026-12-07T00:00:00Z")
    metrics = aggregate_weekly(
        records,
        window_start=window_start,
        window_end=window_end,
        duplicate_requests=1,
        data_origin="synthetic_demo",
    )
    metric_dict = metrics.to_dict()

    required_sheets = {
        "Dashboard",
        "Intake",
        "Ledger",
        "Run_Log",
        "Baselines",
        "Weekly_Report",
        "Methodology",
        "Data_Dictionary",
    }
    check(
        "required_sheets_present",
        required_sheets <= set(wb.sheetnames),
        f"sheets={wb.sheetnames}",
    )

    expected_headers = {
        "Intake": INTAKE_HEADERS,
        "Ledger": LEDGER_HEADERS,
        "Run_Log": RUN_LOG_HEADERS,
        "Baselines": BASELINE_HEADERS,
        "Weekly_Report": WEEKLY_HEADERS,
    }
    for sheet, headers in expected_headers.items():
        actual = [c.value for c in wb[sheet][1][: len(headers)]]
        check(
            f"{sheet.lower()}_headers_exact",
            actual == headers,
            f"header_count={len(actual)} expected_count={len(headers)}",
        )

    # Formula syntax and compatibility.
    formula_pattern = re.compile(r"([A-Z][A-Z0-9.]*)\s*\(")
    formula_count = 0
    unsupported_functions: set[str] = set()
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                value = cell.value
                if not isinstance(value, str) or not value.startswith("="):
                    continue
                formula_count += 1
                functions = set(formula_pattern.findall(value))
                unsupported_functions |= functions - ALLOWED_FORMULA_FUNCTIONS
                if "_xlfn" in value:
                    unsupported_functions.add("_xlfn")
    check(
        "formulas_use_supported_excel_sheets_functions",
        not unsupported_functions and formula_count >= 20,
        f"formula_count={formula_count} unsupported={sorted(unsupported_functions)}",
    )

    # Ledger row formula: blank-preserving and not clamped at zero.
    ledger = wb["Ledger"]
    p_formulas = [
        ledger.cell(row, 16).value
        for row in range(2, 2 + len(records))
    ]
    p_formula_ok = all(
        isinstance(f, str)
        and f == f'=IF(OR(A{idx}="",M{idx}="",N{idx}=""),"",M{idx}-N{idx})'
        and "MAX(" not in f.upper()
        for idx, f in enumerate(p_formulas, start=2)
    )
    check(
        "ledger_demo_savings_formulas_preserve_blanks_and_negatives",
        p_formula_ok,
        f"formulas_checked={len(p_formulas)} example={p_formulas[0] if p_formulas else None}",
    )

    # Unmeasured touch/baseline remain blank in the demo rows.
    blank_touch_rows = [
        idx
        for idx, record in enumerate(records, start=2)
        if record.get("human_touch_minutes") is None
    ]
    blank_baseline_rows = [
        idx
        for idx, record in enumerate(records, start=2)
        if record.get("baseline_manual_minutes") is None
    ]
    check(
        "unmeasured_timing_values_remain_blank_not_zero",
        bool(blank_touch_rows)
        and bool(blank_baseline_rows)
        and all(ledger.cell(r, 14).value is None for r in blank_touch_rows)
        and all(ledger.cell(r, 13).value is None for r in blank_baseline_rows),
        f"blank_touch_rows={blank_touch_rows} blank_baseline_rows={blank_baseline_rows}",
    )

    # Negative savings is present and visible in synthetic demo records.
    negative_records = [
        r
        for r in records
        if r.get("baseline_manual_minutes") is not None
        and r.get("human_touch_minutes") is not None
        and r["baseline_manual_minutes"] - r["human_touch_minutes"] < 0
    ]
    check(
        "negative_savings_record_present_and_not_clamped",
        bool(negative_records) and p_formula_ok,
        (
            f"negative_records={len(negative_records)} "
            f"aggregate_saved={metrics.human_minutes_saved:.2f} "
            "formula_has_no_max_clamp=" + str(p_formula_ok)
        ),
    )

    # Dashboard formulas: measured metrics filter runtime; synthetic rows counted separately.
    dash = wb["Dashboard"]
    expected_dashboard = {
        "B5": '=COUNTIFS(Ledger!A2:A1001,"?*",Ledger!T2:T1001,"runtime")',
        "B6": '=COUNTIFS(Ledger!A2:A1001,"?*",Ledger!T2:T1001,"synthetic_demo")',
        "B7": '=COUNTIFS(Ledger!T2:T1001,"runtime",Ledger!D2:D1001,"SUCCESS")',
        "B8": "=IFERROR(B7/B5,0)",
        "B9": '=IFERROR(COUNTIFS(Ledger!T2:T1001,"runtime",Ledger!K2:K1001,"Yes")/B5,0)',
        "B10": (
            '=SUMIFS(Ledger!M2:M1001,Ledger!T2:T1001,"runtime",'
            'Ledger!M2:M1001,">=0",Ledger!N2:N1001,">=0")'
        ),
        "B11": (
            '=SUMIFS(Ledger!N2:N1001,Ledger!T2:T1001,"runtime",'
            'Ledger!M2:M1001,">=0",Ledger!N2:N1001,">=0")'
        ),
        "B12": "=B10-B11",
        "B13": "=B12/60",
        "B14": (
            '=IFERROR(SUMIFS(Ledger!O2:O1001,Ledger!T2:T1001,"runtime")/'
            'COUNTIFS(Ledger!T2:T1001,"runtime",Ledger!O2:O1001,">=0"),0)'
        ),
        "B15": '=COUNTIFS(Ledger!T2:T1001,"runtime",Ledger!K2:K1001,"Yes")',
        "B16": '=COUNTIFS(Ledger!T2:T1001,"runtime",Ledger!D2:D1001,"FAILED")',
        "B17": (
            '=COUNTIFS(Ledger!T2:T1001,"runtime",Ledger!M2:M1001,">=0",'
            'Ledger!N2:N1001,">=0",Ledger!A2:A1001,"?*")'
        ),
        "B18": "=B5-B17",
    }
    dashboard_mismatch = {
        cell: dash[cell].value
        for cell, expected in expected_dashboard.items()
        if dash[cell].value != expected
    }
    check(
        "dashboard_formulas_runtime_only_and_runtime_separate",
        not dashboard_mismatch,
        f"mismatch={dashboard_mismatch}",
    )
    check(
        "dashboard_notes_warn_about_synthetic_exclusion_and_runtime",
        isinstance(dash["A2"].value, str)
        and "runtime" in dash["A2"].value.lower()
        and "synthetic_demo" in dash["A2"].value
        and "never subtracted" in dash["A2"].value,
        f"note_present={dash['A2'].value is not None}",
    )

    # Dashboard eligible formula cannot count a runtime row with missing baseline/touch:
    # SUMIFS/COUNTIFS require both numeric M and N (>=0 criteria ignore blanks/text).
    check(
        "dashboard_eligible_and_savings_require_both_timings",
        "M2:M1001,\">=0\",Ledger!N2:N1001,\">=0\"" in str(dash["B17"].value)
        and dash["B12"].value == "=B10-B11"
        and "O2:O1001" not in str(dash["B12"].value),
        "eligible_requires_M_and_N_nonnegative; savings_formula_no_runtime",
    )

    # Weekly_Report synthetic demo row matches Python aggregation for raw inputs.
    weekly = wb["Weekly_Report"]
    raw_mapping = {
        "F": "total_requests",
        "G": "processed_requests",
        "H": "pending_requests",
        "I": "successful_requests",
        "K": "human_review_requests",
        "L": "duplicate_requests",
        "M": "failed_requests",
        "N": "retry_count",
        "O": "automation_runtime_seconds_total",
        "P": "baseline_total_minutes",
        "Q": "human_touch_total_minutes",
        "S": "eligible_records",
        "T": "excluded_records",
    }
    mismatches: dict[str, dict[str, Any]] = {}
    for column, key in raw_mapping.items():
        actual = weekly[f"{column}2"].value
        expected = metric_dict[key]
        if isinstance(expected, float):
            equal = isinstance(actual, (int, float)) and abs(float(actual) - expected) < 1e-9
        else:
            equal = actual == expected
        if not equal:
            mismatches[f"{column}2"] = {"actual": actual, "expected": expected}
    check(
        "weekly_demo_raw_values_match_python_metrics",
        not mismatches,
        f"mismatch={mismatches}",
    )
    check(
        "weekly_formulas_blank_preserving_and_reconciled",
        weekly["J2"].value == '=IF(OR(F2="",G2="",G2=0),"",I2/G2)'
        and weekly["R2"].value == '=IF(OR(P2="",Q2=""),"",P2-Q2)'
        and weekly["U2"].value
        == '=IF(F2="","",IF(AND(F2=G2+H2+L2,S2+T2=G2+H2),"OK","CHECK"))'
        and "MAX(" not in str(weekly["R2"].value).upper(),
        f"J2={weekly['J2'].value} R2={weekly['R2'].value} U2={weekly['U2'].value}",
    )
    check(
        "weekly_synthetic_example_is_clearly_labelled",
        weekly["E2"].value == "synthetic_demo"
        and isinstance(weekly["V2"].value, str)
        and "SYNTHETIC_DEMO" in weekly["V2"].value
        and "NOT MEASURED" in weekly["V2"].value,
        f"E2={weekly['E2'].value} notes_marked={isinstance(weekly['V2'].value, str) and 'NOT MEASURED' in weekly['V2'].value}",
    )

    # Run_Log data origin and demo event labeling.
    run_log = wb["Run_Log"]
    check(
        "run_log_demo_event_marked_synthetic",
        run_log["A2"].value == "demo-duplicate-001"
        and run_log["G2"].value == "synthetic_demo",
        f"A2={run_log['A2'].value} G2={run_log['G2'].value}",
    )
    run_log_dvs = " | ".join(
        str(dv.formula1) for dv in run_log.data_validations.dataValidation
    )
    check(
        "run_log_has_data_origin_validation",
        "runtime,synthetic_demo" in run_log_dvs,
        f"validations_present={'runtime,synthetic_demo' in run_log_dvs}",
    )

    # Baselines not prefilled with estimates.
    baselines = wb["Baselines"]
    check(
        "baselines_no_prefilled_values",
        all(baselines.cell(row, 1).value is None for row in range(2, 52)),
        "rows_2_to_51_empty_in_baseline_id",
    )

    # All Ledger demo rows labelled synthetic.
    ledger_origins = [ledger.cell(row, 19).value for row in range(2, 2 + len(records))]
    check(
        "all_demo_ledger_rows_labeled_synthetic",
        bool(ledger_origins) and all(v == "synthetic_demo" for v in ledger_origins),
        f"rows={len(ledger_origins)} unique_origins={sorted(set(ledger_origins))}",
    )

    # Synthetic report warning.
    report_text = DEMO_REPORT_MD.read_text(encoding="utf-8")
    check(
        "demo_report_marks_synthetic_not_measured",
        "SYNTHETIC DEMO DATA — NOT MEASURED" in report_text
        and "`human_minutes_saved`: 21.00" in report_text,
        "report contains synthetic warning and 21.00 synthetic figure",
    )

    # Calculation engine discovery (metadata only; never a pass/fail gate).
    # This script does not drive spreadsheet recalculation even if an engine is
    # installed; recalculation must be executed/reviewed explicitly in Excel or
    # Google Sheets (or a dedicated engine runner).
    engine_found = {name: shutil.which(name) for name in CALCULATION_ENGINES}
    available_engines = {k: v for k, v in engine_found.items() if v}
    recalculation_status = "NOT TESTED"

    passed = all(item["passed"] for item in checks)
    report = {
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "workbook": "templates/automation-time-ledger-template.xlsx",
        "data_origin": "synthetic_demo",
        "mode": "static_checks_plus_independent_python_reconciliation",
        "formula_recalculation": recalculation_status,
        "calculation_engines_available": sorted(available_engines),
        "overall_status": "VERIFIED_STATIC_RECALCULATION_NOT_TESTED" if passed else "FAILED",
        "checks": checks,
        "python_metrics": metric_dict,
        "workbook_raw_metrics": {
            column: weekly[f"{column}2"].value for column in raw_mapping
        },
        "limitations": [
            "No spreadsheet calculation engine is installed; formulas were checked statically, not recalculated.",
            "The 21.00 minute value is synthetic demo data, not a measured benchmark or ROI claim.",
            "Runtime-appended Ledger rows leave the convenience human_minutes_saved formula blank; Dashboard and Weekly_Report use raw baseline/touch columns.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    print(
        f"workbook qualification: {report['overall_status']} "
        f"({sum(c['passed'] for c in checks)}/{len(checks)} checks); "
        f"formula_recalculation={recalculation_status}"
    )
    print(f"wrote {OUTPUT.relative_to(ROOT)}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
