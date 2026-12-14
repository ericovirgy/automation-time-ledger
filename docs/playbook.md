# Playbook: automate and measure an operations inbox

**Purpose:** process repeated incoming requests consistently and measure human effort saved.

## Before the automation

1. Define the manual task precisely: read, classify, identify missing information, route and record.
2. Build a synthetic sample set.
3. Time manual processing of each case and record the observed baseline.
4. Agree categories, urgency values, required fields and escalation rules.

## Daily operation

1. Review new rows in `Intake`.
2. Confirm workflow executions completed and each `request_id` has one ledger result.
3. Review all records marked `NEEDS_REVIEW` or `FAILED`.
4. Enter actual human review time and outcome in the `Ledger` tab.
5. Investigate duplicates, schema failures and repeated retries.

## Weekly operation

1. Check that the digest date window is correct.
2. Reconcile digest totals with the ledger.
3. Review success rate, human review rate, human minutes saved and machine runtime separately.
4. Record changes to workflow logic, prompts, models or platform plans.
5. Do not publish performance claims until the test sample and method are documented.

## Escalation

Pause the automation and route cases to manual processing if outputs become malformed, duplicate rows appear, credentials fail, or the LLM produces unsafe or inconsistent classifications.
