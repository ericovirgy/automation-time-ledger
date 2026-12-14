# Product requirements

## User and business problem

An operations team receives repetitive requests through an intake channel. Staff manually read each request, identify its type and urgency, determine what information is missing, choose a responsible team, record the outcome and report on the work.

Automation Time Ledger triages these requests with a bounded LLM step plus deterministic rules, records each outcome in a spreadsheet ledger, and measures the human time that remains. It is a generic synthetic demonstration and is not affiliated with any employer or client.

## Functional requirements

| ID | Requirement | Acceptance evidence | Implementation status |
|---|---|---|---|
| FR-01 | Accept a request from a controlled intake with fields `request_id`, `received_at`, `subject`, `message`, `source`. | Strict input validator tests and synthetic JSONL fixtures. | Local core verified by tests; n8n/Zapier live connections not exercised. |
| FR-02 | Reject malformed input safely (missing fields, invalid timestamp, wrong types, extra fields, oversized values). | Invalid-input test matrix; errors do not echo sensitive content. | Local core verified by tests. |
| FR-03 | Prevent duplicate processing using stable `request_id`. | Duplicate IDs return a duplicate outcome without a second classification or ledger row; duplicate event is logged. | Local core and JS components tested; platform concurrency limit documented. |
| FR-04 | Ask an LLM for structured classification with closed enums. | Proposal schema validated strictly; no tools/functions exposed; untrusted text passed as data. | Adapter and mock payload tests; live model endpoint not tested. |
| FR-05 | Validate LLM JSON output and treat invalid responses as review cases, never guessed classifications. | Malformed JSON, invalid enums, extra fields, bad confidence and missing fields tests produce `NEEDS_REVIEW` with null classification fields. | Local core and JS components tested. |
| FR-06 | Apply deterministic rules for team mapping, missing information and human review. | Rule tests cover every category, confidence threshold, missing fields, critical urgency, `other` category and prompt-injection flag. | Local core and JS components tested. |
| FR-07 | Record outcomes in the `Ledger` with one row per processed request. | Ledger headers, field dictionary and append mapping are documented; workbook has validations and formulas. | Workbook/build tests; platform run not live-tested. |
| FR-08 | Record baseline, human touch and machine runtime separately. | Formula and metrics tests cover positive, zero and negative savings; missing touch time is never treated as zero. | Local core and workbook formula checks verified. |
| FR-09 | Produce a weekly digest with totals reconciled to the ledger and run log. | Window boundaries, timezone, eligible/excluded counts, duplicate events, pending/failed/retry counts and reconciliation tests. | Local core and JS aggregation tested; live schedule not exercised. |
| FR-10 | Handle transient errors with bounded retries and visible failure state. | Error branches persist a safe error code/status and log failure; retry counts are bounded in workflow definitions. | PARTIAL: bounded retries and error branches implemented/tested statically; successful internal retries are not counted and no live platform retry audit was run. |
| FR-11 | Provide an equivalent business process and contract in n8n and Zapier. | Same enums, rules, ledger mapping and weekly metrics; platform comparison separates verified facts from NOT MEASURED items. | n8n workflows and Zapier components implemented; live platforms not exercised. |
| FR-12 | Publish only evidence-backed claims and label synthetic demo data. | Demo report states `SYNTHETIC DEMO DATA — NOT MEASURED`; Dashboard excludes synthetic rows; no ROI or saving percentages are claimed. | Verified by tests and repository review. |

## Non-functional requirements

- Reproducible locally using synthetic sample data and no Internet access in unit tests.
- Typed Python package with Ruff and mypy checks; minimal dependencies (`jsonschema` at runtime).
- No secrets, credentials, personal data, internal hostnames or private paths in Git.
- Strict separation between untrusted request text and LLM instructions; no tools or external actions for the model.
- Deterministic routing; human review for uncertain, malformed or elevated-risk cases.
- Bounded retries, explicit error states and documented idempotency/concurrency limitations.
- Human-time metrics never subtract machine runtime and never hide missing timing data.
- Public documentation in English, with a data dictionary, troubleshooting guide, security notes and honest implementation status.
- n8n workflow exports are sanitised and import-validated when a compatible runtime is available; otherwise the limitation is recorded as `PARTIAL`.

## Out of scope

- Sending replies to real customers or modifying customer accounts.
- Financial, legal, eligibility or compliance decisions.
- Real customer data, real mailboxes or production spreadsheets.
- Paid subscriptions, paid LLM credits, benchmarks or prices invented for the portfolio.
- A custom web dashboard; the spreadsheet is the reporting interface.
- Production-grade exactly-once processing without an external transactional store.
