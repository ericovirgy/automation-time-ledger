"""Automation Time Ledger: deterministic triage and time-savings ledger."""

from __future__ import annotations

from .contracts import (
    CATEGORIES,
    DATA_ORIGINS,
    MISSING_FIELDS,
    REVIEW_REASONS,
    SOURCES,
    STATUSES,
    TEAMS,
    URGENCIES,
)
from .llm import (
    FakeLLMClient,
    LLMClassifier,
    LLMClientError,
    LLMOutputJSONError,
    LLMOutputSchemaError,
    OpenAICompatibleLLMClient,
    ProposalParseError,
    StubLLMClient,
    parse_llm_proposal,
)
from .metrics import (
    WeeklyMetrics,
    aggregate_weekly,
    compute_savings,
    load_jsonl,
    render_weekly_report_markdown,
    week_window,
    write_jsonl,
)
from .pipeline import ProcessingOutcome, process_request
from .rules import (
    ReviewPolicy,
    detect_prompt_injection,
    deterministic_missing_fields,
    evaluate_review_reasons,
    resolve_team,
)
from .validation import InputValidationError, validate_incoming_request

__all__ = [
    "CATEGORIES",
    "DATA_ORIGINS",
    "FakeLLMClient",
    "InputValidationError",
    "LLMClassifier",
    "LLMClientError",
    "LLMOutputJSONError",
    "LLMOutputSchemaError",
    "MISSING_FIELDS",
    "OpenAICompatibleLLMClient",
    "ProcessingOutcome",
    "ProposalParseError",
    "REVIEW_REASONS",
    "ReviewPolicy",
    "SOURCES",
    "STATUSES",
    "StubLLMClient",
    "TEAMS",
    "URGENCIES",
    "WeeklyMetrics",
    "aggregate_weekly",
    "compute_savings",
    "detect_prompt_injection",
    "deterministic_missing_fields",
    "evaluate_review_reasons",
    "load_jsonl",
    "parse_llm_proposal",
    "process_request",
    "render_weekly_report_markdown",
    "resolve_team",
    "validate_incoming_request",
    "week_window",
    "write_jsonl",
]
