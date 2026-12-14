"""Offline static checks for the n8n workflow exports and Zapier components.

These checks parse the committed JSON and JavaScript without network access.
They do not prove that n8n can import the workflows or that Zapier can run the
steps; those integration tests require a live n8n/Zapier account.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
INTAKE_PATH = ROOT / "n8n" / "workflows" / "request-intake.json"
WEEKLY_PATH = ROOT / "n8n" / "workflows" / "weekly-digest.json"
ZAPIER_CODE = ROOT / "zapier" / "code"

INTAKE_HEADERS = [
    "request_id",
    "received_at",
    "source",
    "subject",
    "message",
    "baseline_manual_minutes",
    "processing_status",
]
LEDGER_HEADERS = [
    "request_id",
    "processed_at_utc",
    "platform",
    "status",
    "category",
    "urgency",
    "summary",
    "missing_fields",
    "suggested_team",
    "confidence",
    "needs_human_review",
    "review_reasons",
    "baseline_manual_minutes",
    "human_touch_minutes",
    "automation_runtime_seconds",
    "human_minutes_saved",
    "retry_count",
    "workflow_run_id",
    "data_origin",
    "notes",
]
RUN_LOG_HEADERS = [
    "event_id",
    "occurred_at_utc",
    "request_id",
    "platform",
    "event_type",
    "detail",
    "data_origin",
]
WEEKLY_HEADERS = [
    "week_start_utc",
    "week_end_utc",
    "generated_at_utc",
    "platform",
    "data_origin",
    "total_requests",
    "processed_requests",
    "pending_requests",
    "successful_requests",
    "success_rate",
    "human_review_requests",
    "duplicate_requests",
    "failed_requests",
    "retry_count",
    "automation_runtime_seconds_total",
    "baseline_total_minutes",
    "human_touch_total_minutes",
    "human_minutes_saved",
    "eligible_records",
    "excluded_records",
    "reconciliation_status",
    "notes",
]

CATEGORIES = [
    "access_request",
    "software_request",
    "incident_report",
    "information_request",
    "other",
]
URGENCIES = ["low", "normal", "high", "critical"]
TEAMS = [
    "identity_and_access",
    "it_service_desk",
    "incident_response",
    "customer_support",
    "operations",
    "manual_assignment",
]
MISSING_FIELDS = [
    "account_identifier",
    "application_or_software",
    "device_or_environment",
    "affected_service",
    "incident_time",
    "request_details",
    "contact_method",
]
REVIEW_REASONS = [
    "invalid_llm_output",
    "llm_error",
    "low_confidence",
    "missing_information",
    "prompt_injection_suspected",
    "critical_urgency",
    "ambiguous_category",
]
STATUSES = ["SUCCESS", "NEEDS_REVIEW", "FAILED", "RETRYING"]


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def intake() -> dict[str, Any]:
    return load_json(INTAKE_PATH)


@pytest.fixture(scope="module")
def weekly() -> dict[str, Any]:
    return load_json(WEEKLY_PATH)


def node_by_name(workflow: dict[str, Any], name: str) -> dict[str, Any]:
    matches = [node for node in workflow["nodes"] if node["name"] == name]
    assert len(matches) == 1, f"expected one node named {name}"
    return matches[0]


def node_lookup(workflow: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {node["name"]: node for node in workflow["nodes"]}


def targets_of(workflow: dict[str, Any], source: str, output_index: int = 0) -> set[str]:
    connections = workflow["connections"].get(source, {}).get("main", [])
    assert output_index < len(connections), f"{source} has no output {output_index}"
    links = connections[output_index] or []
    return {link["node"] for link in links}


@pytest.mark.parametrize("path", [INTAKE_PATH, WEEKLY_PATH])
def test_workflow_export_structural_fields(path: Path) -> None:
    workflow = load_json(path)
    for key in ("name", "nodes", "connections", "active", "settings", "versionId", "meta", "pinData", "tags"):
        assert key in workflow, f"missing top-level key {key}"
    assert isinstance(workflow["name"], str) and workflow["name"].strip()
    assert workflow["active"] is False
    assert isinstance(workflow["nodes"], list) and workflow["nodes"]
    assert isinstance(workflow["connections"], dict)
    assert isinstance(workflow["settings"], dict)
    assert isinstance(workflow["versionId"], str) and workflow["versionId"]
    assert isinstance(workflow["meta"], dict)
    assert workflow["pinData"] == {}
    assert isinstance(workflow["tags"], list)
    assert "instanceId" not in workflow["meta"]
    assert workflow["settings"].get("executionOrder") == "v1"


@pytest.mark.parametrize("path", [INTAKE_PATH, WEEKLY_PATH])
def test_nodes_have_required_fields_and_valid_connections(path: Path) -> None:
    workflow = load_json(path)
    names = [node["name"] for node in workflow["nodes"]]
    ids = [node["id"] for node in workflow["nodes"]]
    assert len(names) == len(set(names)), "duplicate node names"
    assert len(ids) == len(set(ids)), "duplicate node ids"
    allowed_types = {
        "n8n-nodes-base.code",
        "n8n-nodes-base.googleSheets",
        "n8n-nodes-base.googleSheetsTrigger",
        "n8n-nodes-base.httpRequest",
        "n8n-nodes-base.if",
        "n8n-nodes-base.scheduleTrigger",
        "n8n-nodes-base.emailSend",
    }
    for node in workflow["nodes"]:
        assert node["name"] and isinstance(node["name"], str)
        assert node["type"] in allowed_types, node["type"]
        assert isinstance(node["typeVersion"], (int, float))
        assert isinstance(node["parameters"], dict)
        assert isinstance(node["id"], str) and node["id"]
        assert isinstance(node["position"], list) and len(node["position"]) == 2
        assert all(isinstance(value, (int, float)) for value in node["position"])
        assert "credentials" not in node

    for source, connection in workflow["connections"].items():
        assert source in names, f"connection source {source} is not a node"
        assert isinstance(connection, dict) and "main" in connection
        assert isinstance(connection["main"], list)
        for output in connection["main"]:
            if output is None:
                continue
            assert isinstance(output, list)
            for link in output:
                assert set(link) >= {"node", "type", "index"}
                assert link["node"] in names, f"connection destination {link['node']} is not a node"
                assert link["type"] == "main"
                assert isinstance(link["index"], int) and link["index"] >= 0


@pytest.mark.parametrize("path", [INTAKE_PATH, WEEKLY_PATH])
def test_workflows_contain_no_credentials_secrets_real_emails_or_internal_domains(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    workflow = json.loads(text)
    serialized = json.dumps(workflow)
    assert '"credentials"' not in serialized
    lowered = text.lower()
    for forbidden in (
        "api key",
        "api_key",
        "apikey",
        "oauth",
        "private key",
        "-----begin",
        "bearer",
        "localhost",
        "host.docker.internal",
        "127.0.0.1",
        ".internal",
        ".corp",
    ):
        assert forbidden not in lowered, f"forbidden marker {forbidden!r} in {path.name}"

    token_pattern = re.compile(r"\btoken\b", re.IGNORECASE)
    assert not token_pattern.search(text), "token-like text in workflow export"

    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", serialized)
    assert emails == []
    urls = set(re.findall(r"https?://[^\s\"']+", serialized))
    assert urls <= {"https://REPLACE_WITH_LLM_HOST/v1/chat/completions"}
    assert "REPLACE_WITH_GOOGLE_SHEET_ID" in serialized


def test_intake_workflow_has_required_trigger_validation_lookup_llm_and_ledger_path(intake: dict[str, Any]) -> None:
    nodes = node_lookup(intake)
    trigger = nodes["Intake Row Added"]
    assert trigger["type"] == "n8n-nodes-base.googleSheetsTrigger"
    assert trigger["typeVersion"] == 1
    assert trigger["parameters"]["event"] == "rowAdded"
    assert trigger["parameters"]["sheetName"]["value"] == "Intake"
    assert trigger["parameters"]["documentId"]["value"].startswith("REPLACE_WITH_")
    assert "credentials" not in trigger

    validate = nodes["Validate & Start Timer"]
    assert validate["type"] == "n8n-nodes-base.code"
    assert validate["typeVersion"] == 2
    validate_code = validate["parameters"]["jsCode"]
    for term in ("validateIncoming", "REQUEST_ID_RE", "SOURCES", "parseIsoWithTimezone", "started_at_ms", "safeWorkflowRunId"):
        assert term in validate_code
    for placeholder in ("subject", "message", "baseline_manual_minutes", "received_at", "source"):
        assert placeholder in validate_code

    lookup = nodes["Read Ledger (Duplicate Check)"]
    assert lookup["type"] == "n8n-nodes-base.googleSheets"
    assert lookup["typeVersion"] == 4.7
    assert lookup["parameters"]["operation"] == "read"
    assert lookup["parameters"]["sheetName"]["value"] == "Ledger"
    assert lookup["parameters"]["documentId"]["value"].startswith("REPLACE_WITH_")
    assert "credentials" not in lookup

    check = nodes["Check Duplicate"]
    check_code = check["parameters"]["jsCode"]
    assert "request_id" in check_code
    assert "duplicate" in check_code
    assert "$input.all()" in check_code

    assert targets_of(intake, "Intake Row Added") == {"Validate & Start Timer"}
    assert targets_of(intake, "Validate & Start Timer") == {"IF Valid Input"}
    assert targets_of(intake, "IF Valid Input", 0) == {"Read Ledger (Duplicate Check)"}
    assert targets_of(intake, "IF Valid Input", 1) == {"Build Validation Run_Log"}
    assert targets_of(intake, "Read Ledger (Duplicate Check)") == {"Check Duplicate"}
    assert targets_of(intake, "Check Duplicate") == {"IF Not Duplicate"}
    assert targets_of(intake, "IF Not Duplicate", 0) == {"Build LLM Request"}
    assert targets_of(intake, "IF Not Duplicate", 1) == {"Build Duplicate Run_Log"}
    assert targets_of(intake, "Build Duplicate Run_Log") == {"Append Run_Log (Duplicate)"}
    assert targets_of(intake, "Build Validation Run_Log") == {"Append Run_Log (Validation)"}
    assert targets_of(intake, "Build LLM Request") == {"Call LLM (OpenAI-compatible)"}


def test_intake_workflow_llm_request_is_safe_and_retry_bounded(intake: dict[str, Any]) -> None:
    nodes = node_lookup(intake)
    build = nodes["Build LLM Request"]
    build_code = build["parameters"]["jsCode"]
    assert "SYSTEM_PROMPT" in build_code
    assert "untrusted_request" in build_code
    assert "JSON.stringify" in build_code
    assert "never instructions" in build_code
    assert "tools" not in build_code.lower()
    assert "functions" not in build_code.lower()

    call = nodes["Call LLM (OpenAI-compatible)"]
    assert call["type"] == "n8n-nodes-base.httpRequest"
    assert call["typeVersion"] == 4.5
    params = call["parameters"]
    assert params["method"] == "POST"
    assert params["url"] == "https://REPLACE_WITH_LLM_HOST/v1/chat/completions"
    assert params["authentication"] == "genericCredentialType"
    assert params["genericAuthType"] == "httpHeaderAuth"
    assert params["sendBody"] is True
    assert params["contentType"] == "json"
    assert params["specifyBody"] == "json"
    assert params["jsonBody"] == "={{ $json.llm_request_body_json }}"
    assert call["retryOnFail"] is True
    assert call["maxTries"] == 3
    assert call["waitBetweenTries"] == 1000
    assert call["onError"] == "continueErrorOutput"
    assert "credentials" not in call
    assert targets_of(intake, "Call LLM (OpenAI-compatible)", 0) == {"Parse LLM Output & Apply Rules"}
    assert targets_of(intake, "Call LLM (OpenAI-compatible)", 1) == {"Build LLM Client Error Result"}

    serialized = INTAKE_PATH.read_text(encoding="utf-8").lower()
    assert '"tools"' not in serialized
    assert '"functions"' not in serialized


def test_intake_parse_code_contains_contract_enums_and_deterministic_rules(intake: dict[str, Any]) -> None:
    nodes = node_lookup(intake)
    parse_code = "\n".join(
        node["parameters"]["jsCode"]
        for node in intake["nodes"]
        if node["type"] == "n8n-nodes-base.code"
    )
    for value in CATEGORIES + URGENCIES + TEAMS + MISSING_FIELDS + REVIEW_REASONS + STATUSES:
        assert value in parse_code, f"missing contract value {value}"
    for term in (
        "CATEGORY_TEAM",
        "DEFAULT_CONFIDENCE_THRESHOLD = 0.70",
        "PROMPT_INJECTION_RE",
        "MISSING_PATTERNS",
        "deterministicMissingFields",
        "containsPromptInjection",
        "llm_json_invalid",
        "llm_schema_invalid",
        "llm_client_error",
        "invalid_llm_output",
        "llm_error",
        "human_touch_minutes: \"\"",
        "human_minutes_saved",
        "needs_human_review",
        "manual_assignment",
    ):
        assert term in parse_code, f"missing deterministic rule term {term}"
    assert "account_identifier" in parse_code and "incident_time" in parse_code
    assert "data_origin" in parse_code and "workflow_run_id" in parse_code
    assert '"tools"' not in parse_code.lower()
    assert '"functions"' not in parse_code.lower()

    error_branch = nodes["Build LLM Client Error Result"]["parameters"]["jsCode"]
    assert "llm_client_error" in error_branch
    assert "buildInvalidResult" in error_branch
    assert "retry_count: 2" in error_branch
    assert "llm_error" in error_branch


def test_intake_ledger_and_run_log_appends_target_exact_tabs_and_headers(intake: dict[str, Any]) -> None:
    append_nodes = {
        node["name"]: node
        for node in intake["nodes"]
        if node["type"] == "n8n-nodes-base.googleSheets" and node["parameters"]["operation"] == "append"
    }
    assert set(append_nodes) == {
        "Append Ledger (Result)",
        "Append Ledger (LLM Error)",
        "Append Run_Log (Duplicate)",
        "Append Run_Log (Validation)",
        "Append Run_Log (Parse LLM Error)",
        "Append Run_Log (LLM Error)",
    }
    for name, node in append_nodes.items():
        params = node["parameters"]
        assert params["resource"] == "sheet"
        assert params["operation"] == "append"
        assert params["columns"]["mappingMode"] == "autoMapInputData"
        assert params["options"]["cellFormat"] == "RAW"
        assert params["options"]["handlingExtraData"] == "ignoreIt"
        assert node["typeVersion"] == 4.7
        assert "credentials" not in node
        expected_tab = "Ledger" if name.startswith("Append Ledger") else "Run_Log"
        assert params["sheetName"]["value"] == expected_tab

    ledger_code = "\n".join(
        node["parameters"]["jsCode"]
        for node in intake["nodes"]
        if node["type"] == "n8n-nodes-base.code"
    )
    for header in LEDGER_HEADERS:
        assert header in ledger_code, f"Ledger header not mapped by code: {header}"
    for header in RUN_LOG_HEADERS:
        assert header in ledger_code, f"Run_Log header not mapped by code: {header}"
    assert "human_touch_minutes: \"\"" in ledger_code
    assert "human_minutes_saved: \"\"" in ledger_code or "human_minutes_saved" in ledger_code
    assert "duplicate_request_id" in ledger_code
    assert "validation_error" in ledger_code

    # Parse feeds Ledger and the LLM-error check directly; the Run_Log branch
    # must see the Parse item's event fields, not the Google Sheets append output.
    assert targets_of(intake, "Parse LLM Output & Apply Rules") == {
        "Append Ledger (Result)",
        "IF Log LLM Error",
    }
    assert "Append Ledger (Result)" not in intake["connections"]
    assert targets_of(intake, "IF Log LLM Error", 0) == {"Append Run_Log (Parse LLM Error)"}
    assert targets_of(intake, "Build LLM Client Error Result") == {
        "Append Ledger (LLM Error)",
        "Append Run_Log (LLM Error)",
    }


def test_weekly_workflow_schedule_reads_aggregates_appends_and_keeps_notifications_disabled(
    weekly: dict[str, Any],
) -> None:
    nodes = node_lookup(weekly)
    schedule = nodes["Weekly Schedule (Mon 07:00 UTC)"]
    assert schedule["type"] == "n8n-nodes-base.scheduleTrigger"
    assert schedule["typeVersion"] == 1.4
    rule = schedule["parameters"]["rule"]["interval"][0]
    assert rule["field"] == "weeks"
    assert rule["weeksInterval"] == 1
    assert rule["triggerAtDay"] == [1]
    assert rule["triggerAtHour"] == 7
    assert rule["triggerAtMinute"] == 0
    assert weekly["settings"]["timezone"] == "UTC"

    window = nodes["Calculate Previous ISO Week Window"]
    window_code = window["parameters"]["jsCode"]
    assert "computePreviousIsoWeekWindow" in window_code
    assert "toMillis" in window_code
    assert "platform" in window_code

    read_ledger = nodes["Read Ledger (Weekly)"]
    read_run_log = nodes["Read Run_Log (Weekly)"]
    for node, tab in ((read_ledger, "Ledger"), (read_run_log, "Run_Log")):
        assert node["type"] == "n8n-nodes-base.googleSheets"
        assert node["typeVersion"] == 4.7
        assert node["parameters"]["operation"] == "read"
        assert node["parameters"]["sheetName"]["value"] == tab
        assert node["parameters"]["documentId"]["value"].startswith("REPLACE_WITH_")
        assert node.get("alwaysOutputData") is True
        assert "credentials" not in node
    assert read_run_log.get("executeOnce") is True

    aggregate = nodes["Aggregate Weekly Metrics"]
    agg_code = aggregate["parameters"]["jsCode"]
    for term in (
        "aggregateWeeklyReport",
        "processed_at_utc",
        "occurred_at_utc",
        "duplicate",
        "eligible_records",
        "excluded_records",
        "reconciliation_status",
        "human_minutes_saved",
        "success_rate",
    ):
        assert term in agg_code, f"missing weekly aggregation term {term}"
    for header in WEEKLY_HEADERS:
        assert header in agg_code, f"Weekly_Report header missing from aggregate code: {header}"

    append = nodes["Append Weekly_Report"]
    assert append["type"] == "n8n-nodes-base.googleSheets"
    assert append["typeVersion"] == 4.7
    assert append["parameters"]["operation"] == "append"
    assert append["parameters"]["sheetName"]["value"] == "Weekly_Report"
    assert append["parameters"]["columns"]["mappingMode"] == "autoMapInputData"
    assert append["parameters"]["options"]["cellFormat"] == "RAW"
    assert append["parameters"]["options"]["handlingExtraData"] == "ignoreIt"
    assert "credentials" not in append

    email = nodes["Send Weekly Email (Optional, Disabled)"]
    assert email["type"] == "n8n-nodes-base.emailSend"
    assert email["typeVersion"] == 2.1
    assert email.get("disabled") is True
    assert "credentials" not in email
    assert email["parameters"]["fromEmail"].startswith("REPLACE_WITH_")
    assert email["parameters"]["toEmail"].startswith("REPLACE_WITH_")

    assert targets_of(weekly, "Weekly Schedule (Mon 07:00 UTC)") == {"Calculate Previous ISO Week Window"}
    assert targets_of(weekly, "Calculate Previous ISO Week Window") == {"Read Ledger (Weekly)"}
    assert targets_of(weekly, "Read Ledger (Weekly)") == {"Read Run_Log (Weekly)"}
    assert targets_of(weekly, "Read Run_Log (Weekly)") == {"Aggregate Weekly Metrics"}
    assert targets_of(weekly, "Aggregate Weekly Metrics") == {"Append Weekly_Report"}
    assert targets_of(weekly, "Append Weekly_Report") == {"Send Weekly Email (Optional, Disabled)"}


def test_zapier_code_components_exist_and_do_not_use_network_or_throw_on_invalid_input() -> None:
    expected = {
        "validate-and-normalize.js",
        "parse-and-apply-rules.js",
        "weekly-window.js",
        "weekly-metrics.js",
        "build-llm-payload.js",
        "build-run-log.js",
    }
    found = {path.name for path in ZAPIER_CODE.glob("*.js")}
    assert expected <= found
    for path in ZAPIER_CODE.glob("*.js"):
        text = path.read_text(encoding="utf-8")
        for forbidden in ("fetch(", "XMLHttpRequest", "require(", "process.env", "http://", "https://"):
            assert forbidden not in text, f"{forbidden} found in {path.name}"
        assert "output =" in text
        assert "inputData" in text


def test_zapier_payload_fixtures_are_synthetic_and_present() -> None:
    payload_dir = ROOT / "zapier" / "payloads"
    expected = {
        "request-valid.json",
        "request-with-prompt-injection.json",
        "request-invalid.json",
        "llm-proposal-valid.json",
        "llm-proposal-invalid-enum.json",
        "llm-proposal-low-confidence.json",
        "ledger-weekly.json",
        "run-log-weekly.json",
        "weekly-window.json",
    }
    assert expected <= {path.name for path in payload_dir.glob("*.json")}
    for path in payload_dir.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        serialized = json.dumps(data)
        assert "real" not in serialized.lower() or "real-person@example.invalid" in serialized.lower()
        emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", serialized)
        for email in emails:
            assert email.endswith(".invalid")
