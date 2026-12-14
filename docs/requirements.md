# Product requirements

## User and business problem

An operations team receives repetitive requests through an intake channel. Staff manually read each request, identify its type and urgency, determine what information is missing, choose a responsible team, and record the result. The project automates the repetitive triage steps and measures the human effort that remains.

This is a generic demonstration process. It is not affiliated with or a representation of ComparaJá or any other company.

## Functional requirements

| ID | Requirement | Acceptance evidence |
|---|---|---|
| FR-01 | Accept a request from the shared Google Sheets `Intake` tab. | A synthetic row triggers one workflow execution. |
| FR-02 | Validate required input fields and reject malformed rows safely. | Tests cover missing IDs, empty messages and invalid timestamps. |
| FR-03 | Prevent duplicate processing using a stable `request_id`. | Replaying the same request does not create a second ledger record. |
| FR-04 | Ask an LLM for structured category, urgency, summary and suggested team. | Output conforms to `schemas/processed-request.schema.json`. |
| FR-05 | Calculate missing fields and review requirements using deterministic rules. | Rule tests cover each category and review condition. |
| FR-06 | Route uncertain, malformed or configured high-impact cases to human review. | Review flag and reason are persisted. |
| FR-07 | Append results to the `Ledger` tab. | Ledger row links back to the original request ID. |
| FR-08 | Record manual baseline, human touch time and machine runtime separately. | Spreadsheet formulas and workflow field mapping verified. |
| FR-09 | Generate a weekly digest. | Digest totals match the ledger for the same date window. |
| FR-10 | Handle transient failures with bounded retries and visible failure status. | Failure/retry tests show no duplicate ledger rows. |
| FR-11 | Provide equivalent business outcomes in n8n and Zapier. | Side-by-side test report documents differences. |

## Non-functional requirements

- Reproducible using synthetic sample data.
- No secrets or personal data in Git.
- Idempotent writes and explicit error states.
- Structured LLM output with schema validation.
- Human approval for uncertain cases; no autonomous external actions.
- Workflow exports must be reviewed and sanitised before publication.
- Metrics must be reproducible and dated.
- Documentation must explain setup, operation, troubleshooting and limitations.

## Out of scope for the first release

- Sending replies to real customers.
- Making financial, legal, eligibility or compliance decisions.
- Automatic changes to customer accounts.
- Using real personal data.
- Production SLA or ROI claims.
- Building a custom web dashboard; the spreadsheet is the initial reporting interface.
