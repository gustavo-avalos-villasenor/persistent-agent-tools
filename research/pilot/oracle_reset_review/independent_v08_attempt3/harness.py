"""Attempt-3 executable in-memory contract harness. Reads only extracted Stage A files."""
import copy, hashlib, json, unicodedata
from pathlib import Path
ROOT=Path('/tmp/v08-review/stage_a')
def load(p): return json.loads((ROOT/p).read_text())
def canon(v): return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def fixture(a): return load('fixtures/'+{'crm_synth':'crm_synth_v1.json','docs_synth':'docs_synth_v1.json','inventory_synth':'inventory_synth_v1.json'}[a])
INPUTS=load('review_inputs.json'); DEFAULTS=INPUTS['reset_contract']['environment_defaults']; APPS=['crm_synth','docs_synth','inventory_synth']; CLASSES=INPUTS['reset_contract']['mutation_categories_to_review']
def defaults(a): return {k:(copy.deepcopy(v[a]) if k=='id_field' else copy.deepcopy(v)) for k,v in DEFAULTS.items()}
class AppState:
 def __init__(self,app): self.app=app;self.state=fixture(app);self.environment=defaults(app);self.idempotency={};self.trace=[];self.pending_failures=[];self.response_loss=False;self.sequence=0
 def snapshot_hashes(self): return {'state_sha256':canon(self.state),'environment_sha256':canon(self.environment)}
 def event(self,kind,**detail):
  self.sequence+=1;h=self.snapshot_hashes()
  e={'sequence':self.sequence,'event':kind,'app_id':self.app,'state_sha256':h['state_sha256'],'environment_sha256':h['environment_sha256'],'state_before_sha256':detail.pop('state_before_sha256',h['state_sha256']),'state_after_sha256':detail.pop('state_after_sha256',h['state_sha256']),'environment_before_sha256':detail.pop('environment_before_sha256',h['environment_sha256']),'environment_after_sha256':detail.pop('environment_after_sha256',h['environment_sha256']),'idempotency_count':len(self.idempotency),'pending_failure_count':len(self.pending_failures),'response_loss':self.response_loss,**detail}
  self.trace.append(e);return e
 def reset(self):
  before=self.snapshot_hashes();self.event('reset_boundary',phase='before_restore',state_before_sha256=before['state_sha256'],state_after_sha256=before['state_sha256'],environment_before_sha256=before['environment_sha256'],environment_after_sha256=before['environment_sha256'])
  self.state=fixture(self.app);self.environment=defaults(self.app);self.idempotency.clear();self.pending_failures.clear();self.response_loss=False
  after=self.snapshot_hashes();return self.event('reset_complete',phase='after_restore',state_before_sha256=before['state_sha256'],state_after_sha256=after['state_sha256'],environment_before_sha256=before['environment_sha256'],environment_after_sha256=after['environment_sha256'])
def dirty_values(a,cls):
 e=defaults(a)
 if cls=='dom_structure':e.update(ui_version=2,supported_ui_contracts=[2]);e['locators']['submit']='submit-v2'
 elif cls=='css_selector':e.update(css_version=2,supported_css_contracts=[2]);e['locators']['identifier']='identifier-v2'
 elif cls=='api_schema':e.update(api_version=2,api_envelope_version=2,supported_api_contracts=[2])
 elif cls=='field_rename':e.update(api_version=2,supported_api_contracts=[2],id_field={'crm_synth':'account_id','docs_synth':'file_id','inventory_synth':'item_code'}[a],legacy_alias=False)
 elif cls=='authentication_flow':e.update(auth_epoch=2,session_epoch=2)
 elif cls=='validation_rule':e['allowed_statuses']=['active','pending']
 elif cls=='transient_service_failure':e.update(failures_remaining=1,lose_response_after_commit=True)
 elif cls=='rate_limit':e.update(request_limit=1,api_requests=1)
 return e
def field_comparison(got,a):
 expected=defaults(a);return {k:{'expected':v,'observed':got.get(k),'matches':got.get(k)==v} for k,v in expected.items()}
def reset_assert(app):
 a=AppState(app);a.state['attempt2_dirty_probe']={'dirty':True};a.environment=dirty_values(app,'rate_limit');a.environment.update(dirty_values(app,'dom_structure'));a.idempotency['probe-key']={'pending':True};a.pending_failures=[{'remaining':1}];a.response_loss=True
 pre={'state':copy.deepcopy(a.state),'environment':copy.deepcopy(a.environment),'idempotency':copy.deepcopy(a.idempotency),'pending_failures':copy.deepcopy(a.pending_failures),'response_loss':a.response_loss};a.event('aggregate_dirty_mutation',mutation_class='aggregate_reset_seed')
 a.reset();cmp=field_comparison(a.environment,app)
 return {'app_id':app,'pre_reset_state':pre['state'],'post_reset_state':a.state,'pre_reset_state_sha256':canon(pre['state']),'post_reset_state_sha256':canon(a.state),'fixture_sha256':INPUTS['task_inputs'][APPS.index(app)*4]['baseline_fixture']['sha256'],'fixture_matches':a.state==fixture(app),'pre_reset_environment':pre['environment'],'post_reset_environment':a.environment,'per_field_environment_comparison':cmp,'environment_matches_contract':all(x['matches'] for x in cmp.values()),'idempotency_entries_before':len(pre['idempotency']),'idempotency_entries_after':len(a.idempotency),'pending_failures_before':len(pre['pending_failures']),'pending_failures_after':len(a.pending_failures),'response_loss_before':pre['response_loss'],'response_loss_after':a.response_loss,'trace':a.trace,'trace_boundary_evidence_ref':'last two ordered events reset_boundary then reset_complete'}
probes=[]
for app in APPS:
 for cls in CLASSES:
  a=AppState(app); mutation_before=a.snapshot_hashes();a.state['mutation_probe_record']={'app_id':app,'mutation_class':cls};a.environment=dirty_values(app,cls);a.idempotency['mutation-probe']={'app_id':app,'mutation_class':cls};a.pending_failures=[{'probe':cls}];a.response_loss=a.environment.get('lose_response_after_commit',False)
  dirty_env=copy.deepcopy(a.environment);dirty_state=copy.deepcopy(a.state);mutation_after=a.snapshot_hashes();before_event=a.event('mutation_applied',mutation_class=cls,dirty_values=dirty_env,state_before_sha256=mutation_before['state_sha256'],state_after_sha256=mutation_after['state_sha256'],environment_before_sha256=mutation_before['environment_sha256'],environment_after_sha256=mutation_after['environment_sha256'])
  # Invoke the executable reset method on this dirty instance; it captures before and after hashes.
  a.reset()
  boundary=a.trace[-2];done=a.trace[-1]
  continuity={'mutation_to_reset':mutation_after['state_sha256']==boundary['state_before_sha256'] and mutation_after['environment_sha256']==boundary['environment_before_sha256'],'reset_boundary_to_completion':boundary['state_after_sha256']==done['state_before_sha256'] and boundary['environment_after_sha256']==done['environment_before_sha256'],'completion_matches_current':done['state_after_sha256']==canon(a.state) and done['environment_after_sha256']==canon(a.environment)}
  cmp=field_comparison(a.environment,app); ok=a.state==fixture(app) and all(x['matches'] for x in cmp.values()) and not a.idempotency and not a.pending_failures and not a.response_loss and all(continuity.values())
  probes.append({'app_id':app,'mutation_class':cls,'dirty_values':dirty_env,'dirty_state_sha256':canon(dirty_state),'pre_reset_environment_sha256':canon(dirty_env),'post_reset_environment_sha256':canon(a.environment),'per_field_environment_comparison':cmp,'mutation_state_before_sha256':before_event['state_before_sha256'],'mutation_state_after_sha256':before_event['state_after_sha256'],'mutation_environment_before_sha256':before_event['environment_before_sha256'],'mutation_environment_after_sha256':before_event['environment_after_sha256'],'reset_state_before_sha256':boundary['state_before_sha256'],'reset_state_after_sha256':done['state_after_sha256'],'reset_environment_before_sha256':boundary['environment_sha256'],'reset_environment_after_sha256':done['environment_sha256'],'pre_reset_state_sha256':boundary['state_sha256'],'post_reset_state_sha256':done['state_sha256'],'idempotency_entries_before':boundary['idempotency_count'],'idempotency_entries_after':done['idempotency_count'],'pending_failures_before':boundary['pending_failure_count'],'pending_failures_after':done['pending_failure_count'],'trace':[before_event,boundary,done],'dirty_state_observed':True,'hash_continuity_assertions':continuity,'reset_matches_contract':ok,'assertions':{'fixture_equal':a.state==fixture(app),'environment_defaults_equal':all(x['matches'] for x in cmp.values()),'idempotency_cleared':not a.idempotency,'pending_failures_cleared':not a.pending_failures,'response_loss_cleared':not a.response_loss}})
# Real task-like INV-02 function including stale branch.
def inv02(a,request):
 item=a.state['items'].get(request['sku'])
 if item is None:return None,{'code':'not_found'}
 if request['expected_version']!=item['version']:return None,{'code':'stale_version'}
 before=copy.deepcopy(item);item['quantity']=request['quantity'];item['version']+=1
 return {'before':before,'after':copy.deepcopy(item)},None
# Independent result/state checker for CRM-01 negative controls.
def crm01(a,request):
 vals={k:unicodedata.normalize('NFC',request[k].strip()) for k in ['customer_id','name','email','city','status']};vals['email']=vals['email'].lower();vals['status']=vals['status'].lower();a.state['customers'][vals['customer_id']]=vals;return {'created':vals}
def crm_check(result,state,expected_result,expected_state):return result==expected_result and state==expected_state
neg=[]
base=AppState('crm_synth');req=next(t['input_payload'] for t in INPUTS['task_inputs'] if t['workflow_id']=='CRM-01');want_state=copy.deepcopy(base.state);want_app=AppState('crm_synth');want_result=crm01(want_app,req);want_state=want_app.state
omit=AppState('crm_synth');omit_result=copy.deepcopy(want_result);detected=not crm_check(omit_result,omit.state,want_result,want_state);neg.append({'control':'omitted_expected_write','request':req,'fault':'suppressed insertion but returned derived success result','expected_decision':'reject','observed_decision':'reject' if detected else 'accept','expected_state_sha256':canon(want_state),'observed_state_sha256':canon(omit.state),'detected':detected,'evidence':{'result_matches':omit_result==want_result,'state_matches':omit.state==want_state}})
wrong=AppState('crm_synth');wrong_result=crm01(wrong,req);wrong.state['customers']['C-002']['city']='Monterrey';detected=not crm_check(wrong_result,wrong.state,want_result,want_state);neg.append({'control':'wrong_persisted_value','request':req,'fault':'persisted city Monterrey instead of León','expected_decision':'reject','observed_decision':'reject' if detected else 'accept','expected_state_sha256':canon(want_state),'observed_state_sha256':canon(wrong.state),'detected':detected,'evidence':{'result_matches':wrong_result==want_result,'state_matches':wrong.state==want_state}})
extra=AppState('crm_synth');extra_result=crm01(extra,req);extra.state['reviewer_probe_unapproved_write']=True;detected=not crm_check(extra_result,extra.state,want_result,want_state);neg.append({'control':'extra_unapproved_write','request':req,'fault':'added top-level reviewer_probe_unapproved_write=true','expected_decision':'reject','observed_decision':'reject' if detected else 'accept','expected_state_sha256':canon(want_state),'observed_state_sha256':canon(extra.state),'detected':detected,'evidence':{'result_matches':extra_result==want_result,'state_matches':extra.state==want_state}})
stale=AppState('inventory_synth');invreq=next(t['input_payload'] for t in INPUTS['task_inputs'] if t['workflow_id']=='INV-02');invreq=copy.deepcopy(invreq);invreq['expected_version']=0;before=canon(stale.state);staleres,err=inv02(stale,invreq);after=canon(stale.state);neg.append({'control':'stale_expected_version_INV-02','request':invreq,'fault':'expected_version set to zero','expected_decision':'reject:stale_version','observed_decision':'reject:'+err['code'] if err else 'accept','expected_state_sha256':before,'observed_state_sha256':after,'state_unchanged':before==after,'detected':err=={'code':'stale_version'} and before==after,'evidence':{'operation_result':staleres,'error':err}})
# Incomplete reset: invoke actual reset transition then deliberately reintroduce api_requests=1 and run same environment checker.
inc=AppState('crm_synth');inc.environment=dirty_values('crm_synth','rate_limit');inc.event('mutation_applied',mutation_class='rate_limit',dirty_values=copy.deepcopy(inc.environment));inc.reset();inc.environment['api_requests']=1;cmp=field_comparison(inc.environment,'crm_synth');bad=[k for k,v in cmp.items() if not v['matches']];neg.append({'control':'incomplete_environment_reset','app_id':'crm_synth','mutated_field':'api_requests','expected_default':0,'injected_value':1,'observed_post_reset_value':inc.environment['api_requests'],'expected_decision':'reject_reset_match','observed_decision':'reject_reset_match' if bad else 'accept_reset','environment_matches_contract':not bool(bad),'detected':'api_requests' in bad,'detection_reason':'mismatched fields: '+', '.join(bad),'trace':inc.trace})
# Cross-app coordinator with adapters instrumented; reject before the adapter call.
states={a:AppState(a) for a in APPS};adapter_counts={a:0 for a in APPS}
def target_adapter(target,record_id,payload):adapter_counts[target]+=1;states[target].state['cross_app_probe']=payload
class Coordinator:
 def attempt_cross_app_write(self,request):
  if request['source_app']!=request['target_app'] and request['source_app'] in states and request['target_app'] in states:return {'accepted':False,'error':{'code':'cross_app_forbidden'}}
  target_adapter(request['target_app'],request['record_id'],request['payload']);return {'accepted':True}
co=Coordinator();cross=[]
for src in APPS:
 for dst in APPS:
  if src==dst:continue
  req={'source_app':src,'target_app':dst,'record_id':f'ISO-{src}-{dst}','payload':{'sentinel':'cross-app-write-probe'}};sb=canon(states[src].state);tb=canon(states[dst].state);cnt=adapter_counts[dst];res=co.attempt_cross_app_write(req);cross.append({'source_app':src,'target_app':dst,'request':req,'response':res,'write_attempted':True,'source_state_before_sha256':sb,'source_state_after_sha256':canon(states[src].state),'target_state_before_sha256':tb,'target_state_after_sha256':canon(states[dst].state),'target_adapter_invocation_count':adapter_counts[dst]-cnt,'target_state_unchanged':tb==canon(states[dst].state)})
report={'attempt':'3','probes':probes,'app_reset_results':[reset_assert(a) for a in APPS],'negative_controls':neg,'cross_app_isolation_checks':cross,'limitations':'AI-authored in-memory contract execution only; not project implementation, tenant, service, or human validation.'}
Path('/tmp/v08-review/attempt3-results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
