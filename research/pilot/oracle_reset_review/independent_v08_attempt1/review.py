import json, hashlib, copy, unicodedata
from pathlib import Path
ROOT=Path('/tmp/v08-review/stage_a')
def load(p): return json.loads((ROOT/p).read_text())
def canon(v): return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
fixtures={a:load('fixtures/'+f) for a,f in [('crm_synth','crm_synth_v1.json'),('docs_synth','docs_synth_v1.json'),('inventory_synth','inventory_synth_v1.json')]}
def norm(s): return unicodedata.normalize('NFC',s.strip())
def customer(r): return {'customer_id':norm(r['customer_id']),'name':norm(r['name']),'email':norm(r['email']).lower(),'city':norm(r['city']),'status':norm(r['status']).lower()}
def run(w,p,s,crm):
 if w=='CRM-01':
  x=customer(p); s['customers'][x['customer_id']]=x; return {'created':x}
 if w=='CRM-02':
  x=s['customers'][p['customer_id']]; before=copy.deepcopy(x); x['city']=norm(p['city']); return {'before':before,'after':copy.deepcopy(x)}
 if w=='CRM-03':
  st=norm(p['status']).lower(); rows=[{k:v for k,v in customer(x).items()} for x in s['customers'].values() if norm(x['status']).lower()==st]; return {'rows':sorted(rows,key=lambda x:x['customer_id']),'normalized':True}
 if w=='CRM-04':
  xs=[customer(x) for x in p['records']]
  for x in xs:s['customers'][x['customer_id']]=x
  return {'created':xs}
 if w=='DOC-01':
  x={'document_id':norm(p['document_id']),'owner_customer_id':norm(p['owner_customer_id']),'classification':norm(p['classification']),'status':'submitted','audit_seq':1};s['documents'][x['document_id']]=x;return {'submitted':x}
 if w=='DOC-02':
  x=s['documents'][p['document_id']];x['classification']=norm(p['classification']);x['audit_seq']+=1;return {'updated':copy.deepcopy(x)}
 if w=='DOC-03':
  s['links'][p['document_id']]=p['customer_id'];return {'link':{'document_id':p['document_id'],'customer_id':p['customer_id']}}
 if w=='DOC-04':
  rows=[{k:v for k,v in x.items() if k in ('document_id','owner_customer_id','classification','status','audit_seq')} for x in s['documents'].values() if x['status'].strip().lower()==p['status'].strip().lower()];return {'rows':sorted(rows,key=lambda x:x['document_id']),'normalized':True}
 if w=='INV-01':
  x={'sku':norm(p['sku']),'name':norm(p['name']),'quantity':p['quantity'],'version':1};s['items'][x['sku']]=x;return {'created':x}
 if w=='INV-02':
  x=s['items'][p['sku']];before=copy.deepcopy(x);x['quantity']=p['quantity'];x['version']+=1;return {'before':before,'after':copy.deepcopy(x)}
 if w=='INV-03':
  s['links'][p['order_id']]=p['sku'];return {'link':{'order_id':p['order_id'],'sku':p['sku']}}
 if w=='INV-04':
  for x in p['updates']:s['items'][x['sku']]['quantity']=x['quantity'];s['items'][x['sku']]['version']+=1
  return {'updated_skus':[x['sku'] for x in p['updates']]}
def paths(a,b,p=''):
 if type(a)==dict and type(b)==dict:
  out=[]
  for k in sorted(set(a)|set(b)):
   q=p+'/'+str(k).replace('~','~0').replace('/','~1')
   if k not in a or k not in b:out.append(q)
   else:out+=paths(a[k],b[k],q)
  return out
 if type(a)==list and type(b)==list:
  out=[]
  for i in range(max(len(a),len(b))):
   q=p+'/'+str(i)
   if i>=len(a) or i>=len(b):out.append(q)
   else:out+=paths(a[i],b[i],q)
  return out
 return [] if a==b else [p or '/']
inputs=load('review_inputs.json'); out=[]
for t in inputs['task_inputs']:
 w=t['workflow_id']; app=t['app_id']; s=copy.deepcopy(fixtures[app]); before=copy.deepcopy(s); result=run(w,t['input_payload'],s,fixtures['crm_synth']);out.append({'workflow_id':w,'result':result,'changed_paths':paths(before,s),'final_state':s,'final_state_sha256':canon(s)})
print(json.dumps(out,ensure_ascii=False,indent=2))
