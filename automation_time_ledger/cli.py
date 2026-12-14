"""Command-line interface for the Automation Time Ledger."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from .demo import (
    DEMO_WINDOW_END,
    DEMO_WINDOW_START,
    generate_demo_report,
)
from .examples import (
    PACKAGE_EXAMPLES_DIR,
    REPO_ROOT,
    ExampleValidationError,
    validate_examples,
)


def _default_demo_ledger() -> Path:
    repo_candidate = REPO_ROOT / "examples" / "demo_ledger.jsonl"
    if repo_candidate.is_file():
        return repo_candidate
    return PACKAGE_EXAMPLES_DIR / "demo_ledger.jsonl"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="automation-time-ledger",
        description="Validate fixtures and build weekly time-savings reports offline.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser(
        "validate-examples",
        help="Validate synthetic request fixtures and expected classifications.",
    )
    validate_parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Repository root containing examples/ (defaults to package repository).",
    )

    report_parser = subparsers.add_parser(
        "generate-demo-report",
        help="Generate a weekly report from a processed-record JSONL ledger.",
    )
    report_parser.add_argument(
        "--ledger",
        type=Path,
        default=None,
        help="Input processed-record JSONL ledger (defaults to repository or packaged demo ledger).",
    )
    report_parser.add_argument(
        "--output",
        type=Path,
        default=Path("examples/demo-weekly-report.md"),
        help="Output Markdown report path.",
    )
    report_parser.add_argument(
        "--json-output",
        type=Path,
        default=None,
        help="Optional JSON metrics path (defaults to sibling .json of --output).",
    )
    report_parser.add_argument(
        "--window-start",
        default=DEMO_WINDOW_START,
        help="Inclusive window start as ISO 8601 timestamp with timezone.",
    )
    report_parser.add_argument(
        "--window-end",
        default=DEMO_WINDOW_END,
        help="Exclusive window end as ISO 8601 timestamp with timezone.",
    )
    report_parser.add_argument(
        "--duplicates",
        type=int,
        default=1,
        help="Number of duplicate requests observed but not stored as records.",
    )
    report_parser.add_argument(
        "--title",
        default="Synthetic Demo Weekly Report",
        help="Report title.",
    )
    report_parser.add_argument(
        "--data-origin",
        default="synthetic_demo",
        help="Data origin label (runtime or synthetic_demo).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "validate-examples":
            summary = validate_examples(args.root)
            print(summary.message())
            return 0
        if args.command == "generate-demo-report":
            json_output = args.json_output
            if json_output is None:
                json_output = args.output.with_suffix(".json")
            ledger_path = args.ledger if args.ledger is not None else _default_demo_ledger()
            metrics = generate_demo_report(
                ledger_path=ledger_path,
                output_markdown=args.output,
                output_json=json_output,
                window_start=args.window_start,
                window_end=args.window_end,
                duplicate_requests=args.duplicates,
                title=args.title,
                data_origin=args.data_origin,
            )
            print(
                f"Wrote {args.output} and {json_output} "
                f"(total_requests={metrics.total_requests}, "
                f"reconciled={metrics.is_reconciled})"
            )
            return 0
    except (ExampleValidationError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 1
