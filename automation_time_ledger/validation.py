"""Validation and normalization of incoming request payloads.

The JSON schema is the public contract, but this module adds stricter checks
that JSON Schema cannot express cleanly on its own: booleans are not numbers,
non-finite floats are rejected, control characters are rejected, whitespace-only
strings are rejected and timestamps must carry an explicit timezone.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from .contracts import SOURCES

REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,99}")
REQUIRED_FIELDS = ("request_id", "received_at", "source", "subject", "message")
ALLOWED_FIELDS = frozenset((*REQUIRED_FIELDS, "baseline_manual_minutes"))


class InputValidationError(ValueError):
    """Raised when an incoming request does not satisfy the input contract."""


def is_finite_number(value: object) -> bool:
    """Return True for finite int/float values, excluding bool."""

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def has_control_characters(value: str) -> bool:
    """Return True when a string contains NUL or C0 controls other than \\n\\r\\t."""

    return any(ord(char) < 0x20 and char not in "\n\r\t" for char in value)


def parse_iso_datetime(value: str) -> datetime:
    """Parse an ISO 8601 timestamp that must include an explicit timezone.

    Accepts ``Z`` and numeric UTC offsets. Naive timestamps are rejected.
    """

    if not isinstance(value, str):
        raise ValueError("timestamp must be a string")
    if not value or value != value.strip():
        raise ValueError("timestamp must not be empty or have surrounding whitespace")
    if has_control_characters(value):
        raise ValueError("timestamp contains disallowed control characters")
    if "T" not in value and "t" not in value:
        raise ValueError("invalid ISO 8601 timestamp")
    candidate = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError as exc:
        raise ValueError("invalid ISO 8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include a timezone")
    return parsed


def format_utc(value: datetime) -> str:
    """Format an aware datetime as a canonical UTC string ending in ``Z``."""

    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("datetime must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _validate_text(value: object, field: str, *, max_length: int) -> str:
    if not isinstance(value, str):
        raise InputValidationError(f"{field} must be a string")
    if not value or not value.strip():
        raise InputValidationError(f"{field} must not be empty or whitespace-only")
    if len(value) > max_length:
        raise InputValidationError(f"{field} exceeds maximum length of {max_length}")
    if has_control_characters(value):
        raise InputValidationError(f"{field} contains disallowed control characters")
    return value


def validate_incoming_request(raw_request: object) -> dict[str, Any]:
    """Validate and normalize an incoming request.

    Returns a new dictionary with only contract fields and ``received_at``
    normalized to canonical UTC. Error messages name fields but never echo
    request content.
    """

    if not isinstance(raw_request, Mapping):
        raise InputValidationError("request must be a JSON object")
    keys = set(raw_request.keys())
    unknown = sorted(str(key) for key in keys - ALLOWED_FIELDS)
    if unknown:
        raise InputValidationError(f"unexpected fields: {', '.join(unknown)}")
    missing = [field for field in REQUIRED_FIELDS if field not in keys]
    if missing:
        raise InputValidationError(f"missing required fields: {', '.join(missing)}")

    request_id = raw_request["request_id"]
    if not isinstance(request_id, str) or not REQUEST_ID_PATTERN.fullmatch(request_id):
        raise InputValidationError(
            "request_id must match ^[A-Za-z0-9][A-Za-z0-9._:-]{0,99}$"
        )

    received_at_raw = raw_request["received_at"]
    if not isinstance(received_at_raw, str):
        raise InputValidationError("received_at must be a string")
    try:
        received_at_dt = parse_iso_datetime(received_at_raw)
    except ValueError as exc:
        raise InputValidationError(f"received_at {exc}") from exc
    received_at = format_utc(received_at_dt)

    source = raw_request["source"]
    if not isinstance(source, str) or source not in SOURCES:
        raise InputValidationError(f"source must be one of: {', '.join(SOURCES)}")

    subject = _validate_text(raw_request["subject"], "subject", max_length=300)
    message = _validate_text(raw_request["message"], "message", max_length=5000)

    baseline = raw_request.get("baseline_manual_minutes")
    if baseline is not None:
        if not is_finite_number(baseline):
            raise InputValidationError("baseline_manual_minutes must be a finite number or null")
        if baseline < 0 or baseline > 240:
            raise InputValidationError("baseline_manual_minutes must be between 0 and 240")

    return {
        "request_id": request_id,
        "received_at": received_at,
        "source": source,
        "subject": subject,
        "message": message,
        "baseline_manual_minutes": baseline,
    }
