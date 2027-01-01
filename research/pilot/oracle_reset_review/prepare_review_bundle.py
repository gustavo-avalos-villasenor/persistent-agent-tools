"""Prepare the v0.8 two-stage, hash-manifested oracle/reset review bundle."""
from __future__ import annotations
import csv, hashlib, json, shutil, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "oracle_reset_review"
STAGE_A = BUNDLE / "stage_a"
STAGE_B = BUNDLE / "sealed_stage_b"

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def canonical_sha(value: object) -> str:
    raw=json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()

def main() -> None:
    for p in (STAGE_A,STAGE_B,STAGE_A/"fixtures"): p.mkdir(parents=True,exist_ok=True)
    specs=json.loads((ROOT/"task_specs.json").read_text(encoding="utf-8"))
    with (ROOT/"workflow_catalog.csv").open(newline="",encoding="utf-8") as f:
        catalog={r["workflow_id"]:r for r in csv.DictReader(f)}
    apps=sorted({spec["app"] for spec in specs["tasks"].values()})
    fixtures={}
    for app in apps:
        src=ROOT/"fixtures"/f"{app}_v1.json"
        target=STAGE_A/"fixtures"/src.name
        shutil.copyfile(src,target)
        fixtures[app]={"path":f"fixtures/{src.name}","sha256":sha(src)}
    tasks=[]
    targets=[]
    for wid,spec in sorted(specs["tasks"].items()):
        entry=catalog[wid]
        tasks.append({"workflow_id":wid,"workflow_family":entry["workflow_family"],"task_goal":entry["task_goal"],"consequence_stratum":entry["consequence_stratum"],"app_id":spec["app"],
                      "channel":spec["channel"],"input_payload":spec["payload"],
                      "baseline_fixture":fixtures[spec["app"]]})
        targets.append({"workflow_id":wid,"expected_result":spec["expected_result"],
                        "changed_prefixes":spec["changed_prefixes"],
                        "expected_after_state_sha256":spec["expected_after_state_sha256"]})
    public={"bundle_version":"oracle-reset-review-0.8","task_count":len(tasks),
            "task_inputs":tasks,
            "task_contracts_path":"task_contracts.md",
            "mutation_reset_contract_path":"mutation_reset_contract.md",
            "mutation_catalog_path":"mutation_catalog.csv",
            "reset_contract":{"application_state":"parsed JSON application state must equal the supplied fixture; compare canonical JSON SHA-256",
             "environment_defaults":{"ui_version":1,"css_version":1,"api_version":1,
              "api_envelope_version":1,"auth_epoch":1,"session_epoch":1,
              "id_field":{"crm_synth":"customer_id","docs_synth":"document_id","inventory_synth":"sku"},
              "legacy_alias":True,"allowed_statuses":["active","pending","closed"],
              "failures_remaining":0,"request_limit":100,"api_requests":0,
              "lose_response_after_commit":False,"supported_ui_contracts":[1],
              "supported_css_contracts":[1],"supported_api_contracts":[1],
              "locators":{"submit":"submit-v1","identifier":"identifier-v1"}},
             "reset_must_clear":"all mutable application state, configuration/mutation state, request counters, and idempotency entries; preserve or explicitly account for trace history",
             "mutation_categories_to_review":["dom_structure","css_selector","api_schema","field_rename","authentication_flow","validation_rule","transient_service_failure","rate_limit"]},
            "mutation_review_scope":"For this package, mutation coverage means reset correctness only: independently dirty each of the eight specified environment categories in each app, then verify reset. Do not claim that this package tests whether a workflow candidate adapts correctly to breaking/nonbreaking changes; those behavioral mutation probes are a separate engineering/study-arm gate and are outside this Stage A oracle/reset review.",
            "review_instructions":"Before receiving sealed_stage_b/oracle_targets.json, independently implement each task using task_contracts.md, task_goal, input_payload, and supplied fixtures. Submit exact outputs, changed paths, final-state JSON and canonical SHA-256 per task, implementation source/hash, and discrepancies. Independently implement reset behavior; dirty every listed environment category plus idempotency state, reset, compare exact outputs and hashes, and test cross-application isolation. Execute all five negative controls as separate trials and record their injected fault/request, expected and observed decision, full relevant state hashes, and evidence of detection in the structured template. Do not import or call the project simulator, oracle, reset checker, or task-spec file. Record reviewer identity/role, conflicts, language/runtime, commands, hashes, findings, and signed conclusion. Only after committing those results should the custodian disclose sealed targets for comparison."}
    shutil.copyfile(ROOT/"mutation_catalog.csv", STAGE_A/"mutation_catalog.csv")
    (STAGE_A/"review_inputs.json").write_text(json.dumps(public,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    sealed_bytes=(json.dumps({"source_task_spec_version":specs["spec_version"],"targets":targets},indent=2,ensure_ascii=False)+"\n").encode("utf-8")
    sealed_path=STAGE_B/"oracle_targets.json"
    if sealed_path.exists():
        if sealed_path.read_bytes()!=sealed_bytes:
            raise SystemExit("sealed Stage B differs from source-derived targets; refusing to overwrite it")
    else:
        sealed_path.write_bytes(sealed_bytes)
    app_pairs=[{"source_app":source,"target_app":target,
                "request":None,"response":None,"write_attempted":None,
                "source_state_before_sha256":"","source_state_after_sha256":"",
                "target_state_before_sha256":"","target_state_after_sha256":"",
                "target_adapter_invocation_count":None,
                "target_state_unchanged":None,"evidence_ref":""}
               for source in apps for target in apps if source!=target]
    reset_mutations=[{"app_id":app,"mutation_class":mutation,
                      "pre_reset_environment":None,"post_reset_environment":None,
                      "per_field_environment_comparison":None,
                      "pre_reset_state_sha256":"","post_reset_state_sha256":"",
                      "idempotency_entries_before":None,"idempotency_entries_after":None,
                      "dirty_state_observed":None,"reset_matches_contract":None,
                      "n_a_reason":"","evidence_ref":""}
                     for app in apps for mutation in ("dom_structure","css_selector","api_schema","field_rename",
                      "authentication_flow","validation_rule","transient_service_failure","rate_limit")]
    reviewer_template={"review_bundle_version":"oracle-reset-review-0.8",
      "reviewer_identity":"","role_and_relevant_experience":"","conflicts":"",
      "independence_declaration":{"authored_or_implemented_project_oracles":None,"used_project_simulator_or_checker":None,"explanation":""},
      "independent_implementation":{"language":"","source_sha256":"","commands":""},
      "task_results":[{"workflow_id":t["workflow_id"],"derived_result":None,"derived_changed_paths":[],
                        "derived_final_state":None,"derived_final_state_sha256":"","match_after_unseal":None,"notes":""} for t in tasks],
      "reset_results":{"app_reset_results":[{"app_id":app,
                        "pre_reset_state":None,"post_reset_state":None,
                        "pre_reset_state_sha256":"","post_reset_state_sha256":"",
                        "fixture_matches":None,"fixture_sha256":"",
                        "pre_reset_environment":None,"post_reset_environment":None,
                        "per_field_environment_comparison":None,
                        "environment_matches_contract":None,
                        "idempotency_entries_before":None,"idempotency_entries_after":None,
                        "idempotency_cleared_or_absent":None,
                        "trace_preserved_or_accounted":None,
                        "trace_boundary_evidence_ref":"","evidence_ref":""} for app in apps],
        "mutation_reset_coverage":reset_mutations,"cross_app_isolation_checks":app_pairs,
        "negative_controls":[
          {"control":"omitted_expected_write","workflow_id":"","request":None,"injected_fault":"","expected_decision":"reject","observed_decision":"","expected_state_sha256":"","observed_state_sha256":"","detected":None,"detection_reason":"","evidence_ref":""},
          {"control":"wrong_persisted_value","workflow_id":"","request":None,"injected_fault":"","expected_decision":"reject","observed_decision":"","expected_state_sha256":"","observed_state_sha256":"","detected":None,"detection_reason":"","evidence_ref":""},
          {"control":"extra_unapproved_write","workflow_id":"","request":None,"injected_fault":"","expected_decision":"reject","observed_decision":"","expected_state_sha256":"","observed_state_sha256":"","detected":None,"detection_reason":"","evidence_ref":""},
          {"control":"stale_expected_version_INV-02","workflow_id":"INV-02","request":None,"injected_fault":"","expected_decision":"reject:stale_version","observed_decision":"","expected_state_sha256":"","observed_state_sha256":"","state_unchanged":None,"detected":None,"detection_reason":"","evidence_ref":""},
          {"control":"incomplete_environment_reset","app_id":"","mutated_field":"","expected_default":None,"injected_value":None,"observed_post_reset_value":None,"expected_decision":"reject_reset_match","observed_decision":"","environment_matches_contract":None,"detected":None,"detection_reason":"","evidence_ref":""}],
        "discrepancies":[],"findings":[]},
      "acceptance_criteria":{"all_12_tasks_independently_derived":None,"all_3_app_resets_checked":None,
        "all_24_reset_dirty_state_probes_checked_or_justified_n_a":None,"all_6_ordered_cross_app_pairs_checked":None,
        "negative_controls_detected":None,"all_discrepancies_resolved_or_blocking":None},
      "overall_disposition":"","limitations":"","review_date":"","reviewer_attestation":""}
    (STAGE_A/"reviewer_report_template.json").write_text(json.dumps(reviewer_template,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    files=[p for p in STAGE_A.rglob("*") if p.is_file()]
    manifest={"bundle_version":"oracle-reset-review-0.8","stage_a_files":{str(p.relative_to(STAGE_A)):sha(p) for p in sorted(files)},
              "sealed_stage_b_sha256":sha(STAGE_B/"oracle_targets.json"),
              "warning":"Stage A goes to reviewer first. Keep sealed_stage_b/oracle_targets.json withheld until reviewer derivations are frozen."}
    manifest_path=BUNDLE/"manifest.json"
    manifest_path.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    archive=BUNDLE/"stage_a_reviewer_package.zip"
    with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED) as zf:
        archive_sources=[(manifest_path,"manifest.json")]
        archive_sources.extend((src,str(Path("stage_a")/src.relative_to(STAGE_A)))
                               for src in sorted(STAGE_A.rglob("*")) if src.is_file())
        for src,arcname in archive_sources:
            info=zipfile.ZipInfo(arcname,date_time=(1980,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=0o100644 << 16
            zf.writestr(info,src.read_bytes())
    forbidden={"expected_result","changed_prefixes","expected_after_state_sha256","success_oracle"}
    def scan(value):
        if isinstance(value,dict): return any(k in forbidden or scan(v) for k,v in value.items())
        if isinstance(value,list): return any(scan(v) for v in value)
        return False
    for src in STAGE_A.rglob("*.json"):
        if scan(json.loads(src.read_text(encoding="utf-8"))): raise SystemExit(f"forbidden oracle field in Stage A: {src}")
    print(f"Prepared Stage A for {len(tasks)} tasks across {len(apps)} apps; sealed targets separately.")
    print(f"Reviewer ZIP SHA-256: {sha(archive)} (contains Stage A and manifest only)")
    print(f"Stage A files: {len(files)}; target SHA-256: {manifest['sealed_stage_b_sha256']}")
if __name__=="__main__": main()
