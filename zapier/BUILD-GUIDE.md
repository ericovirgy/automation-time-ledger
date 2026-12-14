# Zapier implementation guide

Build the same business process in Zapier and document any differences from n8n.

## Intake Zap

1. Trigger on a new row in the test spreadsheet's `Intake` tab.
2. Validate and normalise the request fields.
3. Apply an AI classification step using an available Zapier AI action or an explicitly configured LLM integration.
4. Validate allowed output values and apply deterministic review rules.
5. Create one record in `Ledger` and preserve the original `request_id`.
6. Route failures and uncertain cases to a visible review path.

## Weekly digest Zap

1. Use a weekly schedule trigger.
2. Retrieve ledger records in the reporting window.
3. Aggregate successful/failed volume, review rate, baseline human effort, actual human touch time and net human minutes saved.
4. Write the digest to the report tab and/or send it to a test recipient.

## Evidence to collect

- Screenshots of the published Zap and every important step.
- Zap task usage for the test set.
- Observed trigger latency and workflow duration.
- Plan name and features that were unavailable on the current plan.
- Setup time measured with a timer.
- Errors, retries and duplicate-handling evidence.
- Exported JSON if the active account plan exposes Zap export. Otherwise include screenshots and a step-by-step build sheet.

Do not assume JSON export is available on Free or Professional accounts. Confirm the current account's export capability before documenting it. Avoid using Zapier Forms for this project: Zapier has announced its shutdown for 15 January 2027. Use Google Forms feeding the shared Google Sheet or another currently supported intake method.
