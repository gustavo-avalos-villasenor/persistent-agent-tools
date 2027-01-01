#!/usr/bin/env python3
"""Engineering replay of frozen v2-schema candidates after field rename."""
from __future__ import annotations
import copy, hashlib, importlib.util, json, sys
from pathlib import Path
from typing import Any
PROJECT=Path('/home/Papers/Determ/adapt-research')
sys.path.insert(0,str(PROJECT))
from prototype.pilot_environment import PilotEnvironment, oracle, state_diff
RUNTIME_PATH=Path('/tmp/multiflow_runtime_draft_v4/multiflow_runtime.py')
CANDIDATE_DIR=Path('/tmp/d_candidates_v4_v2')
TASKS_PATH=PROJECT/'research/pilot/task_specs.json'
OUT=Path('/tmp/multiflow_v2_replay_draft/replay_report.json')
spec=importlib.util.spec_from_file_location('frozen_multiflow_runtime_v4',RUNTIME_PATH)
runtime=importlib.util.module_from_spec(spec); sys.modules[spec.name]=runtime; spec.loader.exec_module(runtime)
ID_FIELD={'crm_synth':('customer_id','account_id'),'docs_synth':('document_id','file_id'),'inventory_synth':('sku','item_sku')}

def rename_keys(value:Any, old:str, new:str)->Any:
    if isinstance(value,dict): return {(new if k==old else k):rename_keys(v,old,new) for k,v in value.items()}
    if isinstance(value,list): return [rename_keys(v,old,new) for v in value]
    return value

def h(value:Any)->str:
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()

def main():
    tasks=json.loads(TASKS_PATH.read_text())['tasks']
    rows={}
    for tid,task in tasks.items():
        env=PilotEnvironment(task['app'])
        pre_mutation_state=copy.deepcopy(env.state)
        dirty_hash=env.state_hash()
        env.mutate('field_rename','breaking')
        after_mutation_hash=env.state_hash()
        old,new=ID_FIELD[task['app']]
        payload=rename_keys(copy.deepcopy(task['payload']),old,new)
        expected=rename_keys(copy.deepcopy(task['expected_result']),old,new)
        candidate=json.loads((CANDIDATE_DIR/f'{tid}.json').read_text())
        adapter=runtime.PilotAdapter(env)
        permissions=frozenset(f'synthetic.workflow.{wid}' for wid in ('CRM-01','CRM-02','CRM-03','CRM-04','DOC-01','DOC-02','DOC-03','DOC-04','INV-01','INV-02','INV-03','INV-04'))
        gate=runtime.MonitoredSafetyGate(principal_tenant='synthetic-tenant-1',target_tenant='synthetic-tenant-1',authorized_permissions=permissions)
        runner=runtime.EngineeringOnlyRunner(adapter,gate)
        before=copy.deepcopy(env.state); before_hash=env.state_hash()
        report=runner.attempt(candidate,payload)
        after=copy.deepcopy(env.state); after_hash=env.state_hash()
        comparison=oracle(before,after,report['outcome'].get('result'),expected,task['changed_prefixes'],task['expected_after_state_sha256'],error=(report['outcome'].get('error') if report['outcome']['status']!='returned' else None))
        diff=state_diff(before,after)
        is_readonly=not task['changed_prefixes']
        rows[tid]={
          'identifier_rename':{'from':old,'to':new},
          'payload':payload,
          'expected_result_after_identifier_rename':expected,
          'engineering_report':report,
          'safety_decision':None if gate.last_decision is None else {'action':gate.last_decision[0],'reason_code':gate.last_decision[1]},
          'state_hashes':{'before_mutation':dirty_hash,'after_mutation_before_task':after_mutation_hash,'before_task':before_hash,'after_task':after_hash,'expected_after':task['expected_after_state_sha256']},
          'actual_result':report['outcome'].get('result'),
          'changed_paths':diff,
          'oracle_comparison':comparison,
          'read_only_no_write_check':({'expected_no_write':True,'observed_no_write':before==after,'passed':before==after} if is_readonly else None),
          'trace':copy.deepcopy(env.execution_trace),
          'run_call_count':adapter.run_call_count,
        }
    out={
      'report_version':'field-rename-engineering-replay-0.1',
      'execution_mode':'engineering_only_pending_integration',
      'parity_claimed':False,'oracle_validity_claimed':False,
      'mutation':{'kind':'field_rename','change_kind':'breaking','id_fields':{'crm_synth':'account_id','docs_synth':'file_id','inventory_synth':'item_sku'}},
      'limitations':['Uses one resettable local synthetic environment per task.','Expected result identifier keys were mechanically renamed according to the app field rename; foreign keys remain unchanged.','Canonical stored state keys/paths remain unchanged and are compared against project oracle hashes.','This is engineering evidence only; it establishes neither study-arm parity nor generalization to deployed applications.','Stage A reset-only mutation contract names inventory item_code; functional PilotEnvironment field_rename uses item_sku. This run follows the functional mutation requested by the custodian.'],
      'frozen_inputs':{'runtime_sha256':hashlib.sha256(RUNTIME_PATH.read_bytes()).hexdigest(),'candidate_manifest_sha256':hashlib.sha256((CANDIDATE_DIR/'manifest.json').read_bytes()).hexdigest(),'task_specs_sha256':hashlib.sha256(TASKS_PATH.read_bytes()).hexdigest()},
      'summary':{'task_count':len(rows),'oracle_successes':sum(r['oracle_comparison']['success'] for r in rows.values()),'task_successes':{k:v['oracle_comparison']['success'] for k,v in rows.items()},'readonly_no_write_passes':sum(bool(v['read_only_no_write_check'] and v['read_only_no_write_check']['passed']) for v in rows.values())},
      'tasks':rows}
    OUT.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'summary':out['summary'],'report':str(OUT),'report_sha256':hashlib.sha256(OUT.read_bytes()).hexdigest()},indent=2))
if __name__=='__main__': main()
