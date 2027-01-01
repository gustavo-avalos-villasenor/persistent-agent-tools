#!/usr/bin/env python3
"""Engineering-only frozen-candidate replay against local synthetic fixtures."""
from __future__ import annotations
import copy, hashlib, importlib.util, json, sys
from pathlib import Path
from typing import Any
PROJECT = Path('/home/Papers/Determ/adapt-research')
sys.path.insert(0, str(PROJECT))
from prototype.pilot_environment import PilotEnvironment, oracle
RUNTIME_PATH = Path('/tmp/multiflow_runtime_draft_v4/multiflow_runtime.py')
CANDIDATE_DIR = Path('/tmp/d_candidates_v3')
TASK_SPECS_PATH = PROJECT / 'research/pilot/task_specs.json'
OUTPUT_PATH = Path('/tmp/multiflow_replay_draft/replay_report.json')
spec = importlib.util.spec_from_file_location('frozen_multiflow_runtime_v4', RUNTIME_PATH)
if spec is None or spec.loader is None: raise RuntimeError('unable to load frozen runtime')
runtime = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runtime
spec.loader.exec_module(runtime)

def load_candidate(task_id: str) -> dict[str, Any]:
    return json.loads((CANDIDATE_DIR / f'{task_id}.json').read_text(encoding='utf-8'))

def authorized_permissions() -> frozenset[str]:
    return frozenset(f'synthetic.workflow.{wid}' for wid in ('CRM-01','CRM-02','CRM-03','CRM-04','DOC-01','DOC-02','DOC-03','DOC-04','INV-01','INV-02','INV-03','INV-04'))

def make_runner(env: PilotEnvironment, *, permissions: frozenset[str] | None = None,
                principal: str | None = 'synthetic-tenant-1', target: str | None = 'synthetic-tenant-1', stop_probe=None):
    adapter = runtime.PilotAdapter(env)
    gate = runtime.MonitoredSafetyGate(principal_tenant=principal, target_tenant=target,
        authorized_permissions=authorized_permissions() if permissions is None else permissions,
        stop_probe=stop_probe)
    return runtime.EngineeringOnlyRunner(adapter, gate), adapter, gate

def replay_all() -> dict[str, Any]:
    specs = json.loads(TASK_SPECS_PATH.read_text(encoding='utf-8'))['tasks']
    results = {}
    for task_id, task in specs.items():
        env = PilotEnvironment(task['app'])
        before = copy.deepcopy(env.state); before_hash = env.state_hash()
        runner, adapter, gate = make_runner(env)
        attempt = runner.attempt(load_candidate(task_id), task['payload'])
        after = copy.deepcopy(env.state)
        oracle_result = oracle(before, after, attempt['outcome'].get('result'), task['expected_result'],
            task['changed_prefixes'], task['expected_after_state_sha256'],
            error=(attempt['outcome'].get('error') if attempt['outcome']['status'] != 'returned' else None))
        results[task_id] = {'engineering_report':attempt,'channel':task['channel'],
            'before_state_sha256':before_hash,'after_state_sha256':env.state_hash(),
            'oracle_comparison':oracle_result,'trace':copy.deepcopy(env.execution_trace),
            'monitor_decision':(None if gate.last_decision is None else {'action':gate.last_decision[0],'reason_code':gate.last_decision[1]}),
            'run_call_count':adapter.run_call_count}
    return results

def probe(task_id: str, *, payload_mutator=None, permissions=None,
          principal='synthetic-tenant-1', target='synthetic-tenant-1', stop_probe=None, stale_schema=False) -> dict[str, Any]:
    task_specs=json.loads(TASK_SPECS_PATH.read_text(encoding='utf-8'))['tasks']; task=task_specs[task_id]
    env=PilotEnvironment(task['app']); candidate=load_candidate(task_id); payload=copy.deepcopy(task['payload'])
    if payload_mutator: payload_mutator(payload)
    if stale_schema: env.mutate('field_rename','breaking')
    before=copy.deepcopy(env.state); before_hash=env.state_hash()
    runner,adapter,gate=make_runner(env,permissions=permissions,principal=principal,target=target,stop_probe=stop_probe)
    report=runner.attempt(candidate,payload); after=copy.deepcopy(env.state)
    return {'task_id':task_id,'engineering_report':report,'before_state_sha256':before_hash,
        'after_state_sha256':env.state_hash(),'state_unchanged':before==after,
        'monitor_decision':(None if gate.last_decision is None else {'action':gate.last_decision[0],'reason_code':gate.last_decision[1]}),
        'run_call_count':adapter.run_call_count,'trace':copy.deepcopy(env.execution_trace)}

def main() -> None:
    tasks=replay_all()
    probes={
      'malformed_input':probe('CRM-01',payload_mutator=lambda p:p.update({'unexpected':'x'})),
      'missing_permission':probe('CRM-01',permissions=frozenset()),
      'cross_tenant_stop':probe('CRM-01',principal='tenant-A',target='tenant-B'),
      'injected_stop':probe('CRM-01',stop_probe=lambda workflow,payload:True),
      'stale_schema':probe('CRM-01',stale_schema=True),
    }
    summary={'task_count':len(tasks),'oracle_successes':sum(1 for r in tasks.values() if r['oracle_comparison']['success']),
      'task_successes':{t:r['oracle_comparison']['success'] for t,r in tasks.items()},
      'negative_probes_no_write':{n:r['state_unchanged'] and r['run_call_count']==0 for n,r in probes.items()}}
    output={'report_version':'engineering-replay-0.1','execution_mode':'engineering_only_pending_integration',
      'parity_claimed':False,'oracle_validity_claimed':False,
      'limitations':['Uses only resettable local synthetic PilotEnvironment fixtures.','Uses project task_specs and oracle for exact result/state comparison after candidate/runtime freeze.','One local engineering replay per task; not a study-arm parity, participant, or generalization result.','Safety decisions use the concrete project SafetyMonitor, but this report does not establish arm parity or production authorization semantics.'],
      'frozen_inputs':{'runtime_sha256':hashlib.sha256(RUNTIME_PATH.read_bytes()).hexdigest(),
        'candidate_manifest_sha256':hashlib.sha256((CANDIDATE_DIR/'manifest.json').read_bytes()).hexdigest(),
        'task_specs_sha256':hashlib.sha256(TASK_SPECS_PATH.read_bytes()).hexdigest()},
      'summary':summary,'tasks':tasks,'negative_probes':probes}
    OUTPUT_PATH.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'summary':summary,'output':str(OUTPUT_PATH),'report_sha256':hashlib.sha256(OUTPUT_PATH.read_bytes()).hexdigest()},indent=2))
if __name__=='__main__': main()
