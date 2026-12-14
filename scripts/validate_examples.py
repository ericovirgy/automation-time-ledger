"""Validate the synthetic JSONL request fixtures using the standard library."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "examples" / "requests.jsonl"
REQUIRED = {"request_id", "submitted_at_utc", "channel", "subject", "message"}
ALLOWED_CHANNELS = {"form", "email", "manual_test"}


def main() -> int:
    seen: set[str] = set()
    count = 0
    for line_number, line in enumerate(DATASET.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"Line {line_number}: invalid JSON: {exc}") from exc
        missing = REQUIRED - record.keys()
        if missing:
            raise SystemExit(f"Line {line_number}: missing fields: {sorted(missing)}")
        request_id = record["request_id"]
        if not isinstance(request_id, str) or not request_id.strip():
            raise SystemExit(f"Line {line_number}: request_id must be a non-empty string")
        if request_id in seen:
            raise SystemExit(f"Line {line_number}: duplicate request_id: {request_id}")
        seen.add(request_id)
        if record["channel"] not in ALLOWED_CHANNELS:
            raise SystemExit(f"Line {line_number}: unsupported channel: {record['channel']}")
        if not record["subject"].strip() or not record["message"].strip():
            raise SystemExit(f"Line {line_number}: subject and message must not be empty")
        try:
            parsed = datetime.fromisoformat(record["submitted_at_utc"].replace("Z", "+00:00"))
        except (TypeError, ValueError) as exc:
            raise SystemExit(f"Line {line_number}: submitted_at_utc must be ISO-8601") from exc
        if parsed.tzinfo is None:
            raise SystemExit(f"Line {line_number}: submitted_at_utc must include a timezone")
        baseline = record.get("baseline_manual_minutes")
        if baseline is not None and (not isinstance(baseline, (int, float)) or baseline < 0):
            raise SystemExit(f"Line {line_number}: baseline_manual_minutes must be null or >= 0")
        count += 1
    print(f"Validated {count} synthetic requests; {len(seen)} unique request IDs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
