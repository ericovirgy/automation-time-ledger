"""Checks that packaged data stays in sync with public schemas and fixtures."""

from __future__ import annotations

from pathlib import Path

from automation_time_ledger import cli
from automation_time_ledger.cli import main
from automation_time_ledger.examples import PACKAGE_EXAMPLES_DIR

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DATA = ROOT / "automation_time_ledger" / "data"


def test_packaged_schemas_match_public_schemas() -> None:
    root_schemas = sorted((ROOT / "schemas").glob("*.json"))
    assert root_schemas
    for root_schema in root_schemas:
        packaged = PACKAGE_DATA / "schemas" / root_schema.name
        assert packaged.is_file(), f"missing packaged schema {root_schema.name}"
        assert packaged.read_bytes() == root_schema.read_bytes(), (
            f"packaged schema out of sync: {root_schema.name}"
        )


def test_packaged_examples_match_public_examples() -> None:
    for name in ("requests.jsonl", "expected-classifications.json", "demo_ledger.jsonl"):
        source = ROOT / "examples" / name
        packaged = PACKAGE_EXAMPLES_DIR / name
        assert source.is_file()
        assert packaged.is_file(), f"missing packaged example {name}"
        assert packaged.read_bytes() == source.read_bytes(), (
            f"packaged example out of sync: {name}"
        )


def test_cli_demo_report_defaults_resolve_when_not_in_repository(
    tmp_path: Path, monkeypatch: object
) -> None:
    # Simulate an installed wheel with no repository examples/ next to the package.
    monkeypatch.chdir(tmp_path)  # type: ignore[attr-defined]
    monkeypatch.setattr(cli, "REPO_ROOT", tmp_path / "missing-repo")  # type: ignore[attr-defined]
    output = tmp_path / "report.md"
    assert main(["generate-demo-report", "--output", str(output)]) == 0
    assert output.is_file()
    assert "SYNTHETIC DEMO DATA — NOT MEASURED" in output.read_text(encoding="utf-8")
