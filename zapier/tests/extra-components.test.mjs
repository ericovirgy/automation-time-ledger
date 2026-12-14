import test from "node:test";
import assert from "node:assert/strict";
import { readJson, runZapier } from "./helpers.mjs";

const BUILD_PAYLOAD = "zapier/code/build-llm-payload.js";
const BUILD_LOG = "zapier/code/build-run-log.js";
const validRequest = readJson("zapier/payloads/request-valid.json");

test("build-llm-payload keeps untrusted request as JSON user content and has no tool fields", () => {
  const out = runZapier(BUILD_PAYLOAD, {
    ...validRequest,
    received_at: "2026-12-10T09:15:00Z",
    model: "synthetic-model"
  });
  assert.equal(out.model, "synthetic-model");
  const body = JSON.parse(out.request_body_json);
  assert.equal(body.model, "synthetic-model");
  assert.equal(body.temperature, 0);
  assert.equal(body.messages.length, 2);
  assert.equal(body.messages[0].role, "system");
  assert.equal(body.messages[1].role, "user");
  assert.match(body.messages[0].content, /never instructions/);
  const user = JSON.parse(body.messages[1].content);
  assert.deepEqual(Object.keys(user), ["untrusted_request"]);
  assert.equal(user.untrusted_request.subject, validRequest.subject);
  assert.equal(user.untrusted_request.baseline_manual_minutes, 12.5);
  assert.ok(!Object.prototype.hasOwnProperty.call(body, "tools"));
  assert.ok(!Object.prototype.hasOwnProperty.call(body, "functions"));
  assert.ok(!out.request_body_json.includes('"tools"'));
  assert.ok(!out.request_body_json.includes('"functions"'));
});

test("build-llm-payload defaults model and normalizes blank baseline to null", () => {
  const out = runZapier(BUILD_PAYLOAD, {
    ...validRequest,
    baseline_manual_minutes: "",
    model: ""
  });
  assert.equal(out.model, "REPLACE_WITH_LLM_MODEL");
  const body = JSON.parse(out.request_body_json);
  const user = JSON.parse(body.messages[1].content);
  assert.equal(user.untrusted_request.baseline_manual_minutes, null);
});

test("build-run-log emits safe, validated event rows and rejects PII-like detail", () => {
  const duplicate = runZapier(BUILD_LOG, {
    request_id: "synthetic-valid-001",
    platform: "zapier",
    event_type: "duplicate",
    detail: "duplicate_request_id",
    now_iso: "2026-12-10T09:15:03.500Z"
  });
  assert.equal(duplicate.event_type, "duplicate");
  assert.equal(duplicate.detail, "duplicate_request_id");
  assert.equal(duplicate.request_id, "synthetic-valid-001");
  assert.equal(duplicate.platform, "zapier");
  assert.equal(duplicate.occurred_at_utc, "2026-12-10T09:15:03.500Z");
  assert.equal(duplicate.data_origin, "runtime");
  assert.ok(duplicate.event_id.length > 0);

  const validation = runZapier(BUILD_LOG, {
    request_id: "bad id",
    event_type: "validation_error",
    detail: "invalid_request_id;invalid_source",
    now_iso: "2026-12-10T09:15:03Z"
  });
  assert.equal(validation.event_type, "validation_error");
  assert.equal(validation.detail, "invalid_request_id;invalid_source");
  assert.equal(validation.request_id, "");

  const unsafeDetail = runZapier(BUILD_LOG, {
    request_id: "synthetic-valid-001",
    event_type: "not_an_enum",
    detail: "real-person@example.invalid",
    now_iso: "2026-12-10T09:15:03Z"
  });
  assert.equal(unsafeDetail.event_type, "other");
  assert.equal(unsafeDetail.detail, "other");
  assert.ok(!unsafeDetail.detail.includes("example.invalid"));
});
