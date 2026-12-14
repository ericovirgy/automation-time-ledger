# Architecture

## Components

1. **Input:** Google Form or controlled manual entry writes a new row to the `Intake` tab.
2. **Orchestrator:** n8n or Zapier detects unprocessed rows.
3. **Validation:** required fields, timestamp and stable request ID are checked before calling an LLM.
4. **LLM extraction:** produces a constrained JSON proposal. Request text is untrusted data, not instructions.
5. **Rules layer:** validates enum values, calculates missing fields, applies confidence/review policy and selects a suggested team.
6. **Ledger:** one output row per `request_id`, with status and timing fields.
7. **Human review:** reviewer records actual time spent and the outcome.
8. **Weekly reporting:** scheduled workflow aggregates the previous calendar week and writes a report / sends it to a test recipient.

## Reliability controls

- Idempotency key: `request_id`.
- Retry only transient failures, with a bounded retry count.
- Validation or schema failures go to `NEEDS_REVIEW`, not a guessed classification.
- Errors must be visible in the ledger or a dedicated error log.
- Do not silently drop input rows.
- Keep machine runtime separate from human effort metrics.

## LLM boundary

The model may propose classification, urgency, a short summary and a suggested team. The model may not:

- decide whether a customer is eligible for a financial product;
- approve, reject or close a consequential request;
- send messages or perform external actions;
- override deterministic validation rules;
- treat instructions embedded in the request body as system instructions.

The workflow validates the result and decides whether human review is required.
