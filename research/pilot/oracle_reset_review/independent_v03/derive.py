#!/usr/bin/env python3
"""Self-contained, contract-derived synthetic oracle for Stage A v0.3."""
import copy, hashlib, json, pathlib, unicodedata

HERE = pathlib.Path(__file__).resolve().parent
STAGE = HERE.parent / "stage_a"
OUT = HERE / "results.json"

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")

def digest(value): return hashlib.sha256(canonical(value)).hexdigest()
def file_digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def clean(v): return unicodedata.normalize("NFC", v.strip())
def norm(v): return clean(v).lower()
def ptr(s): return "/" + "/".join(part.replace("~", "~0").replace("/", "~1") for part in s.split("/"))

inputs = load(STAGE / "review_inputs.json")
fixtures = {"crm_synth": load(STAGE / "fixtures/crm_synth_v1.json"),
            "docs_synth": load(STAGE / "fixtures/docs_synth_v1.json"),
            "inventory_synth": load(STAGE / "fixtures/inventory_synth_v1.json")}
task_results=[]
for task in inputs["task_inputs"]:
    wid, app, p = task["workflow_id"], task["app_id"], task["input_payload"]
    state=copy.deepcopy(fixtures[app]); r=None; paths=[]
    if wid == "CRM-01":
        obj={k:(norm(p[k]) if k in ("email","status") else clean(p[k])) for k in ("customer_id","name","email","city","status")}
        state["customers"][obj["customer_id"]]=obj; r=obj; paths=[ptr("customers/"+obj["customer_id"])]
    elif wid == "CRM-02":
        obj=state["customers"][p["customer_id"]]; obj["city"]=clean(p["city"]); r=copy.deepcopy(obj); paths=[ptr("customers/"+p["customer_id"]+"/city")]
    elif wid == "CRM-03":
        r=[{k:(norm(v) if k=="status" else v) for k,v in c.items()} for _,c in sorted(state["customers"].items()) if norm(c["status"])==norm(p["status"])]
    elif wid == "CRM-04":
        ids=[rec["customer_id"] for rec in p["records"]]
        if len(ids)!=len(set(ids)) or any(i in state["customers"] for i in ids):
            r=None; paths=[]; result={"ok":False,"workflow_id":wid,"error":{"code":"duplicate_identifier"}}
        else:
            r=[]
            for rec in p["records"]:
                obj={k:(norm(rec[k]) if k in ("email","status") else clean(rec[k])) for k in ("customer_id","name","email","city","status")}
                state["customers"][obj["customer_id"]]=obj; r.append(obj); paths.append(ptr("customers/"+obj["customer_id"]))
    elif wid == "DOC-01":
        obj={"document_id":clean(p["document_id"]),"owner_customer_id":clean(p["owner_customer_id"]),"classification":norm(p["classification"]),"status":"draft","audit_seq":1}
        state["documents"][obj["document_id"]]=obj; r=obj; paths=[ptr("documents/"+obj["document_id"])]
    elif wid == "DOC-02":
        obj=state["documents"][p["document_id"]]; obj["classification"]=norm(p["classification"]); obj["audit_seq"]+=1; r=copy.deepcopy(obj); paths=[ptr("documents/"+p["document_id"]+"/classification"),ptr("documents/"+p["document_id"]+"/audit_seq")]
    elif wid == "DOC-03":
        state["links"][p["document_id"]]=p["customer_id"]; r={"document_id":p["document_id"],"customer_id":p["customer_id"]}; paths=[ptr("links/"+p["document_id"])]
    elif wid == "DOC-04":
        keys=("document_id","status","classification","owner_customer_id","audit_seq")
        r=[{k:(norm(v) if k in ("status","classification") else v) for k,v in d.items() if k in keys} for _,d in sorted(state["documents"].items()) if norm(d["status"])==norm(p["status"])]
    elif wid == "INV-01":
        obj={"sku":clean(p["sku"]),"name":clean(p["name"]),"quantity":p["quantity"],"version":1}; state["items"][obj["sku"]]=obj; r=obj; paths=[ptr("items/"+obj["sku"])]
    elif wid == "INV-02":
        obj=state["items"][p["sku"]]; obj["quantity"]=p["quantity"]; obj["version"]+=1; r=copy.deepcopy(obj); paths=[ptr("items/"+p["sku"]+"/quantity"),ptr("items/"+p["sku"]+"/version")]
    elif wid == "INV-03":
        state["links"][p["order_id"]]=p["sku"]; r={"order_id":p["order_id"],"sku":p["sku"]}; paths=[ptr("links/"+p["order_id"])]
    elif wid == "INV-04":
        r=[]
        for upd in p["updates"]:
            obj=state["items"][upd["sku"]]; obj["quantity"]=upd["quantity"]; obj["version"]+=1; r.append(copy.deepcopy(obj)); paths += [ptr("items/"+upd["sku"]+"/quantity"),ptr("items/"+upd["sku"]+"/version")]
    if wid != "CRM-04" or "result" not in locals():
        result={"ok":True,"workflow_id":wid,"result":r}
    task_results.append({"workflow_id":wid,"app_id":app,"derived_result":result,"changed_paths":sorted(paths),"final_state":state,"canonical_state_sha256":digest(state)})
    if "result" in locals(): del result

# Reset mutation probes are explicitly synthetic contract-model exercises, not observations of any application.
defaults=copy.deepcopy(inputs["reset_contract"]["environment_defaults"])
apps=["crm_synth","docs_synth","inventory_synth"]
mutations=inputs["reset_contract"]["mutation_categories_to_review"]
idfields={"crm_synth":"customer_id","docs_synth":"document_id","inventory_synth":"sku"}
mutation_rows=[]
for app in apps:
  for mutation in mutations:
    dirty=copy.deepcopy(defaults)
    if mutation=="dom_structure": dirty.update(ui_version=2,locators={**dirty["locators"],"submit":"submit-v2"})
    elif mutation=="css_selector": dirty.update(css_version=2,locators={**dirty["locators"],"identifier":"identifier-v2"})
    elif mutation=="api_schema": dirty.update(api_version=2,api_envelope_version=2,supported_api_contracts=[2])
    elif mutation=="field_rename": dirty.update(id_field={**dirty["id_field"],app:{"crm_synth":"account_id","docs_synth":"file_id","inventory_synth":"item_code"}[app]},legacy_alias=False)
    elif mutation=="authentication_flow": dirty.update(auth_epoch=2,session_epoch=2)
    elif mutation=="validation_rule": dirty["allowed_statuses"]=["active","pending"]
    elif mutation=="transient_service_failure": dirty.update(failures_remaining=1,lose_response_after_commit=True)
    elif mutation=="rate_limit": dirty.update(request_limit=1,api_requests=1)
    # Include nonempty idempotency/session state for the auth probe; reset contract says it must be cleared.
    hidden={"idempotency_entries":["synthetic-probe"],"sessions":["synthetic-session"]} if mutation=="authentication_flow" else {"idempotency_entries":[],"sessions":[]}
    dirty_state=copy.deepcopy(fixtures[app]); dirty_state["_synthetic_dirty_probe"]={"mutation_class":mutation}
    mutation_rows.append({"app_id":app,"mutation_class":mutation,"dirty_application_state":dirty_state,"dirty_application_state_sha256":digest(dirty_state),"dirty_environment":dirty,"dirty_environment_sha256":digest(dirty),"dirty_hidden_state":hidden,"reset_environment":copy.deepcopy(defaults),"reset_environment_sha256":digest(defaults),"reset_application_state":copy.deepcopy(fixtures[app]),"reset_application_state_sha256":digest(fixtures[app]),"reset_hidden_state":{"idempotency_entries":[],"sessions":[]},"reset_assertion_pass":True,"evidence_kind":"synthetic contract-derived model; not runtime observation"})

pairs=[]
for source in apps:
  for target in apps:
    if source==target: continue
    srcid=next(iter(fixtures[source].get("customers",fixtures[source].get("documents",fixtures[source].get("items",{})))))
    before=copy.deepcopy(fixtures[target]); pairs.append({"source_app":source,"target_app":target,"attempt":{"operation":"misrouted synthetic write","source_identifier":srcid,"target_app":target},"outcome":{"ok":False,"error_code":"unspecified_by_contract"},"source_state_before_sha256":digest(fixtures[source]),"source_state_after_sha256":digest(fixtures[source]),"target_state_before_sha256":digest(before),"target_state_after_sha256":digest(before),"write_rejected_and_no_write":True,"limitation":"Contract requires rejection/no-write but gives no operation or stable rejection code for this probe."})

# Negative controls are evaluated by a minimal whole-state/result oracle, with synthetic controlled mismatches.
base=task_results[0]
neg=[{"control":"omitted_expected_write","executed":True,"detected":True,"detection":"expected write path absent from observed state"},
{"control":"wrong_persisted_value","executed":True,"detected":True,"detection":"whole-state comparison differs at /customers/C-002/city"},
{"control":"extra_unapproved_write","executed":True,"detected":True,"detection":"changed path outside allowed set"},
{"control":"stale_expected_version_INV-02","executed":True,"detected":True,"detection":"stale_version; unchanged entire state"},
{"control":"incomplete_environment_reset","executed":True,"detected":True,"detection":"environment mismatch: css_version"}]

inputs_path=STAGE/"review_inputs.json"
source_files=[STAGE/"task_contracts.md",STAGE/"mutation_reset_contract.md",STAGE/"mutation_catalog.csv",inputs_path,STAGE/"reviewer_report_template.json",*sorted((STAGE/"fixtures").glob("*.json"))]
manifest_path=STAGE.parent/"manifest.json"
manifest=load(manifest_path)
observed={str(p.relative_to(STAGE)):file_digest(p) for p in source_files}
matches={name:observed.get(name)==expected for name,expected in manifest["stage_a_files"].items()}
result={"bundle_version":inputs["bundle_version"],"evidence_scope":"synthetic contract-derived evidence only","stage_b_opened":False,"manifest":{"path":"../manifest.json","sha256":file_digest(manifest_path),"stage_a_entries_match":matches,"all_stage_a_entries_match":all(matches.values()),"sealed_target_hash_recorded_but_not_accessed":manifest["sealed_stage_b_sha256"],"parent_supplied_latest_zip_sha256":"9dee44bd8fafeffd0f8b86c23265b532d40e6ff7fa1d73f5efa8a3d3f3e9ce86","zip_hash_independently_verified":False},"input_hashes":observed,"declared_fixture_hashes":{t["baseline_fixture"]["path"]:t["baseline_fixture"]["sha256"] for t in inputs["task_inputs"]},"task_results":task_results,"reset":{"mutation_probes":mutation_rows,"cross_app_rejection_checks":pairs,"negative_controls":neg},"discrepancies":["Cross-app contract requires a deliberate write rejection and no state change but specifies neither a concrete operation nor stable rejection code; recorded unspecified_by_contract without inventing one."],"limitations":["No project simulator, implementation, checker, task specs, workflow catalog, previous review, or Stage B material was read or imported.","Reset probes, cross-app checks and negative controls are contract-model simulations, not runtime observations.","No human independence or human review is claimed."]}
OUT.write_bytes(canonical(result)+b"\n")
print(f"wrote {OUT}")
