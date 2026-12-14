# n8n implementation guide

The n8n implementation is the primary workflow and should be self-hostable.

## Workflow A — request intake and triage

1. Google Sheets Trigger or a controlled test trigger watches `Intake`.
2. Validate required fields and normalise the request ID and timestamp.
3. Check whether the `request_id` already exists in `Ledger`; stop safely if already processed.
4. Call a configured LLM through an OpenAI-compatible endpoint or a supported n8n AI node.
5. Parse structured JSON and validate it against `schemas/processed-request.schema.json`.
6. Apply deterministic rules, calculate missing fields and set `needs_human_review`.
7. Append a single ledger record with status, machine runtime and source request ID.
8. Send failures to an explicit error path; retry transient failures only.

## Workflow B — weekly digest

1. Schedule once per week.
2. Read ledger records for the reporting window.
3. Aggregate attempted, successful, failed, review-required and completed requests.
4. Sum baseline manual minutes and actual human touch minutes.
5. Calculate human minutes saved; report machine runtime separately.
6. Write the digest to a report tab and optionally email a test recipient.

## Export and publication

Export each workflow as JSON from n8n after implementation. Review the export manually and with automated secret scanning before committing. Keep credentials in the n8n credential store; never commit them. Add a short import/configuration guide beside each exported workflow.

## Definition of done

- Both workflows import into a clean test instance.
- Test runs use only synthetic data.
- Duplicate submissions do not create duplicate ledger rows.
- Weekly totals match an independent calculation.
- Error and human-review branches have been exercised.
- Exported files contain no credentials or private data.
