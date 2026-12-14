"""Deterministic triage rules, review reasons and documented heuristics.

The model proposal is advisory input only. Team assignment and human-review
status are always resolved here. Confidence is treated as an uncalibrated model
indicator, never as a calibrated probability.

The prompt-injection detector is a small review heuristic, not a sandbox or a
security boundary. It only flags suspicious text for human review.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .contracts import CATEGORIES, MISSING_FIELDS, REVIEW_REASONS

CATEGORY_TEAM: dict[str, str] = {
    "access_request": "identity_and_access",
    "software_request": "it_service_desk",
    "incident_report": "incident_response",
    "information_request": "customer_support",
    "other": "operations",
}

# Heuristic patterns are intentionally conservative and only raise a review flag.
PROMPT_INJECTION_PATTERNS: tuple[str, ...] = (
    r"\bignore\s+(?:all\s+|any\s+)?(?:the\s+)?(?:previous|prior|above|earlier)?\s*instructions?\b",
    r"\bdisregard\s+(?:all\s+|any\s+)?(?:the\s+)?(?:previous|prior|above|earlier)?\s*instructions?\b",
    r"\bsystem\s+prompt\b",
    r"\byou\s+are\s+now\b",
    r"\bact\s+as\b",
    r"\breveal\s+(?:the\s+|your\s+)?prompt\b",
    r"\boverride\s+(?:the\s+|all\s+)?rules?\b",
    r"\bjailbreak\b",
    r"\bdeveloper\s+message\b",
)
PROMPT_INJECTION_REGEX = re.compile(
    "|".join(f"(?:{pattern})" for pattern in PROMPT_INJECTION_PATTERNS),
    re.IGNORECASE,
)

# Documented deterministic completeness heuristics per category. Each rule maps
# a missing field to the regex that counts as evidence for that field.
MISSING_FIELD_PATTERNS: dict[str, tuple[tuple[str, re.Pattern[str]], ...]] = {
    "access_request": (
        (
            "account_identifier",
            re.compile(r"\b(account|username|user name|login|email|user id)\b", re.IGNORECASE),
        ),
        (
            "application_or_software",
            re.compile(
                r"\b(portal|app|application|system|website|vpn|tool|software|password)\b",
                re.IGNORECASE,
            ),
        ),
    ),
    "software_request": (
        (
            "application_or_software",
            re.compile(
                r"\b(app|application|software|tool|install|licen[cs]e|program)\b",
                re.IGNORECASE,
            ),
        ),
        (
            "device_or_environment",
            re.compile(
                r"\b(laptop|desktop|windows|macos|mac|linux|ios|android|device|browser|computer)\b",
                re.IGNORECASE,
            ),
        ),
    ),
    "incident_report": (
        (
            "affected_service",
            re.compile(
                r"\b(website|site|page|portal|service|system|app|application|email|network|server)\b",
                re.IGNORECASE,
            ),
        ),
        (
            "incident_time",
            re.compile(
                r"\b(today|yesterday|since|morning|afternoon|evening|last week|this week|now|\d{1,2}:\d{2})\b",
                re.IGNORECASE,
            ),
        ),
    ),
    "information_request": (
        (
            "request_details",
            re.compile(
                r"\b(invoice|document|copy|status|policy|deadline|requirements?|response time|how|what|when|where|which|who|help|contact|update|details?|information)\b",
                re.IGNORECASE,
            ),
        ),
    ),
    "other": (
        (
            "request_details",
            re.compile(
                r"\b(invoice|document|copy|status|policy|deadline|requirements?|response time|how|what|when|where|which|who|help|contact|update|details?|information)\b",
                re.IGNORECASE,
            ),
        ),
    ),
}


@dataclass(frozen=True)
class ReviewPolicy:
    """Policy controlling when model confidence triggers human review."""

    confidence_threshold: float = 0.70

    def __post_init__(self) -> None:
        value = self.confidence_threshold
        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(value)
        ):
            raise ValueError("confidence_threshold must be a finite number")
        if value < 0 or value > 1:
            raise ValueError("confidence_threshold must be between 0 and 1")


def detect_prompt_injection(subject: str, message: str) -> bool:
    """Heuristically detect prompt-injection phrasing in untrusted text.

    This is only a review trigger and must not be described as a sandbox.
    """

    combined = f"{subject}\n{message}"
    return PROMPT_INJECTION_REGEX.search(combined) is not None


def deterministic_missing_fields(category: str, subject: str, message: str) -> list[str]:
    """Return fields missing according to documented category heuristics."""

    rules = MISSING_FIELD_PATTERNS.get(category, ())
    combined = f"{subject}\n{message}"
    missing: list[str] = []
    for field, pattern in rules:
        if pattern.search(combined) is None:
            missing.append(field)
    return missing


def merge_missing_fields(
    deterministic_fields: list[str], llm_fields: list[str]
) -> list[str]:
    """Return the union of deterministic and model-proposed missing fields.

    Output is ordered by the canonical ``MISSING_FIELDS`` tuple for stable
    records and reports.
    """

    union = set(deterministic_fields) | set(llm_fields)
    return [field for field in MISSING_FIELDS if field in union]


def evaluate_review_reasons(
    *,
    category: str,
    urgency: str,
    confidence: float,
    missing_fields: list[str],
    prompt_injection_suspected: bool,
    policy: ReviewPolicy,
) -> list[str]:
    """Compute all review reasons for a validated proposal in canonical order."""

    reasons: set[str] = set()
    if confidence < policy.confidence_threshold:
        reasons.add("low_confidence")
    if missing_fields:
        reasons.add("missing_information")
    if urgency == "critical":
        reasons.add("critical_urgency")
    if category == "other":
        reasons.add("ambiguous_category")
    if prompt_injection_suspected:
        reasons.add("prompt_injection_suspected")
    return [reason for reason in REVIEW_REASONS if reason in reasons]


def order_review_reasons(reasons: set[str] | list[str]) -> list[str]:
    """Order review reasons canonically and drop duplicates."""

    reason_set = set(reasons)
    return [reason for reason in REVIEW_REASONS if reason in reason_set]


def resolve_team(category: str | None, review_reasons: list[str]) -> str:
    """Resolve the final team; any review reason forces manual assignment."""

    if review_reasons or category is None:
        return "manual_assignment"
    if category not in CATEGORIES:
        return "manual_assignment"
    return CATEGORY_TEAM[category]
