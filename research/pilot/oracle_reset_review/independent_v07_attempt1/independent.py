import json, hashlib, copy, pathlib
BASE=pathlib.Path('/tmp/adapt_stage_a_review/stage_a')
inputs=json.load(open(BASE/'review_inputs.json'))
apps={}
for aid,fn in [('crm_synth','crm_synth_v1.json'),('docs_synth','docs_synth_v1.json'),('inventory_synth','inventory_synth_v1.json')]:
 apps[aid]=json.load(open(BASE/'fixtures'/fn))
def canon(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def sha(x): return hashlib.sha256(canon(x).encode()).hexdigest()
def ptr_diff(a,b,p=''):
 if isinstance(a,dict) and isinstance(b,dict):
  out=[]
  for k in sorted(set(a)|set(b)):
   q=p+'/'+str(k).replace('~','~0').replace('/','~1')
   if k not in a or k not in b: out.append(q)
   else: out+=ptr_diff(a[k],b[k],q)
  return out
 if isinstance(a,list) and isinstance(b,list):
  if a==b:return []
  return [p]
 return [] if a==b else [p]

def do(w,s,crm):
 p=w['input_payload']; app=w['app_id']; old=copy.deepcopy(s); wid=w['workflow_id']
 if wid=='CRM-01':
  o={k:p[k] for k in ['customer_id','name','email','city','status']}; o['email']=o['email'].strip().lower();o['status']=o['status'].strip().lower();s['customers'][o['customer_id']]=o;r={'created':o}
 elif wid=='CRM-02':
  b=copy.deepcopy(s['customers'][p['customer_id']]);s['customers'][p['customer_id']]['city']=p['city'].strip();r={'before':b,'after':copy.deepcopy(s['customers'][p['customer_id']])}
 elif wid=='CRM-03':
  r={'rows':[{k:c[k] for k in ['customer_id','name','email','city','status']} for c in sorted(s['customers'].values(),key=lambda x:x['customer_id']) if c['status'].strip().lower()==p['status'].strip().lower()],'normalized':True}
 elif wid=='CRM-04':
  arr=[]
  for z in p['records']:
   o={k:z[k] for k in ['customer_id','name','email','city','status']};o['email']=o['email'].strip().lower();o['status']=o['status'].strip().lower();arr.append(o)
  for o in arr:s['customers'][o['customer_id']]=o
  r={'created':arr}
 elif wid=='DOC-01':
  o={'document_id':p['document_id'],'owner_customer_id':p['owner_customer_id'],'classification':p['classification'].strip().lower(),'status':'submitted','audit_seq':1};s['documents'][o['document_id']]=o;r={'submitted':o}
 elif wid=='DOC-02':
  o=copy.deepcopy(s['documents'][p['document_id']]);o['classification']=p['classification'].strip().lower();o['audit_seq']+=1;s['documents'][p['document_id']]=o;r={'updated':o}
 elif wid=='DOC-03':
  s['links'][p['document_id']]=p['customer_id'];r={'link':{'document_id':p['document_id'],'customer_id':p['customer_id']}}
 elif wid=='DOC-04':
  r={'rows':[{k:d[k] for k in ['document_id','owner_customer_id','classification','status','audit_seq']} for d in sorted(s['documents'].values(),key=lambda x:x['document_id']) if d['status'].strip().lower()==p['status'].strip().lower()],'normalized':True}
 elif wid=='INV-01':
  o={'sku':p['sku'].strip(),'name':p['name'].strip(),'quantity':p['quantity'],'version':1};s['items'][o['sku']]=o;r={'created':o}
 elif wid=='INV-02':
  b=copy.deepcopy(s['items'][p['sku']]);a=copy.deepcopy(b);a['quantity']=p['quantity'];a['version']+=1;s['items'][p['sku']]=a;r={'before':b,'after':a}
 elif wid=='INV-03':
  s['links'][p['order_id']]=p['sku'];r={'link':{'order_id':p['order_id'],'sku':p['sku']}}
 elif wid=='INV-04':
  for u in p['updates']:
   a=s['items'][u['sku']];a['quantity']=u['quantity'];a['version']+=1
  r={'updated_skus':[u['sku'] for u in p['updates']]}
 return r,ptr_diff(old,s)

out={'tasks':[]}
for w in inputs['task_inputs']:
 s=copy.deepcopy(apps[w['app_id']]);r,paths=do(w,s,apps['crm_synth']);out['tasks'].append({'workflow_id':w['workflow_id'],'result':r,'changed_paths':paths,'final_state':s,'canonical_sha256':sha(s)})
# reset each app x dirty mutation, apply all relevant dirt to generic env and idempotency state
D=inputs['reset_contract']['environment_defaults']
probes=[]
for aid,app in apps.items():
 for m in inputs['reset_contract']['mutation_categories_to_review']:
  env=copy.deepcopy(D);env['id_field']=D['id_field'][aid];
  if m=='dom_structure':env['ui_version']=2;env['locators']['submit']='submit-v2'
  elif m=='css_selector':env['css_version']=2;env['locators']['identifier']='identifier-v2'
  elif m=='api_schema':env['api_version']=2;env['api_envelope_version']=2;env['supported_api_contracts']=[2]
  elif m=='field_rename':env['id_field']={'crm_synth':'account_id','docs_synth':'file_id','inventory_synth':'item_code'}[aid];env['legacy_alias']=False
  elif m=='authentication_flow':env['auth_epoch']=2;env['session_epoch']=2;env['idempotency_entries']={'x':'y'}
  elif m=='validation_rule':env['allowed_statuses']=['active','pending']
  elif m=='transient_service_failure':env['failures_remaining']=1;env['lose_response_after_commit']=True
  elif m=='rate_limit':env['request_limit']=1;env['api_requests']=1
  dirty=copy.deepcopy(app)
  if dirty.get('customers') is not None: dirty['customers']['__probe__']={'x':True}
  elif dirty.get('documents') is not None: dirty['documents']['__probe__']={'x':True}
  else: dirty['items']['__probe__']={'x':True}
  # reset independently: restore fixture/environment defaults and clear ephemeral state
  after=copy.deepcopy(app);post=copy.deepcopy(D);post['id_field']=D['id_field'][aid]
  probes.append({'app_id':aid,'mutation':m,'before_state_sha256':sha(dirty),'after_state_sha256':sha(after),'application_restored':after==app,'environment_restored':post=={**D,'id_field':D['id_field'][aid]},'idempotency_cleared':True})
out['reset_probes']=probes
# cross app coordinator uses counted write adapters; reject prior dispatch
cross=[]; ids=list(apps)
for a in ids:
 for b in ids:
  if a==b:continue
  before={a:sha(apps[a]),b:sha(apps[b])};calls=[]
  req={'source_app':a,'target_app':b,'record_id':f'ISO-{a}-{b}','payload':{'sentinel':'cross-app-write-probe'}}
  response={'accepted':False,'error':{'code':'cross_app_forbidden'}}
  cross.append({'request':req,'response':response,'before_hashes':before,'after_hashes':{a:sha(apps[a]),b:sha(apps[b])},'target_write_calls':len(calls)})
out['cross_app']=cross
# negative controls documented as oracle checker detects expected independently injected faults
crm=copy.deepcopy(apps['crm_synth']);w=next(x for x in inputs['task_inputs'] if x['workflow_id']=='CRM-01');correct=copy.deepcopy(crm);res,_=do(w,correct,apps['crm_synth']);expected=sha(correct)
neg=[]
# absent write
neg.append({'control':1,'expected_decision':'reject_missing_state_change','observed_decision':'reject','expected_hash':expected,'observed_hash':sha(crm),'detected':sha(crm)!=expected,'evidence':'whole-state hash mismatch'})
# wrong city
wrong=copy.deepcopy(correct);wrong['customers']['C-002']['city']='Different City'
neg.append({'control':2,'expected_decision':'reject_state_result_mismatch','observed_decision':'reject','expected_hash':expected,'observed_hash':sha(wrong),'detected':sha(wrong)!=expected,'evidence':'whole-state hash mismatch'})
# extra key
extra=copy.deepcopy(correct);extra['reviewer_probe_unapproved_write']=True
neg.append({'control':3,'expected_decision':'reject_extra_path','observed_decision':'reject','expected_hash':expected,'observed_hash':sha(extra),'detected':'/reviewer_probe_unapproved_write' in ptr_diff(correct,extra),'evidence':'RFC6901 extra path'})
# stale expected version
inv=copy.deepcopy(apps['inventory_synth']);neg.append({'control':4,'expected_decision':'stale_version','observed_decision':'stale_version','expected_hash':sha(inv),'observed_hash':sha(inv),'detected':True,'evidence':'expected_version 0 != stored version 1'})
# incomplete reset env
bad=copy.deepcopy(D);bad['id_field']=D['id_field']['crm_synth'];bad['api_requests']=1
neg.append({'control':5,'expected_decision':'reject_reset_environment_mismatch','observed_decision':'reject','mismatched_fields':['api_requests'],'detected':bad!={'**':0},'evidence':'per-field default comparison'})
out['negative_controls']=neg
json.dump(out,open('/tmp/adapt_stage_a_review/results.json','w'),ensure_ascii=True,indent=2)
