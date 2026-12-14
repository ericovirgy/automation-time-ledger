from __future__ import annotations

import math
from typing import Any

import pytest

from automation_time_ledger.validation import (
    InputValidationError,
    format_utc,
    parse_iso_datetime,
    validate_incoming_request,
)


def valid_request(**overrides: Any) -> dict[str, Any]:
    request: dict[str, Any] = {
        "request_id": "req-001",
        "received_at": "2026-12-01T09:00:00Z",
        "source": "form",
        "subject": "Need help",
        "message": "Please contact me about my request.",
        "baseline_manual_minutes": None,
    }
    request.update(overrides)
    return request


def test_valid_request_is_normalized() -> None:
    result = validate_incoming_request(valid_request())
    assert result == valid_request()


def test_valid_request_without_optional_baseline_gets_none() -> None:
    request = valid_request()
    del request["baseline_manual_minutes"]
    result = validate_incoming_request(request)
    assert result["baseline_manual_minutes"] is None


@pytest.mark.parametrize("source", ["form", "email", "manual_test"])
def test_sources_accept_allowed_values(source: str) -> None:
    assert validate_incoming_request(valid_request(source=source))["source"] == source


@pytest.mark.parametrize(
    "field",
    ["request_id", "received_at", "source", "subject", "message"],
)
def test_missing_required_field_rejected(field: str) -> None:
    request = valid_request()
    del request[field]
    with pytest.raises(InputValidationError):
        validate_incoming_request(request)


def test_extra_field_rejected() -> None:
    with pytest.raises(InputValidationError, match="unexpected"):
        validate_incoming_request(valid_request(extra="nope"))


@pytest.mark.parametrize("payload", [[], "text", None, 42])
def test_non_object_rejected(payload: object) -> None:
    with pytest.raises(InputValidationError):
        validate_incoming_request(payload)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("request_id", 123),
        ("request_id", "bad id"),
        ("request_id", "-starts-with-dash"),
        ("request_id", "a" * 101),
        ("received_at", 20261201),
        ("source", "chat"),
        ("source", 1),
        ("subject", 12),
        ("message", ["text"]),
        ("subject", "   "),
        ("message", "\n\t "),
        ("subject", "x" * 301),
        ("message", "x" * 5001),
    ],
)
def test_invalid_field_types_and_limits(field: str, value: object) -> None:
    with pytest.raises(InputValidationError):
        validate_incoming_request(valid_request(**{field: value}))


def test_control_characters_rejected_but_newlines_tabs_allowed() -> None:
    with pytest.raises(InputValidationError):
        validate_incoming_request(valid_request(message="hello\x00world"))
    with pytest.raises(InputValidationError):
        validate_incoming_request(valid_request(subject="hello\x07world"))
    accepted = validate_incoming_request(
        valid_request(message="line one\nline two\tindented\r\n")
    )
    assert "\n" in accepted["message"]


def test_error_message_does_not_echo_sensitive_content() -> None:
    sensitive_text = "private-value-that-must-not-appear"
    with pytest.raises(InputValidationError) as exc_info:
        validate_incoming_request(valid_request(subject=sensitive_text, extra=sensitive_text))
    assert sensitive_text not in str(exc_info.value)


def test_timestamp_offsets_and_z_normalize_to_utc() -> None:
    result = validate_incoming_request(
        valid_request(received_at="2026-12-01T11:30:00+02:00")
    )
    assert result["received_at"] == "2026-12-01T09:30:00Z"
    result = validate_incoming_request(
        valid_request(received_at="2026-12-01T04:00:00-05:00")
    )
    assert result["received_at"] == "2026-12-01T09:00:00Z"


@pytest.mark.parametrize(
    "timestamp",
    [
        "2026-12-01T09:00:00",
        "2026-12-01",
        "not-a-date",
        "2026-12-01 09:00:00+00:00",
        "2026-13-01T09:00:00Z",
        " 2026-12-01T09:00:00Z",
        "2026-12-01T09:00:00Z ",
        "2026-12-01T09:00:00+99:00",
        "🎉",
    ],
)
def test_invalid_or_naive_timestamps_rejected(timestamp: str) -> None:
    with pytest.raises(InputValidationError):
        validate_incoming_request(valid_request(received_at=timestamp))


def test_parse_and_format_timestamp_helpers() -> None:
    parsed = parse_iso_datetime("2026-12-01T09:00:00+01:00")
    assert format_utc(parsed) == "2026-12-01T08:00:00Z"
    with pytest.raises(ValueError):
        parse_iso_datetime("2026-12-01T09:00:00")
    with pytest.raises(ValueError):
        format_utc(parsed.replace(tzinfo=None))


@pytest.mark.parametrize("baseline", [None, 0, 0.0, 12.5, 240])
def test_valid_baseline_values(baseline: object) -> None:
    result = validate_incoming_request(valid_request(baseline_manual_minutes=baseline))
    assert result["baseline_manual_minutes"] == baseline


@pytest.mark.parametrize(
    "baseline",
    [
        -0.1,
        -1,
        240.1,
        1000,
        True,
        False,
        "10",
        math.nan,
        math.inf,
        -math.inf,
    ],
)
def test_invalid_baseline_values(baseline: object) -> None:
    with pytest.raises(InputValidationError):
        validate_incoming_request(valid_request(baseline_manual_minutes=baseline))
