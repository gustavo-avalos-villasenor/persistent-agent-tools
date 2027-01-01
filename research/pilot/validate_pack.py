"""Validate pilot-pack structure and local evidence links; not design/ethics approval."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def rows(name):
    with (ROOT / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


workflows = rows("workflow_catalog.csv")
mutations = rows("mutation_catalog.csv")
cells = rows("task_change_manifest.csv")
applicability = rows("mutation_applicability.csv")
parity = rows("comparator_parity_checklist.csv")
readiness = rows("pilot_readiness_checklist.csv")
tasks = json.loads((ROOT / "task_specs.json").read_text(encoding="utf-8"))["tasks"]

workflow_ids = {r["workflow_id"] for r in workflows}
mutation_ids = {r["mutation_class"] for r in mutations}
assert len(workflows) == 12 and len(workflow_ids) == 12
assert {r["synthetic_app"] for r in workflows} == {"crm_synth", "docs_synth", "inventory_synth"}
assert len(mutations) == 8 and len(mutation_ids) == 8
assert set(tasks) == workflow_ids
assert len(applicability) == 12 * 8
assert {(r["workflow_id"], r["mutation_class"]) for r in applicability} == {
    (wid, mid) for wid in workflow_ids for mid in mutation_ids
}
assert len(cells) == 12 * 8 * 2
expected_cells = {(wid, mid, kind) for wid in workflow_ids for mid in mutation_ids
                  for kind in ("breaking", "nonbreaking")}
assert {(r["workflow_id"], r["mutation_class"], r["change_kind"]) for r in cells} == expected_cells
app_map = {(r["workflow_id"], r["mutation_class"]): r["applicable_channel"] for r in applicability}
assert all(r["applicability_status"] == app_map[(r["workflow_id"], r["mutation_class"])] for r in cells)
for cell in cells:
    channel = app_map[(cell["workflow_id"], cell["mutation_class"])]
    expected_status = ("not applicable; excluded from engineering smoke" if channel == "not applicable"
                       else "synthetic engineering smoke passed; not pilot data")
    assert cell["status"] == expected_status, cell["change_case_id"]
assert all(r["rationale"].strip() and r["limitation"].strip() for r in applicability)

app_map_w = {r["workflow_id"]: r["synthetic_app"] for r in workflows}
for wid, app in app_map_w.items():
    assert tasks[wid]["app"] == app
for r in workflows:
    fixture_ref = r["initial_state_fixture"]
    fixture_name, hash_ref = fixture_ref.split("; sha256=")
    fixture = ROOT / fixture_name
    assert fixture.is_file(), fixture
    assert digest(fixture) == hash_ref, f"fixture hash mismatch: {fixture}"
for wid, spec in tasks.items():
    assert spec["channel"] in {"ui", "api"}

# API-only tasks cannot claim UI locator mutations; UI-only cells must not claim
# API endpoint changes. Mixed transport mutations are explicitly allowed.
api_only = {"CRM-04", "INV-04"}
for (wid, mutation), channel in app_map.items():
    if wid in api_only:
        assert mutation not in {"dom_structure", "css_selector"} or channel == "not applicable"
    if mutation in {"dom_structure", "css_selector"}:
        assert channel in {"ui", "not applicable"}
    if mutation in {"api_schema", "field_rename"}:
        assert channel in {"api", "not applicable"}
    if mutation == "rate_limit":
        assert channel == "api"
    if mutation == "validation_rule":
        assert (channel != "not applicable") == (wid in {"CRM-01", "CRM-04"})
    if wid in api_only and mutation in {"dom_structure", "css_selector"}:
        assert channel == "not applicable"

assert len(parity) == 12 * 5
assert {(r["workflow_id"], r["arm"]) for r in parity} == {
    (wid, arm) for wid in workflow_ids for arm in ("M", "A", "B", "C", "D")
}
assert any(r["check_id"] == "ETH-01" and r["blocker_if_fail"] == "yes" for r in readiness)

files = ["workflow_catalog.csv", "mutation_catalog.csv", "mutation_applicability.csv",
         "task_change_manifest.csv", "attempt_log_template.csv",
         "human_activity_log_template.csv", "comparator_parity_checklist.csv",
         "severity_adjudication_template.csv", "pilot_readiness_checklist.csv"]
for name in files:
    data = rows(name)
    with (ROOT / name).open(newline="", encoding="utf-8") as f:
        raw = list(csv.reader(f))
    assert raw and all(len(row) == len(raw[0]) for row in raw), name
    print(f"{name}: {len(data)} rows; {len(raw[0])} columns")
print("Pilot-pack structure, workflow references, applicability, and fixture hashes passed.")
print("This does not validate human-pilot readiness, ethics, measurement validity, or causal design.")
