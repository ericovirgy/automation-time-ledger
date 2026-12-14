import test from "node:test";
import assert from "node:assert/strict";
import { readJson, runZapier } from "./helpers.mjs";

const VALIDATE = "zapier/code/validate-and-normalize.js";
const validFixture = readJson("zapier/payloads/request-valid.json");

function validate(input) {
  return runZapier(VALIDATE, input);
}

test("valid request is normalized to UTC and returned field by field", () => {
  const result = validate(validFixture);
  assert.equal(result.valid, true);
  assert.equal(result.errors, "");
  assert.equal(result.request_id, "synthetic-valid-001");
  assert.equal(result.received_at, "2026-12-10T09:15:00Z");
  assert.equal(result.source, "manual_test");
  assert.equal(result.subject, validFixture.subject);
  assert.equal(result.message, validFixture.message);
  assert.equal(result.baseline_manual_minutes, 12.5);
  assert.equal(typeof result.started_at_ms, "number");
  const normalized = JSON.parse(result.normalized_json);
  assert.deepEqual(Object.keys(normalized).sort(), [
    "baseline_manual_minutes",
    "message",
    "received_at",
    "request_id",
    "source",
    "subject"
  ]);
  assert.equal(normalized.baseline_manual_minutes, 12.5);
});

test("non-UTC offset is converted to canonical UTC", () => {
  const result = validate({
    ...validFixture,
    request_id: "offset-check-1",
    received_at: "2026-12-10T11:30:00+02:00"
  });
  assert.equal(result.valid, true);
  assert.equal(result.received_at, "2026-12-10T09:30:00Z");
});

test("blank baseline values normalize to null while explicit zero stays zero", () => {
  const blank = validate({ ...validFixture, request_id: "baseline-blank", baseline_manual_minutes: "" });
  assert.equal(blank.valid, true);
  assert.equal(blank.baseline_manual_minutes, "");
  assert.equal(JSON.parse(blank.normalized_json).baseline_manual_minutes, null);

  const missing = validate({ ...validFixture, request_id: "baseline-missing", baseline_manual_minutes: undefined });
  assert.equal(missing.valid, true);
  assert.equal(JSON.parse(missing.normalized_json).baseline_manual_minutes, null);

  const zero = validate({ ...validFixture, request_id: "baseline-zero", baseline_manual_minutes: 0 });
  assert.equal(zero.valid, true);
  assert.equal(zero.baseline_manual_minutes, 0);
  assert.equal(JSON.parse(zero.normalized_json).baseline_manual_minutes, 0);

  const numericString = validate({ ...validFixture, request_id: "baseline-string", baseline_manual_minutes: " 12.5 " });
  assert.equal(numericString.valid, true);
  assert.equal(numericString.baseline_manual_minutes, 12.5);

  const max = validate({ ...validFixture, request_id: "baseline-max", baseline_manual_minutes: 240 });
  assert.equal(max.valid, true);
  assert.equal(max.baseline_manual_minutes, 240);
});

test("invalid baseline values are rejected without throwing", () => {
  for (const baseline of [-1, 241, "abc", true, false, "NaN", "Infinity", [], {}]) {
    const result = validate({ ...validFixture, request_id: "bad-baseline", baseline_manual_minutes: baseline });
    assert.equal(result.valid, false, "expected invalid for " + String(baseline));
    assert.equal(result.errors, "invalid_baseline");
    assert.equal(result.normalized_json, "");
    assert.equal(result.request_id, "");
  }
});

test("timestamp syntax matches the Python contract and rejects space/lowercase-z forms", () => {
  assert.equal(validate({ ...validFixture, received_at: "2026-12-10t09:15:00Z" }).valid, true);
  assert.equal(validate({ ...validFixture, received_at: "2026-12-10 09:15:00Z" }).errors, "invalid_received_at");
  assert.equal(validate({ ...validFixture, received_at: "2026-12-10T09:15:00z" }).errors, "invalid_received_at");
});

test("request_id pattern, source enum, timestamp timezone and text limits are enforced", () => {
  assert.equal(validate({ ...validFixture, request_id: " bad" }).errors, "invalid_request_id");
  assert.equal(validate({ ...validFixture, request_id: "a".repeat(101) }).errors, "invalid_request_id");
  assert.equal(validate({ ...validFixture, request_id: "a".repeat(100) }).valid, true);

  assert.equal(validate({ ...validFixture, received_at: "2026-12-10T09:15:00" }).errors, "invalid_received_at");
  assert.equal(validate({ ...validFixture, received_at: "2026-12-10" }).errors, "invalid_received_at");
  assert.equal(validate({ ...validFixture, received_at: "2026-02-30T09:15:00Z" }).errors, "invalid_received_at");
  assert.equal(validate({ ...validFixture, received_at: " 2026-12-10T09:15:00Z" }).errors, "invalid_received_at");
  assert.equal(validate({ ...validFixture, received_at: "2026-12-10T09:15:00+24:00" }).errors, "invalid_received_at");

  assert.equal(validate({ ...validFixture, source: "chat" }).errors, "invalid_source");
  assert.equal(validate({ ...validFixture, source: "FORM" }).errors, "invalid_source");
  for (const source of ["form", "email", "manual_test"]) {
    assert.equal(validate({ ...validFixture, request_id: "src-" + source, source }).valid, true);
  }

  assert.equal(validate({ ...validFixture, subject: "" }).errors, "invalid_subject");
  assert.equal(validate({ ...validFixture, subject: "   " }).errors, "invalid_subject");
  assert.equal(validate({ ...validFixture, subject: "a".repeat(301) }).errors, "invalid_subject");
  assert.equal(validate({ ...validFixture, subject: "a".repeat(300), request_id: "subject-300" }).valid, true);
  assert.equal(validate({ ...validFixture, message: "" }).errors, "invalid_message");
  assert.equal(validate({ ...validFixture, message: "a".repeat(5001) }).errors, "invalid_message");
  assert.equal(validate({ ...validFixture, message: "a".repeat(5000), request_id: "message-5000" }).valid, true);
  assert.equal(validate({ ...validFixture, message: "bad\u0000control" }).errors, "invalid_message");
});

test("all invalid payload fixtures are rejected with safe error codes", () => {
  const invalidFixtures = readJson("zapier/payloads/request-invalid.json");
  for (const fixture of invalidFixtures) {
    const result = validate(fixture);
    assert.equal(result.valid, false);
    assert.ok(result.errors.length > 0);
    assert.match(result.errors, /^[a-z_;]+$/);
    assert.equal(result.normalized_json, "");
  }
});

test("multiple validation errors are reported together as codes", () => {
  const result = validate({
    request_id: "bad id",
    received_at: "not-a-date",
    source: "chat",
    subject: "",
    message: "",
    baseline_manual_minutes: -5
  });
  assert.equal(result.valid, false);
  assert.equal(
    result.errors,
    "invalid_request_id;invalid_received_at;invalid_source;invalid_subject;invalid_message;invalid_baseline"
  );
});

test("inputData extra fields are ignored and never reflected into errors", () => {
  const result = validate({
    ...validFixture,
    request_id: "extra-field-parent",
    unexpected_extra: "synthetic-extra",
    source: "nope"
  });
  assert.equal(result.valid, false);
  assert.equal(result.errors, "invalid_source");
  assert.ok(!result.errors.includes("synthetic-extra"));
});
