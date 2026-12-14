from __future__ import annotations

import json
from pathlib import Path

from automation_time_ledger.cli import main

ROOT = Path(__file__).resolve().parents[1]


def test_cli_validate_examples(capsys: object) -> None:
    assert main(["validate-examples"]) == 0
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert "Validated 8 synthetic requests" in captured.out


def test_cli_generate_demo_report_writes_markdown_and_json(tmp_path: Path) -> None:
    output = tmp_path / "report.md"
    exit_code = main(
        [
            "generate-demo-report",
            "--ledger",
            str(ROOT / "examples" / "demo_ledger.jsonl"),
            "--output",
            str(output),
            "--window-start",
            "2026-11-30T00:00:00Z",
            "--window-end",
            "2026-12-07T00:00:00Z",
            "--duplicates",
            "1",
        ]
    )
    assert exit_code == 0
    json_output = output.with_suffix(".json")
    assert output.is_file()
    assert json_output.is_file()
    markdown = output.read_text(encoding="utf-8")
    payload = json.loads(json_output.read_text(encoding="utf-8"))
    assert "SYNTHETIC DEMO DATA — NOT MEASURED" in markdown
    assert "`human_minutes_saved`: 21.00" in markdown
    assert payload["data_origin"] == "synthetic_demo"
    assert payload["total_requests"] == 9
    assert payload["duplicate_requests"] == 1
    assert payload["is_reconciled"] is True


def test_cli_generate_demo_report_errors_return_nonzero(
    tmp_path: Path, capsys: object
) -> None:
    output = tmp_path / "report.md"
    exit_code = main(
        [
            "generate-demo-report",
            "--ledger",
            str(ROOT / "examples" / "demo_ledger.jsonl"),
            "--output",
            str(output),
            "--window-start",
            "2026-11-30T00:00:00",
            "--window-end",
            "2026-12-07T00:00:00Z",
        ]
    )
    assert exit_code == 1
    assert not output.exists()
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert "error:" in captured.err
