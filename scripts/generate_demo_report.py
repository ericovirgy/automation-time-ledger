"""Generate the synthetic demo weekly reports from the demo ledger."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from automation_time_ledger.demo import (  # noqa: E402
    DEMO_WINDOW_END,
    DEMO_WINDOW_START,
    generate_demo_report,
)


def main() -> int:
    try:
        metrics = generate_demo_report(
            ledger_path=ROOT / "examples" / "demo_ledger.jsonl",
            output_markdown=ROOT / "examples" / "demo-weekly-report.md",
            output_json=ROOT / "examples" / "demo-weekly-report.json",
            window_start=DEMO_WINDOW_START,
            window_end=DEMO_WINDOW_END,
            duplicate_requests=1,
            title="Synthetic Demo Weekly Report",
            data_origin="synthetic_demo",
        )
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Demo report generation failed: {exc}") from exc
    print(
        f"Generated demo report for {metrics.total_requests} requests "
        f"(human_minutes_saved={metrics.human_minutes_saved:.2f}, "
        f"reconciled={metrics.is_reconciled})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
