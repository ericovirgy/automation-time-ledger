import test from "node:test";
import assert from "node:assert/strict";
import { readJson, runZapier } from "./helpers.mjs";

const WINDOW_SNIPPET = "zapier/code/weekly-window.js";
const METRICS_SNIPPET = "zapier/code/weekly-metrics.js";
const ledgerFixture = readJson("zapier/payloads/ledger-weekly.json");
const runLogFixture = readJson("zapier/payloads/run-log-weekly.json");
const windowFixture = readJson("zapier/payloads/weekly-window.json");

const START = windowFixture.week_start_utc;
const END = windowFixture.week_end_utc;
const GENERATED = "2026-12-14T07:00:00Z";

function metrics(overrides = {}) {
  return runZapier(METRICS_SNIPPET, {
    ledger_json: JSON.stringify(ledgerFixture),
    run_log_json: JSON.stringify(runLogFixture),
    window_start_utc: START,
    window_end_utc: END,
    generated_at_utc: GENERATED,
    ...overrides
  });
}

test("weekly window computes the previous complete ISO week in UTC", () => {
  const mondayMorning = runZapier(WINDOW_SNIPPET, {
    trigger_now_utc: "2026-12-14T07:00:00Z"
  });
  assert.equal(mondayMorning.week_start_utc, "2026-12-07T00:00:00Z");
  assert.equal(mondayMorning.week_end_utc, "2026-12-14T00:00:00Z");
  assert.equal(mondayMorning.generated_at_utc, "2026-12-14T07:00:00Z");
  assert.equal(mondayMorning.platform, "zapier");
  assert.equal(mondayMorning.data_origin, "runtime");

  const mondayMidnight = runZapier(WINDOW_SNIPPET, {
    trigger_now_utc: "2026-12-14T00:00:00Z"
  });
  assert.equal(mondayMidnight.week_start_utc, "2026-12-07T00:00:00Z");
  assert.equal(mondayMidnight.week_end_utc, "2026-12-14T00:00:00Z");

  const sundayNight = runZapier(WINDOW_SNIPPET, {
    trigger_now_utc: "2026-12-13T23:59:59Z"
  });
  assert.equal(sundayNight.week_start_utc, "2026-11-30T00:00:00Z");
  assert.equal(sundayNight.week_end_utc, "2026-12-07T00:00:00Z");

  const wednesday = runZapier(WINDOW_SNIPPET, {
    trigger_now_utc: "2026-12-09T15:00:00Z"
  });
  assert.equal(wednesday.week_start_utc, "2026-11-30T00:00:00Z");
  assert.equal(wednesday.week_end_utc, "2026-12-07T00:00:00Z");

  const fixtureResult = runZapier(WINDOW_SNIPPET, {
    trigger_now_utc: windowFixture.trigger_now_utc
  });
  assert.equal(fixtureResult.week_start_utc, windowFixture.week_start_utc);
  assert.equal(fixtureResult.week_end_utc, windowFixture.week_end_utc);
  assert.equal(fixtureResult.generated_at_utc, windowFixture.generated_at_utc);
});

test("weekly window rejects malformed trigger timestamps", () => {
  assert.throws(
    () => runZapier(WINDOW_SNIPPET, { trigger_now_utc: "2026-12-14T07:00:00" }),
    /invalid_trigger_now_utc/
  );
});

test("weekly metrics aggregate fixture ledger and duplicates with reconciliation OK", () => {
  const out = metrics();
  assert.equal(out.week_start_utc, START);
  assert.equal(out.week_end_utc, END);
  assert.equal(out.generated_at_utc, GENERATED);
  assert.equal(out.platform, "zapier");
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

test("empty weekly inputs return a zeroed OK report with blank success rate", () => {
  const out = metrics({ ledger_json: "[]", run_log_json: "[]" });
  assert.equal(out.total_requests, 0);
  assert.equal(out.processed_requests, 0);
  assert.equal(out.pending_requests, 0);
  assert.equal(out.successful_requests, 0);
  assert.equal(out.success_rate, "");
  assert.equal(out.human_review_requests, 0);
  assert.equal(out.duplicate_requests, 0);
  assert.equal(out.failed_requests, 0);
  assert.equal(out.retry_count, 0);
  assert.equal(out.automation_runtime_seconds_total, 0);
  assert.equal(out.baseline_total_minutes, 0);
  assert.equal(out.human_touch_total_minutes, 0);
  assert.equal(out.human_minutes_saved, 0);
  assert.equal(out.eligible_records, 0);
  assert.equal(out.excluded_records, 0);
  assert.equal(out.reconciliation_status, "OK");
  assert.equal(out.notes, "");
});

test("window boundaries are half-open [start, end) for ledger and duplicate events", () => {
  const rows = [
    {
      request_id: "at-start",
      data_origin: "runtime",
      processed_at_utc: START,
      status: "SUCCESS",
      needs_human_review: "No",
      baseline_manual_minutes: 4,
      human_touch_minutes: 1,
      automation_runtime_seconds: 1,
      retry_count: 0
    },
    {
      request_id: "at-end",
      data_origin: "runtime",
      processed_at_utc: END,
      status: "SUCCESS",
      needs_human_review: "No",
      baseline_manual_minutes: 4,
      human_touch_minutes: 1,
      automation_runtime_seconds: 1,
      retry_count: 0
    },
    {
      request_id: "before-start",
      data_origin: "runtime",
      processed_at_utc: "2026-12-06T23:59:59Z",
      status: "SUCCESS",
      needs_human_review: "No",
      baseline_manual_minutes: 4,
      human_touch_minutes: 1,
      automation_runtime_seconds: 1,
      retry_count: 0
    },
    {
      request_id: "after-end",
      data_origin: "runtime",
      processed_at_utc: "2026-12-14T00:00:01Z",
      status: "SUCCESS",
      needs_human_review: "No",
      baseline_manual_minutes: 4,
      human_touch_minutes: 1,
      automation_runtime_seconds: 1,
      retry_count: 0
    }
  ];
  const runLog = [
    { event_type: "duplicate", occurred_at_utc: START, data_origin: "runtime" },
    { event_type: "duplicate", occurred_at_utc: END, data_origin: "runtime" },
    { event_type: "duplicate", occurred_at_utc: "2026-12-06T23:59:59Z", data_origin: "runtime" },
    { event_type: "validation_error", occurred_at_utc: START, data_origin: "runtime" }
  ];
  const out = metrics({
    ledger_json: JSON.stringify(rows),
    run_log_json: JSON.stringify(runLog)
  });
  assert.equal(out.total_requests, 2);
  assert.equal(out.processed_requests, 1);
  assert.equal(out.pending_requests, 0);
  assert.equal(out.successful_requests, 1);
  assert.equal(out.duplicate_requests, 1);
  assert.equal(out.eligible_records, 1);
  assert.equal(out.excluded_records, 0);
  assert.equal(out.baseline_total_minutes, 4);
  assert.equal(out.human_touch_total_minutes, 1);
  assert.equal(out.human_minutes_saved, 3);
  assert.equal(out.success_rate, 1);
  assert.equal(out.reconciliation_status, "OK");
});

test("pending records are excluded from processed count and success rate stays blank", () => {
  const rows = [
    {
      request_id: "pending-1",
      data_origin: "runtime",
      processed_at_utc: "2026-12-08T10:00:00Z",
      status: "RETRYING",
      needs_human_review: "No",
      baseline_manual_minutes: 5,
      human_touch_minutes: "",
      automation_runtime_seconds: 1,
      retry_count: 2
    },
    {
      request_id: "pending-2",
      data_origin: "runtime",
      processed_at_utc: "2026-12-08T11:00:00Z",
      status: "PROCESSING",
      needs_human_review: "No",
      baseline_manual_minutes: "",
      human_touch_minutes: "",
      automation_runtime_seconds: "",
      retry_count: ""
    }
  ];
  const out = metrics({ ledger_json: JSON.stringify(rows), run_log_json: "[]" });
  assert.equal(out.total_requests, 2);
  assert.equal(out.processed_requests, 0);
  assert.equal(out.pending_requests, 2);
  assert.equal(out.successful_requests, 0);
  assert.equal(out.success_rate, "");
  assert.equal(out.failed_requests, 0);
  assert.equal(out.retry_count, 2);
  assert.equal(out.eligible_records, 0);
  assert.equal(out.excluded_records, 2);
  assert.equal(out.baseline_total_minutes, 0);
  assert.equal(out.human_touch_total_minutes, 0);
  assert.equal(out.human_minutes_saved, 0);
  assert.equal(out.reconciliation_status, "OK");
});

test("negative savings, explicit zeros and missing touch/baseline exclusions are preserved", () => {
  const rows = [
    {
      request_id: "negative-saving",
      data_origin: "runtime",
      processed_at_utc: "2026-12-08T10:00:00Z",
      status: "NEEDS_REVIEW",
      needs_human_review: "Yes",
      baseline_manual_minutes: 5,
      human_touch_minutes: 8,
      automation_runtime_seconds: "2.5",
      retry_count: "1"
    },
    {
      request_id: "zero-eligible",
      data_origin: "runtime",
      processed_at_utc: "2026-12-08T11:00:00Z",
      status: "SUCCESS",
      needs_human_review: "No",
      baseline_manual_minutes: 0,
      human_touch_minutes: 0,
      automation_runtime_seconds: 0,
      retry_count: 0
    },
    {
      request_id: "touch-missing",
      data_origin: "runtime",
      processed_at_utc: "2026-12-08T12:00:00Z",
      status: "SUCCESS",
      needs_human_review: "No",
      baseline_manual_minutes: 10,
      human_touch_minutes: "",
      automation_runtime_seconds: 1,
      retry_count: 0
    },
    {
      request_id: "baseline-missing",
      data_origin: "runtime",
      processed_at_utc: "2026-12-08T13:00:00Z",
      status: "SUCCESS",
      needs_human_review: "No",
      baseline_manual_minutes: null,
      human_touch_minutes: 4,
      automation_runtime_seconds: 1,
      retry_count: 0
    }
  ];
  const out = metrics({ ledger_json: JSON.stringify(rows), run_log_json: "[]" });
  assert.equal(out.total_requests, 4);
  assert.equal(out.processed_requests, 4);
  assert.equal(out.successful_requests, 3);
  assert.equal(out.human_review_requests, 1);
  assert.equal(out.eligible_records, 2);
  assert.equal(out.excluded_records, 2);
  assert.equal(out.baseline_total_minutes, 5);
  assert.equal(out.human_touch_total_minutes, 8);
  assert.equal(out.human_minutes_saved, -3);
  assert.equal(out.automation_runtime_seconds_total, 4.5);
  assert.equal(out.retry_count, 1);
  assert.equal(out.reconciliation_status, "OK");
});

test("malformed ledger timestamps fail explicitly instead of dropping rows", () => {
  const rows = [
    {
      request_id: "valid",
      data_origin: "runtime",
      processed_at_utc: "2026-12-08T10:00:00Z",
      status: "SUCCESS",
      needs_human_review: "No",
      baseline_manual_minutes: 2,
      human_touch_minutes: 1,
      automation_runtime_seconds: 1,
      retry_count: 0
    },
    {
      request_id: "bad-ts",
      data_origin: "runtime",
      processed_at_utc: "not-a-timestamp",
      status: "SUCCESS",
      needs_human_review: "No",
      baseline_manual_minutes: 9,
      human_touch_minutes: 1,
      automation_runtime_seconds: 1,
      retry_count: 0
    },
    {}
  ];
  assert.throws(
    () => metrics({ ledger_json: JSON.stringify(rows), run_log_json: "[]" }),
    /invalid_ledger_timestamp/
  );
});

test("blank rows are ignored and invalid status or timing values fail explicitly", () => {
  const blankRowOut = metrics({
    ledger_json: JSON.stringify([{}, { request_id: "", processed_at_utc: "", status: "" }]),
    run_log_json: "[]"
  });
  assert.equal(blankRowOut.total_requests, 0);
  assert.equal(blankRowOut.reconciliation_status, "OK");

  const base = {
    request_id: "bad",
    data_origin: "runtime",
    processed_at_utc: "2026-12-08T10:00:00Z",
    status: "SUCCESS",
    needs_human_review: "No",
    baseline_manual_minutes: 2,
    human_touch_minutes: 1,
    automation_runtime_seconds: 1,
    retry_count: 0
  };
  for (const [override, expectedError] of [
    [{ data_origin: "" }, /invalid_data_origin/],
    [{ data_origin: "runtme" }, /invalid_data_origin/],
    [{ data_origin: undefined }, /invalid_data_origin/],
    [{ status: "" }, /invalid_ledger_status/],
    [{ status: "UNKNOWN" }, /invalid_ledger_status/],
    [{ baseline_manual_minutes: -1 }, /invalid_baseline_manual_minutes/],
    [{ baseline_manual_minutes: 241 }, /invalid_baseline_manual_minutes/],
    [{ baseline_manual_minutes: "not-a-number" }, /invalid_baseline_manual_minutes/],
    [{ human_touch_minutes: -1 }, /invalid_human_touch_minutes/],
    [{ human_touch_minutes: 1441 }, /invalid_human_touch_minutes/],
    [{ automation_runtime_seconds: -1 }, /invalid_automation_runtime_seconds/],
    [{ retry_count: 1.5 }, /invalid_retry_count/]
  ]) {
    assert.throws(
      () => metrics({ ledger_json: JSON.stringify([{ ...base, ...override }]), run_log_json: "[]" }),
      expectedError
    );
  }
});

test("invalid JSON or invalid weekly windows fail explicitly", () => {
  assert.throws(
    () => metrics({ ledger_json: "{not json" }),
    /invalid_ledger_json/
  );
  assert.throws(
    () => metrics({ ledger_json: "{\"request_id\":\"single-object\"}" }),
    /invalid_ledger_json/
  );
  assert.throws(
    () => metrics({ run_log_json: "not json" }),
    /invalid_run_log_json/
  );
  assert.throws(
    () => metrics({ window_start_utc: END, window_end_utc: START }),
    /invalid_weekly_window/
  );
  assert.throws(
    () => metrics({ window_start_utc: "2026-12-07T00:00:00" }),
    /invalid_weekly_window/
  );
  assert.throws(
    () => metrics({ generated_at_utc: "bad" }),
    /invalid_generated_at/
  );
});

test("weekly metrics accepts already-parsed arrays and metadata overrides", () => {
  const out = runZapier(METRICS_SNIPPET, {
    ledger_json: ledgerFixture,
    run_log_json: runLogFixture,
    window_start_utc: START,
    window_end_utc: END,
    generated_at_utc: GENERATED,
    platform: "n8n",
    data_origin: "runtime"
  });
  assert.equal(out.platform, "n8n");
  assert.equal(out.data_origin, "runtime");
  assert.equal(out.reconciliation_status, "OK");
  assert.equal(out.human_minutes_saved, 7);
});

test("weekly metrics filters data_origin and never mixes synthetic demo rows or events", () => {
  const mixedLedger = [
    ...ledgerFixture,
    {
      ...ledgerFixture[0],
      request_id: "demo-synthetic",
      baseline_manual_minutes: 100,
      human_touch_minutes: 1,
      data_origin: "synthetic_demo"
    }
  ];
  const mixedRunLog = [
    ...runLogFixture,
    {
      event_id: "evt-demo-dup",
      occurred_at_utc: "2026-12-08T08:00:00Z",
      request_id: "demo-synthetic",
      platform: "demo_stub",
      event_type: "duplicate",
      detail: "SYNTHETIC_DEMO existing_record",
      data_origin: "synthetic_demo"
    }
  ];
  const runtime = metrics({
    ledger_json: JSON.stringify(mixedLedger),
    run_log_json: JSON.stringify(mixedRunLog),
    data_origin: "runtime"
  });
  assert.equal(runtime.total_requests, 6);
  assert.equal(runtime.duplicate_requests, 1);
  assert.equal(runtime.human_minutes_saved, 7);

  const synthetic = metrics({
    ledger_json: JSON.stringify(mixedLedger),
    run_log_json: JSON.stringify(mixedRunLog),
    data_origin: "synthetic_demo"
  });
  assert.equal(synthetic.total_requests, 2);
  assert.equal(synthetic.duplicate_requests, 1);
  assert.equal(synthetic.eligible_records, 1);
  assert.equal(synthetic.human_minutes_saved, 99);
  assert.equal(synthetic.reconciliation_status, "OK");
});
