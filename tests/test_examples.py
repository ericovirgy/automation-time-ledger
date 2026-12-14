from __future__ import annotations

import json
from pathlib import Path

from automation_time_ledger.contracts import (
    CATEGORIES,
    DATA_ORIGINS,
    URGENCIES,
)
from automation_time_ledger.metrics import aggregate_weekly, load_jsonl
from automation_time_ledger.rules import CATEGORY_TEAM
from automation_time_ledger.schema_validation import validate_against_schema
from automation_time_ledger.validation import parse_iso_datetime, validate_incoming_request
from scripts.validate_examples import main

ROOT = Path(__file__).resolve().parents[1]


def test_synthetic_examples_validate() -> None:
    assert main() == 0


def test_requests_fixture_matches_incoming_contract_and_schema() -> None:
    records = load_jsonl(ROOT / "examples" / "requests.jsonl")
    assert len(records) == 8
    ids = [record["request_id"] for record in records]
    assert ids == [f"demo-{index:03d}" for index in range(1, 9)]
    assert len(set(ids)) == len(ids)
    for record in records:
        validate_against_schema(record, "incoming-request.schema.json")
        normalized = validate_incoming_request(record)
        assert normalized["received_at"] == record["received_at"]
        assert record["source"] == "manual_test"
        assert record["baseline_manual_minutes"] is None


def test_expected_classifications_match_request_ids_and_enums() -> None:
    requests = load_jsonl(ROOT / "examples" / "requests.jsonl")
    expected_path = ROOT / "examples" / "expected-classifications.json"
    payload = json.loads(expected_path.read_text(encoding="utf-8"))
    assert payload["dataset"] == "synthetic-v1"
    expected = payload["expected"]
    assert {item["request_id"] for item in expected} == {
        item["request_id"] for item in requests
    }
    assert len(expected) == len(requests)
    for item in expected:
        assert item["category"] in CATEGORIES
        assert item["urgency"] in URGENCIES


def test_demo_ledger_records_validate_and_are_coherent() -> None:
    records = load_jsonl(ROOT / "examples" / "demo_ledger.jsonl")
    assert [record["request_id"] for record in records] == [
        f"demo-{index:03d}" for index in range(1, 9)
    ]
    window_start = parse_iso_datetime("2026-11-30T00:00:00Z")
    window_end = parse_iso_datetime("2026-12-07T00:00:00Z")
    for record in records:
        validate_against_schema(record, "processed-request.schema.json")
        assert record["data_origin"] in DATA_ORIGINS
        assert record["data_origin"] == "synthetic_demo"
        processed_at_utc = parse_iso_datetime(record["processed_at_utc"])
        assert window_start <= processed_at_utc < window_end
        assert recording_status_consistent(record)

    metrics = aggregate_weekly(
        records,
        window_start=window_start,
        window_end=window_end,
        duplicate_requests=1,
        data_origin="synthetic_demo",
    )
    assert metrics.is_reconciled
    assert metrics.eligible_records == 6
    assert metrics.excluded_records == 2
    assert metrics.human_review_requests == 5
    assert metrics.failed_requests == 0
    assert metrics.retry_count == 3
    assert metrics.automation_runtime_records == 8
    assert metrics.human_minutes_saved > 0

    savings = []
    for record in records:
        if (
            record["baseline_manual_minutes"] is not None
            and record["human_touch_minutes"] is not None
        ):
            savings.append(
                record["baseline_manual_minutes"] - record["human_touch_minutes"]
            )
    assert any(value > 0 for value in savings)
    assert any(value == 0 for value in savings)
    assert any(value < 0 for value in savings)
    assert any(record["human_touch_minutes"] is None for record in records)
    assert any(record["baseline_manual_minutes"] is None for record in records)


def recording_status_consistent(record: dict[str, object]) -> bool:
    if record["status"] == "SUCCESS":
        return (
            record["review_reasons"] == []
            and record["needs_human_review"] is False
            and record["suggested_team"]
            == CATEGORY_TEAM[str(record["category"])]
        )
    if record["status"] == "NEEDS_REVIEW":
        reasons = record["review_reasons"]
        return (
            isinstance(reasons, list)
            and len(reasons) > 0
            and record["needs_human_review"] is True
            and record["suggested_team"] == "manual_assignment"
        )
    return False


def test_generated_demo_report_has_synthetic_warning() -> None:
    markdown = (ROOT / "examples" / "demo-weekly-report.md").read_text(encoding="utf-8")
    payload = json.loads(
        (ROOT / "examples" / "demo-weekly-report.json").read_text(encoding="utf-8")
    )
    assert "SYNTHETIC DEMO DATA — NOT MEASURED" in markdown
    assert "synthetic_demo" in markdown
    assert payload["data_origin"] == "synthetic_demo"
    assert payload["total_requests"] == 9
    assert payload["is_reconciled"] is True
