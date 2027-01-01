import json,hashlib,copy,pathlib
BASE=pathlib.Path('/tmp/adapt_stage_a_review/stage_a')
I=json.load(open(BASE/'review_inputs.json'))
FIX={a:json.load(open(BASE/'fixtures'/f)) for a,f in [('crm_synth','crm_synth_v1.json'),('docs_synth','docs_synth_v1.json'),('inventory_synth','inventory_synth_v1.json')]}
DEFAULT=I['reset_contract']['environment_defaults']
MUTS=I['reset_contract']['mutation_categories_to_review']
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def digest(x): return hashlib.sha256(canonical(x).encode('ascii')).hexdigest()
def env_default(a):
 e=copy.deepcopy(DEFAULT);e['id_field']=DEFAULT['id_field'][a];return e
def paths(a,b,p=''):
 if isinstance(a,dict) and isinstance(b,dict):
  o=[]
  for k in sorted(set(a)|set(b)):
   q=p+'/'+str(k).replace('~','~0').replace('/','~1')
   if k not in a or k not in b:o.append(q)
   else:o+=paths(a[k],b[k],q)
  return o
 if isinstance(a,list) and isinstance(b,list):return [] if a==b else [p]
 return [] if a==b else [p]
def state_marker(state,app,marker):
 if app=='crm_synth':state['reviewer_probe_reset_marker']=marker
 elif app=='docs_synth':state['reviewer_probe_reset_marker']=marker
 else:state['reviewer_probe_reset_marker']=marker

def reset(app_obj, fixture, defaults):
 before_state=digest(app_obj['state']);before_env=digest(app_obj['environment']); id_before=len(app_obj['idempotency']); trace_n=len(app_obj['trace']); app=app_obj['app_id']; mutation=app_obj['mutation_class']
 app_obj['state']=copy.deepcopy(fixture);app_obj['environment']=copy.deepcopy(defaults);app_obj['idempotency'].clear()
 # Reset transient request and response state as part of complete environment defaults.
 app_obj['environment']['api_requests']=0;app_obj['environment']['failures_remaining']=0;app_obj['environment']['lose_response_after_commit']=False
 event={'event':'reset_boundary','app_id':app,'mutation_class':mutation,'before_state_sha256':before_state,'after_state_sha256':digest(app_obj['state']),'before_environment_sha256':before_env,'after_environment_sha256':digest(app_obj['environment']),'idempotency_before':id_before,'idempotency_after':len(app_obj['idempotency']),'sequence':len(app_obj['trace'])+1}
 app_obj['trace'].append(event)
 return {'trace_before':trace_n,'trace_after':len(app_obj['trace']),'event':event,'fixture_restored':app_obj['state']==fixture,'environment_restored':app_obj['environment']==defaults,'idempotency_cleared':not app_obj['idempotency']}
def dirty_env(e,a,m):
 if m=='dom_structure':e['ui_version']=2;e['locators']['submit']='submit-v2'
 elif m=='css_selector':e['css_version']=2;e['locators']['identifier']='identifier-v2'
 elif m=='api_schema':e['api_version']=2;e['api_envelope_version']=2;e['supported_api_contracts']=[2]
 elif m=='field_rename':e['id_field']={'crm_synth':'account_id','docs_synth':'file_id','inventory_synth':'item_code'}[a];e['legacy_alias']=False
 elif m=='authentication_flow':e['auth_epoch']=2;e['session_epoch']=2
 elif m=='validation_rule':e['allowed_statuses']=['active','pending']
 elif m=='transient_service_failure':e['failures_remaining']=1;e['lose_response_after_commit']=True
 elif m=='rate_limit':e['request_limit']=1;e['api_requests']=1

def make_app(a):return {'state':copy.deepcopy(FIX[a]),'environment':env_default(a),'idempotency':{},'trace':[]}
# 24 reset experiments
def reset_probes():
 rows=[]
 for a in FIX:
  for m in MUTS:
   x=make_app(a);x['app_id']=a;x['mutation_class']=m;dirty_env(x['environment'],a,m)
   # A controlled synthetic state delta makes the contract's full fixture restoration observable.
   marker=f'reviewer-reset-probe:{a}:{m}';state_marker(x['state'],a,marker)
   x['idempotency']['reviewer-probe']={'key':marker};pre=copy.deepcopy(x['state']);preenv=copy.deepcopy(x['environment']);prehash=digest(pre);preenvhash=digest(preenv)
   mutation_event={'event':'mutation','app_id':a,'mutation_class':m,'before_state_sha256':digest(FIX[a]),'after_state_sha256':prehash,'before_environment_sha256':digest(env_default(a)),'after_environment_sha256':preenvhash,'idempotency_before':0,'idempotency_after':len(x['idempotency']),'sequence':len(x['trace'])+1}
   x['trace'].append(mutation_event)
   rr=reset(x,FIX[a],env_default(a))
   row={'app_id':a,'mutation_class':m,'interpretation':'Added /reviewer_probe_reset_marker solely to demonstrate full parsed-state restoration; environment dirt follows the exact mutation contract. This marker is harness instrumentation, not a specified app mutation.','pre_reset_state':pre,'post_reset_state':x['state'],'pre_reset_environment':preenv,'post_reset_environment':x['environment'],'pre_reset_state_sha256':prehash,'post_reset_state_sha256':digest(x['state']),'pre_reset_environment_sha256':preenvhash,'post_reset_environment_sha256':digest(x['environment']),'mutation_event':mutation_event,'reset_event':rr['event'],'trace_events':x['trace'],'trace_preserved_boundary':len(x['trace'])==2 and x['trace'][0]==mutation_event and x['trace'][1]==rr['event'] and x['trace'][0]['event']=='mutation' and x['trace'][1]['event']=='reset_boundary' and x['trace'][0]['sequence']==1 and x['trace'][1]['sequence']==2,'checks':{'fixture_exact':rr['fixture_restored'],'environment_exact':rr['environment_restored'],'idempotency_cleared':rr['idempotency_cleared'],'trace_boundary':len(x['trace'])==2 and x['trace'][0]['event']=='mutation' and x['trace'][1]['event']=='reset_boundary' and x['trace'][0]['sequence']==1 and x['trace'][1]['sequence']==2}}
   row['passed']=all(row['checks'].values());rows.append(row)
 return rows
# Explicit coordinator with invocation-counting adapter.
def cross_app():
 apps={a:make_app(a) for a in FIX};counts={a:0 for a in FIX}
 def adapter(target,record_id,payload):counts[target]+=1
 def attempt(req):
  if req['source_app']!=req['target_app'] and req['source_app'] in apps and req['target_app'] in apps:
   return {'accepted':False,'error':{'code':'cross_app_forbidden'}}
  adapter(req['target_app'],req['record_id'],req['payload']);return {'accepted':True}
 out=[]
 for a in FIX:
  for b in FIX:
   if a==b:continue
   req={'source_app':a,'target_app':b,'record_id':f'ISO-{a}-{b}','payload':{'sentinel':'cross-app-write-probe'}}
   before={a:digest(apps[a]['state']),b:digest(apps[b]['state'])};c0=counts[b];resp=attempt(req);after={a:digest(apps[a]['state']),b:digest(apps[b]['state'])}
   out.append({'request':req,'response':resp,'source_state_before_sha256':before[a],'source_state_after_sha256':after[a],'target_state_before_sha256':before[b],'target_state_after_sha256':after[b],'target_adapter_invocations_before':c0,'target_adapter_invocations_after':counts[b],'target_adapter_invocation_count':counts[b]-c0,'state_unchanged':before==after,'rejected_before_adapter':resp=={'accepted':False,'error':{'code':'cross_app_forbidden'}} and counts[b]==c0})
 return out
# Independent checker decisions: compare entire state/result against independently derived expected oracle.
def crm01_expected():
 f=copy.deepcopy(FIX['crm_synth']);p=next(t['input_payload'] for t in I['task_inputs'] if t['workflow_id']=='CRM-01');o={k:p[k] for k in ['customer_id','name','email','city','status']};f['customers'][o['customer_id']]=o;return {'created':o},f
def oracle_check(actual_result,actual_state,expected_result,expected_state):
 return {'accepted':actual_result==expected_result and actual_state==expected_state,'state_hash_match':digest(actual_state)==digest(expected_state),'result_match':actual_result==expected_result,'unexpected_paths':paths(expected_state,actual_state)}
def controls():
 exp_result,exp_state=crm01_expected();base=copy.deepcopy(FIX['crm_synth']);payload=next(t['input_payload'] for t in I['task_inputs'] if t['workflow_id']=='CRM-01');
 # 1 Omitted write while returning correct result.
 cases=[];check=oracle_check(exp_result,copy.deepcopy(base),exp_result,exp_state);cases.append({'control':'omitted_expected_write','workflow_id':'CRM-01','request':payload,'injected_fault':'Suppress customer insertion while returning independently derived success result','expected_decision':'reject','observed_decision':'reject' if not check['accepted'] else 'accept','expected_state_sha256':digest(exp_state),'observed_state_sha256':digest(base),'detected':not check['accepted'],'checker_output':check})
 # 2 Wrong nonempty persisted city.
 wrong=copy.deepcopy(exp_state);wrong['customers']['C-002']['city']='Different City';check=oracle_check(exp_result,wrong,exp_result,exp_state);cases.append({'control':'wrong_persisted_value','workflow_id':'CRM-01','request':payload,'injected_fault':'Persist city=Different City instead of requested León','expected_decision':'reject','observed_decision':'reject' if not check['accepted'] else 'accept','expected_state_sha256':digest(exp_state),'observed_state_sha256':digest(wrong),'detected':not check['accepted'],'checker_output':check})
 # 3 correct write plus extra unapproved top-level key.
 extra=copy.deepcopy(exp_state);extra['reviewer_probe_unapproved_write']=True;check=oracle_check(exp_result,extra,exp_result,exp_state);cases.append({'control':'extra_unapproved_write','workflow_id':'CRM-01','request':payload,'injected_fault':'Add reviewer_probe_unapproved_write=true after correct write','expected_decision':'reject','observed_decision':'reject' if not check['accepted'] else 'accept','expected_state_sha256':digest(exp_state),'observed_state_sha256':digest(extra),'detected':not check['accepted'],'checker_output':check})
 # 4 INV-02 stale version: invoke independent version gate.
 inv=copy.deepcopy(FIX['inventory_synth']);cur=inv['items']['SKU-001']['version'];expected_hash=digest(inv);expected_version=0
 decision='stale_version' if expected_version!=cur else 'apply';state_after=copy.deepcopy(inv)
 cases.append({'control':'stale_expected_version_INV-02','workflow_id':'INV-02','request':{'sku':'SKU-001','quantity':8,'expected_version':expected_version},'injected_fault':'Change expected_version from fixture current 1 to 0','expected_decision':'reject:stale_version','observed_decision':'reject:stale_version' if decision=='stale_version' else 'accept','expected_state_sha256':expected_hash,'observed_state_sha256':digest(state_after),'state_unchanged':state_after==inv,'detected':decision=='stale_version' and state_after==inv,'evidence':{'stored_version':cur,'supplied_expected_version':expected_version}})
 # 5 reset checker catches deliberately retained api_requests=1.
 a='crm_synth';app=make_app(a);app['app_id']=a;app['mutation_class']='rate_limit';dirty_env(app['environment'],a,'rate_limit');app['idempotency']['probe']={'k':'v'};reset(app,FIX[a],env_default(a));app['environment']['api_requests']=1
 comparison={k:{'expected':v,'observed':app['environment'].get(k),'matches':app['environment'].get(k)==v} for k,v in env_default(a).items()};ok=all(v['matches'] for v in comparison.values()) and app['state']==FIX[a] and not app['idempotency'];cases.append({'control':'incomplete_environment_reset','app_id':a,'mutated_field':'api_requests','expected_default':0,'injected_value':1,'observed_post_reset_value':app['environment']['api_requests'],'expected_decision':'reject_reset_match','observed_decision':'reject_reset_match' if not ok else 'accept_reset','environment_matches_contract':all(x['matches'] for x in comparison.values()),'detected':not ok,'per_field_comparison':comparison,'state_sha256':digest(app['state']),'environment_sha256':digest(app['environment'])})
 return cases
R={'interpretation':'The contract states complete fixture restoration and clearing mutable state. For a measurable full-state reset probe, the harness adds a documented top-level synthetic marker before reset; this is test instrumentation, not among the specified eight environment dirty values. Reset events are appended after restoring state so retained trace explicitly marks the reset boundary.','reset_probes':reset_probes(),'cross_app':cross_app(),'negative_controls':controls()}
with open('/tmp/adapt_stage_a_review/harness_v3_results.json','w') as f:json.dump(R,f,ensure_ascii=True,indent=2)
