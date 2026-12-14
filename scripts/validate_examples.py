"""Validate synthetic example fixtures using the package validators."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from automation_time_ledger.examples import ExampleValidationError, validate_examples  # noqa: E402


def main() -> int:
    try:
        summary = validate_examples(ROOT)
    except ExampleValidationError as exc:
        raise SystemExit(f"Example validation failed: {exc}") from exc
    print(summary.message())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
