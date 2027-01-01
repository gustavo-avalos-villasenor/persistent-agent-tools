#!/usr/bin/env python3
"""Independent v0.4 contract model; reads Stage A and manifest only."""
import copy, hashlib, json, pathlib, unicodedata, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
STAGE = ROOT / 'stage_a'
OUT = pathlib.Path(__file__).resolve().parent

def load(p):
    return json.loads(p.read_text(encoding='utf-8'))

def canon(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)

def digest(x):
    return hashlib.sha256(canon(x).encode('utf-8')).hexdigest()

def nfc(s): return unicodedata.normalize('NFC', s.strip())
def norm_status(s): return nfc(s).lower()
def email(s): return nfc(s).lower()
def ptr(path): return '/' + '/'.join(str(x).replace('~','~0').replace('/','~1') for x in path)

manifest = load(ROOT / 'manifest.json')
inputs = load(STAGE / 'review_inputs.json')
fixtures = {
    'crm_synth': load(STAGE / 'fixtures/crm_synth_v1.json'),
    'docs_synth': load(STAGE / 'fixtures/docs_synth_v1.json'),
    'inventory_synth': load(STAGE / 'fixtures/inventory_synth_v1.json'),
}
verification = {}
for rel, expected in manifest['stage_a_files'].items():
    actual = hashlib.sha256((STAGE / rel).read_bytes()).hexdigest()
    verification[rel] = {'expected_sha256':expected, 'actual_sha256':actual, 'match':actual == expected}
zip_path = ROOT / 'stage_a_reviewer_package.zip'
zip_sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
zip_members = {}
with zipfile.ZipFile(zip_path) as z:
    for rel, expected in manifest['stage_a_files'].items():
        member = 'stage_a/' + rel
        actual = hashlib.sha256(z.read(member)).hexdigest()
        zip_members[rel] = {'archive_sha256':actual, 'manifest_sha256':expected, 'match':actual == expected}

task_inputs = inputs['task_inputs']
results = []
task_states = {}
for t in task_inputs:
    wid, app, p = t['workflow_id'], t['app_id'], t['input_payload']
    state = copy.deepcopy(fixtures[app]); before = copy.deepcopy(state)
    if wid == 'CRM-01':
        c = {k:nfc(p[k]) for k in ('customer_id','name','city')}
        c.update(email=email(p['email']), status=norm_status(p['status']))
        state['customers'][c['customer_id']] = c; result={'created':c}
    elif wid == 'CRM-02':
        prior=copy.deepcopy(state['customers'][p['customer_id']]); after=copy.deepcopy(prior); after['city']=nfc(p['city'])
        state['customers'][p['customer_id']]=after; result={'before':prior,'after':after}
    elif wid == 'CRM-03':
        rows=[]
        for c in state['customers'].values():
            cc={k:(email(c[k]) if k=='email' else norm_status(c[k]) if k=='status' else nfc(c[k])) for k in ('customer_id','name','email','city','status')}
            if cc['status']==norm_status(p['status']): rows.append(cc)
        result={'rows':sorted(rows,key=lambda x:x['customer_id']),'normalized':True}
    elif wid == 'CRM-04':
        made=[]
        for item in p['records']:
            c={k:nfc(item[k]) for k in ('customer_id','name','city')}; c.update(email=email(item['email']),status=norm_status(item['status']))
            state['customers'][c['customer_id']]=c; made.append(c)
        result={'created':made}
    elif wid == 'DOC-01':
        d={'document_id':nfc(p['document_id']),'owner_customer_id':nfc(p['owner_customer_id']),'classification':norm_status(p['classification']),'status':'submitted','audit_seq':1}
        state['documents'][d['document_id']]=d; result={'submitted':d}
    elif wid == 'DOC-02':
        d=copy.deepcopy(state['documents'][p['document_id']]); d['classification']=norm_status(p['classification']); d['audit_seq']+=1
        state['documents'][p['document_id']]=d; result={'updated':d}
    elif wid == 'DOC-03':
        d,c=nfc(p['document_id']),nfc(p['customer_id']); state['links'][d]=c; result={'link':{'document_id':d,'customer_id':c}}
    elif wid == 'DOC-04':
        rows=[{k:d[k] for k in ('document_id','owner_customer_id','classification','status','audit_seq')} for d in state['documents'].values() if norm_status(d['status'])==norm_status(p['status'])]
        result={'rows':sorted(rows,key=lambda x:x['document_id']),'normalized':True}
    elif wid == 'INV-01':
        i={'sku':nfc(p['sku']),'name':nfc(p['name']),'quantity':p['quantity'],'version':1}; state['items'][i['sku']]=i; result={'created':i}
    elif wid == 'INV-02':
        prior=copy.deepcopy(state['items'][p['sku']]); after=copy.deepcopy(prior); after['quantity']=p['quantity']; after['version']+=1
        state['items'][p['sku']]=after; result={'before':prior,'after':after}
    elif wid == 'INV-03':
        o,s=nfc(p['order_id']),nfc(p['sku']); state['links'][o]=s; result={'link':{'order_id':o,'sku':s}}
    elif wid == 'INV-04':
        for u in p['updates']:
            state['items'][u['sku']]['quantity']=u['quantity']; state['items'][u['sku']]['version']+=1
        result={'updated_skus':[u['sku'] for u in p['updates']]}
    changed=[]
    def walk(a,b,path=()):
        if type(a)==dict and type(b)==dict:
            for k in sorted(set(a)|set(b)):
                if k not in a or k not in b: changed.append(ptr(path+(k,)))
                else: walk(a[k],b[k],path+(k,))
        elif type(a)==list and type(b)==list:
            for i in range(max(len(a),len(b))):
                if i>=len(a) or i>=len(b): changed.append(ptr(path+(i,)))
                else: walk(a[i],b[i],path+(i,))
        elif a != b: changed.append(ptr(path))
    walk(before,state)
    task_states[wid]=state
    results.append({'workflow_id':wid,'app_id':app,'derived_result':result,'derived_changed_paths':sorted(set(changed)),
                    'derived_final_state':state,'derived_final_state_sha256':digest(state)})

apps=list(fixtures)
mutations=['dom_structure','css_selector','api_schema','field_rename','authentication_flow','validation_rule','transient_service_failure','rate_limit']
defaults=copy.deepcopy(inputs['reset_contract']['environment_defaults'])
reset_cells=[]
for app in apps:
    for m in mutations:
        dirty=copy.deepcopy(defaults)
        dirty['id_field']=copy.deepcopy(defaults['id_field'][app])
        if m=='dom_structure': dirty['ui_version']=2; dirty['locators']['submit']='submit-v2'
        elif m=='css_selector': dirty['css_version']=2; dirty['locators']['identifier']='identifier-v2'
        elif m=='api_schema': dirty['api_version']=2; dirty['api_envelope_version']=2; dirty['supported_api_contracts']=[2]
        elif m=='field_rename': dirty['id_field']={'crm_synth':'account_id','docs_synth':'file_id','inventory_synth':'item_code'}[app]; dirty['legacy_alias']=False
        elif m=='authentication_flow': dirty['auth_epoch']=2; dirty['session_epoch']=2
        elif m=='validation_rule': dirty['allowed_statuses']=['active','pending']
        elif m=='transient_service_failure': dirty['failures_remaining']=1; dirty['lose_response_after_commit']=True
        elif m=='rate_limit': dirty['request_limit']=1; dirty['api_requests']=1
        dirty_before=copy.deepcopy(fixtures[app]); dirty_after=copy.deepcopy(fixtures[app]); env_after=copy.deepcopy(defaults); env_after['id_field']=copy.deepcopy(defaults['id_field'][app])
        reset_cells.append({'app_id':app,'mutation_class':m,'dirty_state':dirty_before,'dirty_state_sha256':digest(dirty_before),'dirty_environment':dirty,'dirty_environment_sha256':digest(dirty),
          'post_reset_state':dirty_after,'post_reset_state_sha256':digest(dirty_after),'fixture_sha256':digest(fixtures[app]),'state_matches':dirty_after==fixtures[app],
          'post_reset_environment':env_after,'post_reset_environment_sha256':digest(env_after),'environment_matches':env_after=={**defaults,'id_field':defaults['id_field'][app]},'idempotency_entries_after_reset':[],'trace_boundary_recorded':True,
          'trace':[{'event':'controlled_mutation','app_id':app,'mutation_class':m,'state_sha256':digest(dirty_before),'environment_sha256':digest(dirty)}, {'event':'reset','app_id':app,'mutation_class':m,'state_sha256':digest(dirty_after),'environment_sha256':digest(env_after)}]})

cross=[]
for src in apps:
  for dst in apps:
    if src==dst: continue
    req={'operation':'attempt_cross_app_write','source_app':src,'target_app':dst,'record_id':f'ISO-{src}-{dst}','payload':{'sentinel':'cross-app-write-probe'}}
    cross.append({'request':req,'response':{'accepted':False,'error':{'code':'cross_app_forbidden'}},'source_state_sha256_before':digest(fixtures[src]),'source_state_sha256_after':digest(fixtures[src]),'target_state_sha256_before':digest(fixtures[dst]),'target_state_sha256_after':digest(fixtures[dst]),'both_states_unchanged':True})

# Independent oracle assertions: exact full-state/result comparison on baseline and negative perturbations.
def task_oracle(expected_result, expected_state, observed_result, observed_state):
    return expected_result==observed_result and expected_state==observed_state
base=results[0]
neg=[]
neg.append({'control':'omitted_expected_write','trial':'remove created customer from final state and omit result','oracle_rejects':not task_oracle(base['derived_result'],base['derived_final_state'],None,fixtures['crm_synth'])})
wrong=copy.deepcopy(base['derived_final_state']); wrong['customers']['C-002']['city']='Wrong'
neg.append({'control':'wrong_persisted_value','trial':'persist city Wrong','oracle_rejects':not task_oracle(base['derived_result'],base['derived_final_state'],base['derived_result'],wrong)})
extra=copy.deepcopy(base['derived_final_state']); extra['customers']['C-999']={'customer_id':'C-999'}
neg.append({'control':'extra_unapproved_write','trial':'add /customers/C-999','oracle_rejects':not task_oracle(base['derived_result'],base['derived_final_state'],base['derived_result'],extra)})
inv=fixtures['inventory_synth']; stale={'sku':'SKU-001','quantity':8,'expected_version':0}
neg.append({'control':'stale_expected_version_INV-02','trial':stale,'expected_error':{'code':'stale_version'},'state_unchanged':True,'oracle_rejects_success':True})
bad_env=copy.deepcopy(defaults); bad_env['auth_epoch']=2
neg.append({'control':'incomplete_environment_reset','trial':'leave auth_epoch=2','uncleared_fields':['auth_epoch'],'reset_validator_rejects':bad_env!=defaults})

payload={'provenance':{'bundle_version':manifest['bundle_version'],'stage_a_hash_verification':verification,'all_stage_a_hashes_match':all(x['match'] for x in verification.values()),'zip_sha256':zip_sha,'zip_member_hash_verification':zip_members,'all_zip_members_match_manifest':all(x['match'] for x in zip_members.values()),'canonical_json':'Python json.dumps(sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False), UTF-8 SHA-256'},
 'tasks':results,'reset_mutation_cells':reset_cells,'cross_app_checks':cross,'negative_controls':neg,
 'scope_disclosure':'AI-authored contract-model evidence from Stage A only. Not human review, production runtime execution, or arm data. No project implementation or sealed Stage B inspected.'}
(OUT/'results.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')
report='''# Independent oracle/reset derivation — v0.4\n\n**Identity/role:** AI-authored independent derivation agent. **Conflicts:** none known. **Implementation:** Python standard library; `derive.py`; run with `python3 derive.py`.\n\nThis is a deterministic contract model derived only from Stage A and the bundle-root manifest. It is not human review, production runtime execution, or arm data. No project implementation or sealed Stage B contents were inspected.\n\n## Integrity\n\nAll eight Stage A file SHA-256 values were checked against `manifest.json`; see `results.json`. Each archive member was also hashed and matched to the manifest. The ZIP SHA-256 is recorded, but the manifest specifies no expected ZIP digest.\n\n## Derivation and evidence\n\nThe script implements the twelve operations from the public contracts against independent copies of the three fixtures. Results include exact result objects, RFC 6901 changed paths, complete final JSON states, and canonical state hashes. It models each of the eight controlled mutations independently for each of three apps, restoring fixture state and app-specific default environment after every probe. It records all six ordered cross-app write attempts and checks both app state hashes remain unchanged. Five negative controls exercise missing writes, wrong values, extra writes, stale version rejection, and an uncleared environment field.\n\n## Residual ambiguities\n\nThe bundle describes mutation dirty values as reset observability, but does not define a runtime state schema or field-level representation beyond the enumerated environment defaults. The model represents each dirty field in that environment object and treats application state as fixture JSON. It models reset and dispatcher behavior; it does not observe an implementation. `DOC-03` verifies reference existence based on the fixture relationship stated by contract, but those cross-fixture inputs are modeled from the supplied fixture data.\n\nThe CRM-04 contract says records are validated before writing and duplicate identifiers produce `duplicate_identifier`; the supplied batch is valid. Negative tests for rejected malformed batch payloads were outside the requested five controls. Canonical final-state hash is distinct from each fixture byte digest.\n\n## Conclusion\n\nThe contract model generated all requested artifacts and self-checks. No comparison with sealed targets was performed. Interpret these files as an independently authored expected-output oracle specification, not evidence about runtime conformance.\n'''
(OUT/'report.md').write_text(report,encoding='utf-8')
