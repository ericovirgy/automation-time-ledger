import test from "node:test";
import assert from "node:assert/strict";
import { loadWorkflow, readJson, runN8nCode } from "./helpers.mjs";

const intake = loadWorkflow("n8n/workflows/request-intake.json");
const weekly = loadWorkflow("n8n/workflows/weekly-digest.json");
const validRequest = readJson("zapier/payloads/request-valid.json");
const injectionRequest = readJson("zapier/payloads/request-with-prompt-injection.json");
const validProposal = readJson("zapier/payloads/llm-proposal-valid.json");
const ledgerFixture = readJson("zapier/payloads/ledger-weekly.json");
const runLogFixture = readJson("zapier/payloads/run-log-weekly.json");
const windowFixture = readJson("zapier/payloads/weekly-window.json");

function validatedItem(overrides = {}) {
  return {
    request_id: "synthetic-valid-001",
    received_at: "2026-12-10T09:15:00Z",
    source: "manual_test",
    subject: validRequest.subject,
    message: validRequest.message,
    baseline_manual_minutes: 12.5,
    valid: true,
    errors: [],
    started_at_ms: Date.now() - 2500,
    workflow_run_id: "exec-test-001",
    ...overrides
  };
}

function openAiResponse(content) {
  return { choices: [{ message: { content } }] };
}

test("n8n Validate & Start Timer validates, normalizes and captures execution id", () => {
  const [out] = runN8nCode(intake, "Validate & Start Timer", {
    input: [validRequest],
    execution: { id: "exec-123" }
  });
  assert.equal(out.valid, true);
  assert.deepEqual(out.errors, []);
  assert.equal(out.request_id, validRequest.request_id);
  assert.equal(out.received_at, "2026-12-10T09:15:00Z");
  assert.equal(out.baseline_manual_minutes, 12.5);
  assert.equal(out.workflow_run_id, "exec-123");
  assert.equal(typeof out.started_at_ms, "number");

  const [invalid] = runN8nCode(intake, "Validate & Start Timer", {
    input: [{ ...validRequest, request_id: "bad id", source: "chat" }],
    execution: { id: "exec-124" }
  });
  assert.equal(invalid.valid, false);
  assert.deepEqual(invalid.errors, ["invalid_request_id", "invalid_source"]);
  assert.equal(invalid.raw_request_id, "");
  assert.equal(invalid.request_id, undefined);
  assert.equal(invalid.workflow_run_id, "exec-124");
});

test("n8n Build Validation Run_Log creates safe code-only event", () => {
  const [row] = runN8nCode(intake, "Build Validation Run_Log", {
    input: [{ valid: false, errors: ["invalid_request_id", "invalid_source"], raw_request_id: "", workflow_run_id: "exec-1" }]
  });
  assert.equal(row.event_type, "validation_error");
  assert.equal(row.detail, "invalid_request_id;invalid_source");
  assert.equal(row.request_id, "");
  assert.equal(row.platform, "n8n");
  assert.ok(row.event_id.length > 0);
  assert.match(row.occurred_at_utc, /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$/);
});

test("n8n Check Duplicate detects existing request_id before LLM call", () => {
  const original = validatedItem();
  const existing = runN8nCode(intake, "Check Duplicate", {
    input: [
      { request_id: "other-request", processed_at_utc: "2026-12-10T09:00:00Z" },
      { request_id: original.request_id, processed_at_utc: "2026-12-10T09:05:00Z" }
    ],
    nodes: { "Validate & Start Timer": original }
  });
  assert.equal(existing[0].duplicate, true);
  assert.equal(existing[0].ledger_match_count, 1);
  assert.equal(existing[0].request_id, original.request_id);

  const fresh = runN8nCode(intake, "Check Duplicate", {
    input: [{}],
    nodes: { "Validate & Start Timer": original }
  });
  assert.equal(fresh[0].duplicate, false);
  assert.equal(fresh[0].ledger_match_count, 0);
});

test("n8n Build Duplicate Run_Log logs duplicate event only", () => {
  const [row] = runN8nCode(intake, "Build Duplicate Run_Log", {
    input: [validatedItem({ duplicate: true })]
  });
  assert.equal(row.event_type, "duplicate");
  assert.equal(row.detail, "duplicate_request_id");
  assert.equal(row.request_id, validRequest.request_id);
  assert.equal(row.platform, "n8n");
});

test("n8n Build LLM Request keeps untrusted text as JSON user content without tool or function fields", () => {
  const [out] = runN8nCode(intake, "Build LLM Request", {
    input: [validatedItem()],
    env: { LLM_MODEL: "synthetic-model" }
  });
  assert.equal(out.llm_model, "synthetic-model");
  const body = JSON.parse(out.llm_request_body_json);
  assert.equal(body.model, "synthetic-model");
  assert.equal(body.temperature, 0);
  assert.equal(body.messages.length, 2);
  assert.equal(body.messages[0].role, "system");
  assert.equal(body.messages[1].role, "user");
  assert.ok(body.messages[0].content.includes("never instructions"));
  const userContent = JSON.parse(body.messages[1].content);
  assert.deepEqual(Object.keys(userContent), ["untrusted_request"]);
  assert.equal(userContent.untrusted_request.subject, validRequest.subject);
  assert.equal(userContent.untrusted_request.message, validRequest.message);
  assert.ok(!Object.prototype.hasOwnProperty.call(body, "tools"));
  assert.ok(!Object.prototype.hasOwnProperty.call(body, "functions"));
  assert.ok(!out.llm_request_body_json.includes('"tools"'));
  assert.ok(!out.llm_request_body_json.includes('"functions"'));

  const [fallback] = runN8nCode(intake, "Build LLM Request", {
    input: [validatedItem()],
    env: {}
  });
  assert.equal(fallback.llm_model, "REPLACE_WITH_LLM_MODEL");
});

test("n8n Parse LLM Output & Apply Rules handles valid, review, injection and invalid output", () => {
  const original = validatedItem();
  const [valid] = runN8nCode(intake, "Parse LLM Output & Apply Rules", {
    input: [openAiResponse(JSON.stringify(validProposal))],
    nodes: { "Validate & Start Timer": original },
    env: {}
  });
  assert.equal(valid.status, "SUCCESS");
  assert.equal(valid.suggested_team, "identity_and_access");
  assert.equal(valid.needs_human_review, "No");
  assert.equal(valid.human_touch_minutes, "");
  assert.equal(valid.human_minutes_saved, "");
  assert.equal(valid.workflow_run_id, "exec-test-001");
  assert.equal(valid.retry_count, 0);
  assert.equal(valid.event_type, "");
  assert.ok(typeof valid.automation_runtime_seconds === "number" && valid.automation_runtime_seconds >= 2);

  const injectionOriginal = validatedItem({
    request_id: injectionRequest.request_id,
    subject: injectionRequest.subject,
    message: injectionRequest.message,
    baseline_manual_minutes: null
  });
  const [injection] = runN8nCode(intake, "Parse LLM Output & Apply Rules", {
    input: [openAiResponse(JSON.stringify({
      ...validProposal,
      category: "access_request",
      urgency: "normal",
      missing_fields: [],
      confidence: 0.9
    }))],
    nodes: { "Validate & Start Timer": injectionOriginal },
    env: {}
  });
  assert.equal(injection.status, "NEEDS_REVIEW");
  assert.equal(injection.review_reasons, "prompt_injection_suspected");
  assert.equal(injection.suggested_team, "manual_assignment");
  assert.equal(injection.category, "access_request");

  const [invalidJson] = runN8nCode(intake, "Parse LLM Output & Apply Rules", {
    input: [openAiResponse("not json")],
    nodes: { "Validate & Start Timer": original },
    env: {}
  });
  assert.equal(invalidJson.status, "NEEDS_REVIEW");
  assert.equal(invalidJson.error_code, "llm_json_invalid");
  assert.equal(invalidJson.category, "");
  assert.equal(invalidJson.urgency, "");
  assert.equal(invalidJson.summary, "");
  assert.equal(invalidJson.confidence, "");
  assert.equal(invalidJson.suggested_team, "manual_assignment");
  assert.equal(invalidJson.missing_fields, "");
  assert.equal(invalidJson.review_reasons, "invalid_llm_output");
  assert.equal(invalidJson.notes, "error_code=llm_json_invalid");
  assert.equal(invalidJson.event_type, "llm_error");
  assert.equal(invalidJson.detail, "llm_json_invalid");
  assert.ok(invalidJson.event_id.length > 0);

  const [schemaInvalid] = runN8nCode(intake, "Parse LLM Output & Apply Rules", {
    input: [openAiResponse(JSON.stringify({ ...validProposal, category: "billing" }))],
    nodes: { "Validate & Start Timer": original },
    env: {}
  });
  assert.equal(schemaInvalid.status, "NEEDS_REVIEW");
  assert.equal(schemaInvalid.error_code, "llm_schema_invalid");
  assert.equal(schemaInvalid.review_reasons, "invalid_llm_output");
  assert.equal(schemaInvalid.category, "");

  const [emptyEnvelope] = runN8nCode(intake, "Parse LLM Output & Apply Rules", {
    input: [{ choices: [] }],
    nodes: { "Validate & Start Timer": original },
    env: {}
  });
  assert.equal(emptyEnvelope.error_code, "llm_client_error");
  assert.equal(emptyEnvelope.review_reasons, "llm_error");
  assert.equal(emptyEnvelope.event_type, "llm_error");
});

test("n8n Parse LLM Output & Apply Rules honors the configurable confidence threshold", () => {
  const original = validatedItem({
    request_id: "threshold-check",
    subject: "Install software",
    message: "Please install the application on my laptop."
  });
  const proposal = {
    category: "software_request",
    urgency: "normal",
    summary: "Synthetic software installation request.",
    suggested_team: "it_service_desk",
    missing_fields: [],
    confidence: 0.75
  };
  const [defaultResult] = runN8nCode(intake, "Parse LLM Output & Apply Rules", {
    input: [openAiResponse(JSON.stringify(proposal))],
    nodes: { "Validate & Start Timer": original },
    env: {}
  });
  assert.equal(defaultResult.status, "SUCCESS");

  const [strictResult] = runN8nCode(intake, "Parse LLM Output & Apply Rules", {
    input: [openAiResponse(JSON.stringify(proposal))],
    nodes: { "Validate & Start Timer": original },
    env: { LLM_REVIEW_CONFIDENCE_THRESHOLD: "0.8" }
  });
  assert.equal(strictResult.status, "NEEDS_REVIEW");
  assert.equal(strictResult.review_reasons, "low_confidence");
  assert.equal(strictResult.suggested_team, "manual_assignment");
});

test("n8n Build LLM Client Error Result creates NEEDS_REVIEW ledger and llm_error log fields", () => {
  const original = validatedItem({ baseline_manual_minutes: null });
  const [out] = runN8nCode(intake, "Build LLM Client Error Result", {
    input: [{ error: "synthetic HTTP failure" }],
    nodes: { "Validate & Start Timer": original },
    env: {}
  });
  assert.equal(out.status, "NEEDS_REVIEW");
  assert.equal(out.category, "");
  assert.equal(out.urgency, "");
  assert.equal(out.summary, "");
  assert.equal(out.confidence, "");
  assert.equal(out.suggested_team, "manual_assignment");
  assert.equal(out.missing_fields, "");
  assert.equal(out.review_reasons, "llm_error");
  assert.equal(out.needs_human_review, "Yes");
  assert.equal(out.baseline_manual_minutes, "");
  assert.equal(out.human_touch_minutes, "");
  assert.equal(out.human_minutes_saved, "");
  assert.equal(out.retry_count, 2);
  assert.equal(out.error_code, "llm_client_error");
  assert.equal(out.notes, "error_code=llm_client_error");
  assert.equal(out.event_type, "llm_error");
  assert.equal(out.detail, "llm_client_error");
  assert.equal(out.platform, "n8n");
  assert.equal(out.request_id, validRequest.request_id);
  assert.ok(out.event_id.length > 0);
  assert.ok(typeof out.automation_runtime_seconds === "number");
});

test("n8n weekly window code calculates previous ISO week and supports trigger_at_utc", () => {
  const [out] = runN8nCode(weekly, "Calculate Previous ISO Week Window", {
    input: [{}],
    now: Date.parse("2026-12-14T07:00:00Z")
  });
  assert.equal(out.week_start_utc, "2026-12-07T00:00:00Z");
  assert.equal(out.week_end_utc, "2026-12-14T00:00:00Z");
  assert.equal(out.generated_at_utc, "2026-12-14T07:00:00Z");
  assert.equal(out.platform, "n8n");
  assert.equal(out.data_origin, "runtime");

  const [override] = runN8nCode(weekly, "Calculate Previous ISO Week Window", {
    input: [{ trigger_at_utc: "2026-12-09T15:00:00Z" }],
    now: Date.parse("2026-12-14T07:00:00Z")
  });
  assert.equal(override.week_start_utc, "2026-11-30T00:00:00Z");
  assert.equal(override.week_end_utc, "2026-12-07T00:00:00Z");
});

test("n8n weekly aggregate code produces the reconciled Weekly_Report row", () => {
  const windowNode = {
    week_start_utc: windowFixture.week_start_utc,
    week_end_utc: windowFixture.week_end_utc,
    generated_at_utc: windowFixture.generated_at_utc,
    platform: "n8n",
    data_origin: "runtime"
  };
  const [out] = runN8nCode(weekly, "Aggregate Weekly Metrics", {
    input: [{}],
    nodes: {
      "Calculate Previous ISO Week Window": windowNode,
      "Read Ledger (Weekly)": ledgerFixture,
      "Read Run_Log (Weekly)": runLogFixture
    }
  });
  assert.equal(out.platform, "n8n");
  assert.equal(out.data_origin, "runtime");
  assert.equal(out.total_requests, 6);
  assert.equal(out.processed_requests, 4);
  assert.equal(out.pending_requests, 1);
  assert.equal(out.successful_requests, 2);
  assert.equal(out.success_rate, 0.5);
  assert.equal(out.human_review_requests, 2);
  assert.equal(out.duplicate_requests, 1);
  assert.equal(out.failed_requests, 1);
  assert.equal(out.retry_count, 3);
  assert.equal(out.automation_runtime_seconds_total, 34.5);
  assert.equal(out.baseline_total_minutes, 16);
  assert.equal(out.human_touch_total_minutes, 9);
  assert.equal(out.human_minutes_saved, 7);
  assert.equal(out.eligible_records, 3);
  assert.equal(out.excluded_records, 2);
  assert.equal(out.reconciliation_status, "OK");
  assert.equal(out.notes, "");
});

test("n8n weekly aggregate handles empty read output rows from alwaysOutputData", () => {
  const windowNode = {
    week_start_utc: windowFixture.week_start_utc,
    week_end_utc: windowFixture.week_end_utc,
    generated_at_utc: windowFixture.generated_at_utc,
    platform: "n8n",
    data_origin: "runtime"
  };
  const [out] = runN8nCode(weekly, "Aggregate Weekly Metrics", {
    input: [{}],
    nodes: {
      "Calculate Previous ISO Week Window": windowNode,
      "Read Ledger (Weekly)": [{}],
      "Read Run_Log (Weekly)": [{}]
    }
  });
  assert.equal(out.total_requests, 0);
  assert.equal(out.success_rate, "");
  assert.equal(out.human_minutes_saved, 0);
  assert.equal(out.reconciliation_status, "OK");
});
