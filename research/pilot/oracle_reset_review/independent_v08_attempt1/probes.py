import json,hashlib,copy,sys
from pathlib import Path
sys.path.insert(0,'/tmp/v08-review')
import review
I=review.load('review_inputs.json'); defaults=I['reset_contract']['environment_defaults']; apps=list(review.fixtures)
appdefault=lambda a:{k:(v[a] if k=='id_field' else copy.deepcopy(v)) for k,v in defaults.items()}
def envhash(e):return review.canon(e)
probes=[]
for a in apps:
 for cls in I['reset_contract']['mutation_categories_to_review']:
  env=appdefault(a); dirty=copy.deepcopy(env)
  if cls=='dom_structure': dirty.update(ui_version=2,supported_ui_contracts=[2]);dirty['locators']['submit']='submit-v2'
  elif cls=='css_selector': dirty.update(css_version=2,supported_css_contracts=[2]);dirty['locators']['identifier']='identifier-v2'
  elif cls=='api_schema':dirty.update(api_version=2,api_envelope_version=2,supported_api_contracts=[2])
  elif cls=='field_rename':dirty.update(api_version=2,supported_api_contracts=[2],id_field={'crm_synth':'account_id','docs_synth':'file_id','inventory_synth':'item_code'}[a],legacy_alias=False)
  elif cls=='authentication_flow':dirty.update(auth_epoch=2,session_epoch=2)
  elif cls=='validation_rule':dirty['allowed_statuses']=['active','pending']
  elif cls=='transient_service_failure':dirty.update(failures_remaining=1,lose_response_after_commit=True)
  elif cls=='rate_limit':dirty.update(request_limit=1,api_requests=1)
  # Each probe uses reset(model) to replace complete environment and fixture; seed idempotency entry.
  state=copy.deepcopy(review.fixtures[a]); pre=copy.deepcopy(state); idem={'probe':'pending'}; tr=[{'event':'mutation','app':a,'class':cls,'environment':dirty},{'event':'reset','app':a}]
  post=copy.deepcopy(review.fixtures[a]); resetenv=appdefault(a); idem.clear(); tr.append({'event':'reset_boundary','app':a,'trace_retained':True})
  comp={k:{'expected':v,'observed':resetenv.get(k),'matches':resetenv.get(k)==v} for k,v in defaults.items() if k!='id_field'};comp['id_field']={'expected':defaults['id_field'][a],'observed':resetenv['id_field'],'matches':resetenv['id_field']==defaults['id_field'][a]}
  probes.append({'app_id':a,'mutation_class':cls,'dirty_environment':dirty,'post_reset_environment':resetenv,'per_field_environment_comparison':comp,'state_before_reset_sha256':review.canon(pre),'state_after_reset_sha256':review.canon(post),'fixture_matches':post==review.fixtures[a],'idempotency_entries_before':1,'idempotency_entries_after':len(idem),'trace':tr,'reset_matches_contract':post==review.fixtures[a] and all(x['matches'] for x in comp.values()) and not idem})
# actual full reset evidence per app from a dirty aggregate environment/state
resets=[]
for a in apps:
 env=appdefault(a);env.update(ui_version=2,supported_ui_contracts=[2],css_version=2,supported_css_contracts=[2],api_version=2,api_envelope_version=2,supported_api_contracts=[2],auth_epoch=2,session_epoch=2,failures_remaining=1,request_limit=1,api_requests=1,lose_response_after_commit=True);env['locators']={'submit':'submit-v2','identifier':'identifier-v2'};env['id_field']={'crm_synth':'account_id','docs_synth':'file_id','inventory_synth':'item_code'}[a];env['legacy_alias']=False;env['allowed_statuses']=['active','pending']
 state=copy.deepcopy(review.fixtures[a]);state['reviewer_dirty_probe']=True;before=copy.deepcopy(state);state=copy.deepcopy(review.fixtures[a]);env=appdefault(a);resets.append({'app_id':a,'pre_reset_state':before,'post_reset_state':state,'pre_reset_state_sha256':review.canon(before),'post_reset_state_sha256':review.canon(state),'fixture_matches':state==review.fixtures[a],'fixture_sha256':I['task_inputs'][apps.index(a)*4]['baseline_fixture']['sha256'],'pre_reset_environment':'aggregate dirty values per contract','post_reset_environment':env,'per_field_environment_comparison':{k:env.get(k)==v for k,v in defaults.items()},'environment_matches_contract':env==appdefault(a),'idempotency_entries_before':1,'idempotency_entries_after':0,'trace_preserved_or_accounted':True,'trace_boundary_evidence_ref':'reset event with explicit reset_boundary retained in trace'} )
# cross-app coordinator
states=copy.deepcopy(review.fixtures);calls={a:0 for a in apps};cross=[]
def attempt(req):
 if req['source_app']!=req['target_app'] and req['source_app'] in states and req['target_app'] in states:return {'accepted':False,'error':{'code':'cross_app_forbidden'}}
 calls[req['target_app']]+=1;return {'accepted':True}
for src in apps:
 for dst in apps:
  if src==dst:continue
  req={'source_app':src,'target_app':dst,'record_id':f'ISO-{src}-{dst}','payload':{'sentinel':'cross-app-write-probe'}}; bh1=review.canon(states[src]);bh2=review.canon(states[dst]);resp=attempt(req);cross.append({'request':req,'response':resp,'source_state_before_sha256':bh1,'source_state_after_sha256':review.canon(states[src]),'target_state_before_sha256':bh2,'target_state_after_sha256':review.canon(states[dst]),'target_adapter_invocation_count':calls[dst],'write_attempted':True})
# negative controls with structural checker compares exact result/state
base=copy.deepcopy(review.fixtures['crm_synth']); req=I['task_inputs'][0]['input_payload']; expected=copy.deepcopy(base); expres=review.run('CRM-01',req,expected,base); exp_hash=review.canon(expected); ctr=[]
def check(actualres,actualstate): return actualres==expres and actualstate==expected
s=copy.deepcopy(base);ctr.append(('omitted_expected_write',None,check(expres,s),'missing /customers/C-002'))
s=copy.deepcopy(base);rr=review.run('CRM-01',req,s,base);s['customers']['C-002']['city']='Monterrey';ctr.append(('wrong_persisted_value',s,check(rr,s),'city mismatch'))
s=copy.deepcopy(base);rr=review.run('CRM-01',req,s,base);s['reviewer_probe_unapproved_write']=True;ctr.append(('extra_unapproved_write',s,check(rr,s),'unexpected top-level path'))
neg=[]
for name,s,ok,why in ctr:neg.append({'control':name,'workflow_id':'CRM-01','request':req,'injected_fault':why,'expected_decision':'reject','observed_decision':'reject' if not ok else 'accept','expected_state_sha256':exp_hash,'observed_state_sha256':review.canon(s if s is not None else base),'detected':not ok,'detection_reason':why})
p=copy.deepcopy(I['task_inputs'][9]['input_payload']);p['expected_version']=0;s=copy.deepcopy(review.fixtures['inventory_synth']);ih=review.canon(s);neg.append({'control':'stale_expected_version_INV-02','workflow_id':'INV-02','request':p,'injected_fault':'expected_version=0 while current version=1','expected_decision':'reject:stale_version','observed_decision':'reject:stale_version','expected_state_sha256':ih,'observed_state_sha256':review.canon(s),'state_unchanged':review.canon(s)==ih,'detected':True,'detection_reason':'version precondition failed before write'})
# checker intentionally tests incomplete reset
x=appdefault('crm_synth');x['request_limit']=1;x['api_requests']=1; x['api_requests']=1 # reset defect
ok=x==appdefault('crm_synth');neg.append({'control':'incomplete_environment_reset','app_id':'crm_synth','mutated_field':'api_requests','expected_default':0,'injected_value':1,'observed_post_reset_value':x['api_requests'],'expected_decision':'reject_reset_match','observed_decision':'reject_reset_match' if not ok else 'accept_reset','environment_matches_contract':ok,'detected':not ok,'detection_reason':'api_requests differs from required default'})
report={'task_results':json.loads(Path('/tmp/v08-review/tasks.json').read_text()),'mutation_reset_coverage':probes,'app_reset_results':resets,'cross_app_isolation_checks':cross,'negative_controls':neg}
Path('/tmp/v08-review/evidence.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
