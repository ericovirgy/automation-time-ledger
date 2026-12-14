"""End-to-end request processing pipeline.

Idempotency is caller-managed: passing a request ID in ``known_request_ids``
returns a duplicate outcome without calling the LLM. The pipeline never invents
a classification when the model fails or returns invalid output. It also never
assumes ``human_touch_minutes``; that field stays ``None`` until a human records
actual touch time.
"""

from __future__ import annotations

import time
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .contracts import DATA_ORIGINS
from .llm import (
    LLMClassifier,
    LLMOutputJSONError,
    ProposalParseError,
    parse_llm_proposal,
)
from .rules import (
    ReviewPolicy,
    detect_prompt_injection,
    deterministic_missing_fields,
    evaluate_review_reasons,
    merge_missing_fields,
    order_review_reasons,
    resolve_team,
)
from .schema_validation import validate_against_schema
from .validation import (
    format_utc,
    is_finite_number,
    validate_incoming_request,
)

PROCESSED_SCHEMA = "processed-request.schema.json"


@dataclass
class ProcessingOutcome:
    """Result of processing one request."""

    duplicate: bool
    record: dict[str, Any] | None
    error: str | None


def _validate_now(now: datetime | None) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")
    return now.astimezone(timezone.utc)


def _validate_runtime_seconds(runtime_seconds: float | int | None) -> None:
    if runtime_seconds is None:
        return
    if not is_finite_number(runtime_seconds) or runtime_seconds < 0:
        raise ValueError("runtime_seconds must be a finite non-negative number or None")


def _validate_retry_count(retry_count: object) -> None:
    if (
        not isinstance(retry_count, int)
        or isinstance(retry_count, bool)
        or retry_count < 0
    ):
        raise ValueError("retry_count must be a non-negative integer")


def _validate_workflow_run_id(workflow_run_id: object) -> None:
    if workflow_run_id is None:
        return
    if not isinstance(workflow_run_id, str) or not workflow_run_id.strip():
        raise ValueError("workflow_run_id must be a non-empty string or None")


def process_request(
    raw_request: object,
    llm_client: LLMClassifier,
    *,
    now: datetime | None = None,
    review_policy: ReviewPolicy | None = None,
    known_request_ids: Iterable[str] = (),
    runtime_seconds: float | int | None = None,
    retry_count: int = 0,
    workflow_run_id: str | None = None,
    data_origin: str = "runtime",
) -> ProcessingOutcome:
    """Validate, classify and apply deterministic rules to one request.

    ``runtime_seconds`` may be supplied by the caller for deterministic tests.
    When omitted, elapsed wall time is measured with ``time.perf_counter``
    around the LLM call and rule evaluation.
    """

    request = validate_incoming_request(raw_request)
    processed_at_utc = format_utc(_validate_now(now))
    policy = ReviewPolicy() if review_policy is None else review_policy
    if not isinstance(policy, ReviewPolicy):
        raise TypeError("review_policy must be a ReviewPolicy")
    _validate_runtime_seconds(runtime_seconds)
    _validate_retry_count(retry_count)
    _validate_workflow_run_id(workflow_run_id)
    if data_origin not in DATA_ORIGINS:
        raise ValueError(f"data_origin must be one of: {', '.join(DATA_ORIGINS)}")

    known_ids = set(known_request_ids)
    if request["request_id"] in known_ids:
        return ProcessingOutcome(
            duplicate=True,
            record=None,
            error="duplicate_request_id",
        )

    prompt_injection_suspected = detect_prompt_injection(
        request["subject"], request["message"]
    )
    start_counter = time.perf_counter() if runtime_seconds is None else None

    proposal: dict[str, Any] | None = None
    error_code: str | None = None
    failure_reasons: list[str] = []
    try:
        raw_text = llm_client.classify(request)
    except Exception:
        error_code = "llm_client_error"
        failure_reasons = ["llm_error"]
    else:
        try:
            proposal = parse_llm_proposal(raw_text)
        except LLMOutputJSONError:
            error_code = "llm_json_invalid"
            failure_reasons = ["invalid_llm_output"]
        except ProposalParseError:
            error_code = "llm_schema_invalid"
            failure_reasons = ["invalid_llm_output"]

    missing_fields: list[str]
    if proposal is None:
        reason_set = set(failure_reasons)
        if prompt_injection_suspected:
            reason_set.add("prompt_injection_suspected")
        review_reasons = order_review_reasons(reason_set)
        category: str | None = None
        urgency: str | None = None
        summary: str | None = None
        confidence: float | int | None = None
        missing_fields = []
        suggested_team = "manual_assignment"
        needs_human_review = True
        status = "NEEDS_REVIEW"
    else:
        category = proposal["category"]
        urgency = proposal["urgency"]
        summary = proposal["summary"]
        confidence = proposal["confidence"]
        deterministic = deterministic_missing_fields(
            category, request["subject"], request["message"]
        )
        missing_fields = merge_missing_fields(deterministic, proposal["missing_fields"])
        review_reasons = evaluate_review_reasons(
            category=category,
            urgency=urgency,
            confidence=confidence,
            missing_fields=missing_fields,
            prompt_injection_suspected=prompt_injection_suspected,
            policy=policy,
        )
        suggested_team = resolve_team(category, review_reasons)
        needs_human_review = bool(review_reasons)
        status = "NEEDS_REVIEW" if needs_human_review else "SUCCESS"

    if start_counter is None:
        observed_runtime: float | int = runtime_seconds  # type: ignore[assignment]
    else:
        observed_runtime = time.perf_counter() - start_counter

    record: dict[str, Any] = {
        "request_id": request["request_id"],
        "processed_at_utc": processed_at_utc,
        "status": status,
        "category": category,
        "urgency": urgency,
        "summary": summary,
        "suggested_team": suggested_team,
        "missing_fields": missing_fields,
        "confidence": confidence,
        "needs_human_review": needs_human_review,
        "review_reasons": review_reasons,
        "prompt_injection_suspected": prompt_injection_suspected,
        "baseline_manual_minutes": request["baseline_manual_minutes"],
        "human_touch_minutes": None,
        "automation_runtime_seconds": observed_runtime,
        "retry_count": retry_count,
        "workflow_run_id": workflow_run_id,
        "error_code": error_code,
        "data_origin": data_origin,
    }
    validate_against_schema(record, PROCESSED_SCHEMA)
    return ProcessingOutcome(duplicate=False, record=record, error=None)
