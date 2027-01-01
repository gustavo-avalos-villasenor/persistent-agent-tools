"""Validate and register AI-designed deterministic tools from a tiny safe DSL.

The candidate artifact is declarative JSON, not executable source. The runtime
implements a small allowlisted operation set and rejects other candidate shapes.
The candidate JSON is AI-authored at design time; this module does not call an
LLM or claim autonomous synthesis.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from prototype.adapt_synthetic import ContractError, FakeWebApp

ROOT = Path(__file__).resolve().parent
TASK_PATH = ROOT / "deterministic_tool_task.json"
CASE_PATH = ROOT / "deterministic_tool_regression_cases.json"
CANDIDATE_PATHS = (
    ROOT / "tool_candidate_v1.json", ROOT / "tool_candidate_v2.json",
    ROOT / "tool_batch_candidate_v1.json", ROOT / "tool_batch_candidate_v2.json",
    ROOT / "tool_document_candidate_v1.json", ROOT / "tool_document_candidate_v2.json",
)
SUPPORTED_TOP_LEVEL = {"candidate_id", "task_id", "artifact_version", "app_schema",
                       "application_id", "input_fields", "operation"}

# Public synthetic adapter contracts supplied to the design step. These describe
# available operation semantics; task-specific expected outputs remain separate.
OPERATION_CATALOG_VERSION = "synthetic-adapter-operations-0.1"
OPERATION_CATALOG: dict[str, dict[str, dict[str, Any]]] = {
    "crm_synth": {
        "create_record": {
            "input_fields": ["$id_field", "status"],
            "bindings": {"identifier": "$id_field", "status": "status"},
            "effect": "Create one customer record. Reject duplicate identifiers and invalid statuses.",
            "result": "The created customer record, with canonical identifier and status fields.",
        },
        "create_customer": {
            "input_fields": ["$id_field", "name", "email", "city", "status"],
            "bindings": {"identifier": "$id_field", "name": "name", "email": "email",
                         "city": "city", "status": "status"},
            "effect": "Create one customer record with all supplied fields. Reject duplicate identifiers and invalid statuses.",
            "result": "The created customer record with canonical customer_id, name, email, city, and status fields.",
        },
        "update_customer": {
            "input_fields": ["$id_field", "city"],
            "bindings": {"identifier": "$id_field", "city": "city"},
            "effect": "Replace the city of one existing customer; reject an unknown customer.",
            "result": "Before and after customer records.",
        },
        "create_batch": {
            "input_fields": ["records"],
            "bindings": {"identifier": "$id_field", "status": "status"},
            "effect": "Create a non-empty batch after validating every row and identifier; reject duplicates before writing.",
            "result": "The created customer records.",
        },
    },
    "docs_synth": {
        "submit_document": {
            "input_fields": ["$id_field", "owner_customer_id", "classification"],
            "bindings": {"identifier": "$id_field", "owner": "owner_customer_id",
                         "classification": "classification"},
            "effect": "Submit one document for an existing CRM customer; reject unknown owners and duplicate identifiers.",
            "result": "The submitted document record with canonical document_id, owner, classification, status, and audit sequence.",
        },
        "update_document": {
            "input_fields": ["$id_field", "classification"],
            "bindings": {"identifier": "$id_field", "classification": "classification"},
            "effect": "Replace the classification of one existing document and increment its audit sequence; reject an unknown document.",
            "result": "The updated document record with its owner, status, and incremented audit sequence.",
        },
    },
}
def operation_catalog_for_application(application_id: str,
                                      app_schema: dict[str, Any]) -> dict[str, Any]:
    """Return all public operation contracts available for an app/schema."""
    raw_operations = OPERATION_CATALOG.get(application_id)
    if raw_operations is None:
        raise ContractError(f"no public operation catalog for application {application_id}")
    identifier = app_schema["fields"][0]
    resolve = lambda value: identifier if value == "$id_field" else value
    return {
        "catalog_version": OPERATION_CATALOG_VERSION,
        "application_id": application_id,
        "operations": [
            {"name": name,
             "input_fields": [resolve(value) for value in operation["input_fields"]],
             "bindings": {key: resolve(value) for key, value in operation["bindings"].items()},
             "effect": operation["effect"],
             "result": operation["result"]}
            for name, operation in raw_operations.items()
        ],
    }


class FakeDocumentApp:
    """Separate synthetic app used to check cross-application DSL reuse."""
    application_id = "docs_synth"

    def __init__(self, schema_version: int = 1):
        self.schema_version = schema_version
        self.records: dict[str, dict[str, str]] = {}
        self.known_customer_ids = {"C-001", "C-002"}

    def schema(self) -> dict[str, Any]:
        identifier = "document_id" if self.schema_version == 1 else "file_id"
        return {"version": self.schema_version,
                "fields": [identifier, "owner_customer_id", "classification"]}

    def submit_document(self, identifier_key: str, identifier: str,
                        owner_customer_id: str, classification: str) -> dict[str, str]:
        if identifier_key != self.schema()["fields"][0]:
            raise ContractError("document identifier does not match current schema")
        if not identifier or not owner_customer_id or not classification:
            raise ContractError("document identifier, owner, and classification are required")
        if owner_customer_id not in self.known_customer_ids:
            raise ContractError("document owner does not exist")
        if identifier in self.records:
            raise ContractError("duplicate document identifier")
        record = {identifier_key: identifier, "owner_customer_id": owner_customer_id,
                  "classification": classification}
        self.records[identifier] = record
        return dict(record)

    def snapshot(self) -> dict[str, dict[str, str]]:
        return json.loads(json.dumps(self.records))

    def restore(self, state: dict[str, dict[str, str]]) -> None:
        self.records = json.loads(json.dumps(state))


def _make_app(application_id: str, schema_version: int):
    if application_id == "crm_synth":
        return FakeWebApp(schema_version=schema_version)
    if application_id == "docs_synth":
        return FakeDocumentApp(schema_version=schema_version)
    raise ContractError("candidate application is not supported by this synthetic runtime")


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_candidate(candidate: Any, app: Any, task_id: str) -> None:
    """Reject unknown fields, operations, schemas, and executable-code payloads."""
    if not isinstance(candidate, dict) or set(candidate) != SUPPORTED_TOP_LEVEL:
        raise ContractError("candidate must contain exactly the supported declarative fields")
    if candidate["task_id"] != task_id or not isinstance(candidate["candidate_id"], str):
        raise ContractError("candidate task or identifier is invalid")
    if candidate["application_id"] != getattr(app, "application_id", None):
        raise ContractError("candidate application does not match the runtime")
    if type(candidate["artifact_version"]) is not int or candidate["artifact_version"] < 1:
        raise ContractError("candidate artifact_version must be a positive integer")
    schema = app.schema()
    if type(schema["version"]) is not int or schema["version"] not in (1, 2):
        raise ContractError("candidate targets an unsupported application schema version")
    if candidate["app_schema"] != schema:
        raise ContractError("candidate schema does not match the observed application")
    fields = schema["fields"]
    if (not isinstance(candidate["input_fields"], list)
            or any(not isinstance(field, str) for field in candidate["input_fields"])
            or len(set(candidate["input_fields"])) != len(candidate["input_fields"])):
        raise ContractError("candidate input fields must be a unique list of strings")
    name = candidate["operation"].get("name") if isinstance(candidate["operation"], dict) else None
    raw_contract = OPERATION_CATALOG.get(candidate["application_id"], {}).get(name or "")
    if raw_contract:
        identifier = fields[0]
        resolve = lambda value: identifier if value == "$id_field" else value
        expected_fields = [resolve(field) for field in raw_contract["input_fields"]]
        expected_bindings = {key: resolve(value) for key, value in raw_contract["bindings"].items()}
    else:
        expected_fields = None
        expected_bindings = None
    expected_operation = {"name": name, "bindings": expected_bindings}
    if candidate["input_fields"] != expected_fields or candidate["operation"] != expected_operation:
        raise ContractError("candidate operation is outside the deterministic runtime allowlist")


def execute_candidate(candidate: dict[str, Any], app: FakeWebApp,
                      payload: dict[str, Any], task_id: str) -> Any:
    """Interpret the validated DSL; candidate content is never executed as code."""
    validate_candidate(candidate, app, task_id)
    fields = candidate["input_fields"]
    if not isinstance(payload, dict) or set(payload) != set(fields):
        raise ContractError("payload keys do not match candidate input contract")
    bindings = candidate["operation"]["bindings"]
    if candidate["operation"]["name"] == "create_record":
        if any(not isinstance(payload[field], str) or not payload[field] for field in fields):
            raise ContractError("candidate accepts non-empty string values only")
        return app.create_record(bindings["identifier"], payload[bindings["identifier"]],
                                 payload[bindings["status"]])

    if candidate["operation"]["name"] == "create_customer":
        if any(not isinstance(payload[field], str) or not payload[field] for field in fields):
            raise ContractError("customer fields must be non-empty strings")
        return app.create_customer(
            bindings["identifier"], payload[bindings["identifier"]],
            payload[bindings["name"]], payload[bindings["email"]],
            payload[bindings["city"]], payload[bindings["status"]])

    if candidate["operation"]["name"] == "update_customer":
        if any(not isinstance(payload[field], str) or not payload[field] for field in fields):
            raise ContractError("customer update fields must be non-empty strings")
        return app.update_customer(bindings["identifier"], payload[bindings["identifier"]],
                                   payload[bindings["city"]])

    if candidate["operation"]["name"] == "submit_document":
        if any(not isinstance(payload[field], str) or not payload[field] for field in fields):
            raise ContractError("document values must be non-empty strings")
        return app.submit_document(bindings["identifier"], payload[bindings["identifier"]],
                                   payload[bindings["owner"]], payload[bindings["classification"]])

    if candidate["operation"]["name"] == "update_document":
        if any(not isinstance(payload[field], str) or not payload[field] for field in fields):
            raise ContractError("document update fields must be non-empty strings")
        return app.update_document(bindings["identifier"], payload[bindings["identifier"]],
                                   payload[bindings["classification"]])

    records = payload["records"]
    if not isinstance(records, list) or not records:
        raise ContractError("batch must contain at least one record")
    identifiers = []
    for record in records:
        if not isinstance(record, dict) or set(record) != set(app.schema()["fields"]):
            raise ContractError("every batch record must match the application schema exactly")
        if any(not isinstance(record[field], str) or not record[field]
               for field in app.schema()["fields"]):
            raise ContractError("batch record values must be non-empty strings")
        identifiers.append(record[bindings["identifier"]])
    if len(identifiers) != len(set(identifiers)) or any(key in app.records for key in identifiers):
        raise ContractError("batch contains duplicate or already-existing identifiers")
    before = app.snapshot()
    try:
        return [app.create_record(bindings["identifier"], record[bindings["identifier"]],
                                  record[bindings["status"]]) for record in records]
    except Exception:
        app.restore(before)
        raise


def evaluate_candidate(candidate: dict[str, Any], cases: list[dict[str, Any]],
                       task_id: str) -> dict[str, Any]:
    """Run separate post-authoring outputs/state checks and fail-closed probes."""
    errors: list[str] = []
    if not isinstance(cases, list) or not cases:
        return {"candidate_id": candidate.get("candidate_id") if isinstance(candidate, dict) else None,
                "positive_cases": 0, "positive_passes": 0, "invalid_input_probes": 0,
                "invalid_input_no_side_effect_passes": 0,
                "stale_schema_rejected_without_write": False, "passed": False,
                "errors": ["at least one regression case is required"]}
    if not isinstance(candidate, dict) or not isinstance(candidate.get("app_schema"), dict):
        return {"candidate_id": None, "positive_cases": len(cases), "positive_passes": 0,
                "invalid_input_probes": 0, "invalid_input_no_side_effect_passes": 0,
                "stale_schema_rejected_without_write": False, "passed": False,
                "errors": ["candidate or app schema is malformed"]}
    version = candidate["app_schema"].get("version")
    if type(version) is not int or version not in (1, 2):
        return {"candidate_id": candidate.get("candidate_id"), "positive_cases": len(cases),
                "positive_passes": 0, "invalid_input_probes": 0,
                "invalid_input_no_side_effect_passes": 0,
                "stale_schema_rejected_without_write": False, "passed": False,
                "errors": ["candidate targets an unsupported application schema version"]}
    try:
        app = _make_app(candidate.get("application_id"), version)
        validate_candidate(candidate, app, task_id)
    except (ContractError, TypeError, ValueError) as exc:
        return {"candidate_id": candidate.get("candidate_id"), "positive_cases": len(cases),
                "positive_passes": 0, "invalid_input_probes": 0,
                "invalid_input_no_side_effect_passes": 0,
                "stale_schema_rejected_without_write": False, "passed": False,
                "errors": [f"candidate contract rejected before evaluation: {exc}"]}
    positive_passes = 0
    for index, case in enumerate(cases):
        if not isinstance(case, dict) or type(case.get("schema_version")) is not int \
                or case["schema_version"] not in (1, 2):
            errors.append(f"case {index}: malformed or unsupported regression case")
            continue
        if case.get("candidate_id") != candidate.get("candidate_id"):
            errors.append(f"case {index}: candidate identifier mismatch")
            continue
        if case.get("application_id") != candidate.get("application_id"):
            errors.append(f"case {index}: application identifier mismatch")
            continue
        app = _make_app(case["application_id"], case["schema_version"])
        before = app.snapshot()
        try:
            result = execute_candidate(candidate, app, case["input"], task_id)
        except (ContractError, ValueError) as exc:
            errors.append(f"case {index}: unexpected rejection: {exc}")
            continue
        if result != case["expected_result"] or app.snapshot() != case["expected_state"]:
            errors.append(f"case {index}: exact output or final state mismatch")
            continue
        if before == app.snapshot():
            errors.append(f"case {index}: expected write did not change state")
            continue
        positive_passes += 1

    # Each probe uses a fresh app. Invalid inputs and stale schemas must be inert.
    probe_app = _make_app(candidate["application_id"], candidate["app_schema"]["version"])
    if candidate["operation"]["name"] in {"create_record", "submit_document"}:
        valid_payload = {field: f"probe-{field}" for field in candidate["input_fields"]}
    else:
        valid_payload = {"records": [{field: f"probe-{field}"
                                       for field in candidate["app_schema"]["fields"]}]}
    invalid_payloads = [
        {**valid_payload, "unexpected": "x"},
        {key: value for key, value in valid_payload.items()
         if key != candidate["input_fields"][0]},
        {**valid_payload, candidate["input_fields"][0]: 17},
    ]
    if candidate["operation"]["name"] == "create_batch":
        record = valid_payload["records"][0]
        invalid_payloads.extend([
            {"records": []},
            {"records": [{candidate["app_schema"]["fields"][0]: "missing-status"}]},
            {"records": [record, dict(record)]},
        ])
    elif candidate["operation"]["name"] == "submit_document":
        invalid_payloads.append({**valid_payload, "owner_customer_id": "UNKNOWN-CUSTOMER"})
    no_side_effect_probes = 0
    for index, invalid in enumerate(invalid_payloads):
        before = probe_app.snapshot()
        try:
            execute_candidate(candidate, probe_app, invalid, task_id)
        except ContractError:
            if probe_app.snapshot() == before:
                no_side_effect_probes += 1
            else:
                errors.append(f"invalid-input probe {index}: state changed before rejection")
        else:
            errors.append(f"invalid-input probe {index}: invalid payload was accepted")

    stale_app = _make_app(candidate["application_id"], candidate["app_schema"]["version"])
    stale_before = stale_app.snapshot()
    stale_app.schema_version = 2 if stale_app.schema_version == 1 else 1
    if candidate["operation"]["name"] in {"create_record", "submit_document"}:
        stale_payload = {field: f"stale-{field}" for field in candidate["input_fields"]}
    else:
        stale_payload = {"records": [{field: f"stale-{field}"
                                       for field in candidate["app_schema"]["fields"]}]}
    try:
        execute_candidate(candidate, stale_app, stale_payload, task_id)
    except ContractError:
        stale_rejected_without_write = stale_app.snapshot() == stale_before
    else:
        stale_rejected_without_write = False
        errors.append("stale-schema probe: stale candidate was accepted")
    if not stale_rejected_without_write:
        errors.append("stale-schema probe: state changed or rejection was not fail-closed")

    return {
        "candidate_id": candidate.get("candidate_id"),
        "positive_cases": len(cases),
        "positive_passes": positive_passes,
        "invalid_input_probes": len(invalid_payloads),
        "invalid_input_no_side_effect_passes": no_side_effect_probes,
        "stale_schema_rejected_without_write": stale_rejected_without_write,
        "passed": not errors and positive_passes == len(cases)
                  and no_side_effect_probes == len(invalid_payloads)
                  and stale_rejected_without_write,
        "errors": errors,
    }


class CandidateRegistry:
    """Small atomic registry that accepts candidates only after a passing report."""
    def __init__(self, path: Path):
        self.path = path
        if not path.exists():
            self._write({"active_candidate_id": None, "candidates": [], "audit": []})

    def _read(self) -> dict[str, Any]:
        return load_json(self.path)

    def _write(self, state: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(json.dumps(state, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        temporary.replace(self.path)

    def promote(self, candidate: dict[str, Any], cases: list[dict[str, Any]],
                task_id: str) -> dict[str, Any]:
        # Recompute evidence at the promotion boundary; never trust a caller's
        # boolean or a validation report detached from this exact artifact.
        validation = evaluate_candidate(candidate, cases, task_id)
        if not validation["passed"]:
            raise ContractError("candidate cannot be registered without passing validation: "
                                + "; ".join(validation["errors"]))
        digest = sha256_bytes(canonical_bytes(candidate))
        validation["candidate_sha256"] = digest
        state = self._read()
        if any(row["sha256"] == digest for row in state["candidates"]):
            raise ContractError("candidate artifact is already registered")
        if any(row["candidate"]["candidate_id"] == candidate["candidate_id"]
               for row in state["candidates"]):
            raise ContractError("candidate identifier is already registered")
        state["candidates"].append({"candidate": candidate, "sha256": digest,
                                    "validation": validation})
        state["active_candidate_id"] = candidate["candidate_id"]
        state["audit"].append({"event": "promote_after_validation",
                               "candidate_id": candidate["candidate_id"],
                               "candidate_sha256": digest,
                               "positive_passes": validation["positive_passes"],
                               "negative_probes_passed": validation["invalid_input_no_side_effect_passes"],
                               "stale_schema_rejected_without_write": validation["stale_schema_rejected_without_write"]})
        self._write(state)
        return validation


def run_pipeline(registry_path: Path) -> dict[str, Any]:
    task = load_json(TASK_PATH)
    regression = load_json(CASE_PATH)
    task_id = task["task_id"]
    candidate_reports = []
    registry = CandidateRegistry(registry_path)
    for candidate_path in CANDIDATE_PATHS:
        candidate = load_json(candidate_path)
        app = _make_app(candidate["application_id"], candidate["app_schema"]["version"])
        validate_candidate(candidate, app, task_id)
        cases = regression[candidate["candidate_id"]]
        report = registry.promote(candidate, cases, task_id)
        candidate_reports.append(report)

    state = registry._read()
    return {
        "run_id": "adapt-declarative-tool-pipeline-v2",
        "builder": "Codex AI-authored declarative JSON candidates; no runtime LLM/API call",
        "task_sha256": sha256_bytes(TASK_PATH.read_bytes()),
        "candidate_sha256": {path.name: sha256_bytes(path.read_bytes()) for path in CANDIDATE_PATHS},
        "regression_cases_sha256": sha256_bytes(CASE_PATH.read_bytes()),
        "candidate_reports": candidate_reports,
        "active_candidate_id": state["active_candidate_id"],
        "registry_audit": state["audit"],
        "interpretation": "AI-designed bounded declarative tools validated and executed deterministically; "
                          "two synthetic applications, no autonomous synthesis, arm comparison, "
                          "human labor, or economic evidence",
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=Path("/tmp/adapt-candidate-registry.json"))
    parser.add_argument("--output", type=Path, help="optional JSON path for the reproducible run report")
    args = parser.parse_args()
    result = run_pipeline(args.registry)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
