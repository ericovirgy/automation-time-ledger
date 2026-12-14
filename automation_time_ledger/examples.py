"""Validation of the synthetic example datasets."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .contracts import CATEGORIES, URGENCIES
from .validation import InputValidationError, validate_incoming_request

REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_EXAMPLES_DIR = Path(__file__).resolve().parent / "data" / "examples"


class ExampleValidationError(ValueError):
    """Raised when the synthetic example files are invalid or inconsistent."""


@dataclass(frozen=True)
class ExampleSummary:
    """Counts produced by example validation."""

    request_count: int
    expected_count: int

    def message(self) -> str:
        return (
            f"Validated {self.request_count} synthetic requests; "
            f"{self.expected_count} expected classifications."
        )


def _examples_dir(root: Path | None) -> Path:
    if root is not None:
        return Path(root) / "examples"
    repo_examples = REPO_ROOT / "examples"
    if (repo_examples / "requests.jsonl").is_file():
        return repo_examples
    return PACKAGE_EXAMPLES_DIR


def validate_examples(root: Path | None = None) -> ExampleSummary:
    """Validate requests.jsonl and expected-classifications.json consistency."""

    base = _examples_dir(root)
    requests_path = base / "requests.jsonl"
    expected_path = base / "expected-classifications.json"
    if not requests_path.is_file():
        raise ExampleValidationError(f"missing requests fixture: {requests_path}")
    if not expected_path.is_file():
        raise ExampleValidationError(f"missing expected classifications: {expected_path}")

    seen_ids: set[str] = set()
    try:
        request_lines = requests_path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ExampleValidationError("could not read requests fixture") from exc
    for line_number, line in enumerate(request_lines, 1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ExampleValidationError(
                f"requests line {line_number}: invalid JSON"
            ) from exc
        try:
            normalized = validate_incoming_request(raw)
        except InputValidationError as exc:
            raise ExampleValidationError(
                f"requests line {line_number}: {exc}"
            ) from exc
        request_id = normalized["request_id"]
        if request_id in seen_ids:
            raise ExampleValidationError(
                f"requests line {line_number}: duplicate request_id"
            )
        seen_ids.add(request_id)
    if not seen_ids:
        raise ExampleValidationError("requests fixture contains no requests")

    try:
        raw_expected: Any = json.loads(expected_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ExampleValidationError("expected classifications file is not valid JSON") from exc
    if not isinstance(raw_expected, dict):
        raise ExampleValidationError("expected classifications must be a JSON object")
    dataset = raw_expected.get("dataset")
    if not isinstance(dataset, str) or not dataset.strip():
        raise ExampleValidationError("expected classifications dataset must be a non-empty string")
    expected_items = raw_expected.get("expected")
    if not isinstance(expected_items, list):
        raise ExampleValidationError("expected classifications 'expected' must be a list")

    expected_ids: set[str] = set()
    for index, item in enumerate(expected_items, 1):
        if not isinstance(item, dict):
            raise ExampleValidationError(f"expected item {index}: must be an object")
        request_id = item.get("request_id")
        if not isinstance(request_id, str) or not request_id:
            raise ExampleValidationError(
                f"expected item {index}: request_id must be a non-empty string"
            )
        if request_id in expected_ids:
            raise ExampleValidationError(
                f"expected item {index}: duplicate request_id {request_id}"
            )
        expected_ids.add(request_id)
        if item.get("category") not in CATEGORIES:
            raise ExampleValidationError(f"expected {request_id}: invalid category")
        if item.get("urgency") not in URGENCIES:
            raise ExampleValidationError(f"expected {request_id}: invalid urgency")

    missing_expected = sorted(seen_ids - expected_ids)
    extra_expected = sorted(expected_ids - seen_ids)
    if missing_expected or extra_expected:
        parts = []
        if missing_expected:
            parts.append(f"missing expected IDs: {', '.join(missing_expected)}")
        if extra_expected:
            parts.append(f"unexpected expected IDs: {', '.join(extra_expected)}")
        raise ExampleValidationError("; ".join(parts))

    return ExampleSummary(request_count=len(seen_ids), expected_count=len(expected_ids))
