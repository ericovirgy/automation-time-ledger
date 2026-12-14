"""Shared contract constants for the Automation Time Ledger.

These tuples are the single source of truth for the JSON schemas and the
deterministic Python rules. Keep the values aligned with the files under
``schemas/``.
"""

from __future__ import annotations

from typing import Final

SOURCES: Final[tuple[str, ...]] = ("form", "email", "manual_test")

CATEGORIES: Final[tuple[str, ...]] = (
    "access_request",
    "software_request",
    "incident_report",
    "information_request",
    "other",
)

URGENCIES: Final[tuple[str, ...]] = ("low", "normal", "high", "critical")

TEAMS: Final[tuple[str, ...]] = (
    "identity_and_access",
    "it_service_desk",
    "incident_response",
    "customer_support",
    "operations",
    "manual_assignment",
)

MISSING_FIELDS: Final[tuple[str, ...]] = (
    "account_identifier",
    "application_or_software",
    "device_or_environment",
    "affected_service",
    "incident_time",
    "request_details",
    "contact_method",
)

REVIEW_REASONS: Final[tuple[str, ...]] = (
    "invalid_llm_output",
    "llm_error",
    "low_confidence",
    "missing_information",
    "prompt_injection_suspected",
    "critical_urgency",
    "ambiguous_category",
)

STATUSES: Final[tuple[str, ...]] = ("SUCCESS", "NEEDS_REVIEW", "FAILED", "RETRYING")

DATA_ORIGINS: Final[tuple[str, ...]] = ("runtime", "synthetic_demo")
