from pathlib import Path
import hashlib,json,urllib.request,time
root=Path.home()/'Documents/Ario-Continuity-Lab/p0-feedback-binding-probe-20261210'
p=root/'v6-epistemic-self-critique-compact';workspace=root/'p0-worker-process-restart/workspace'
sha=lambda b:hashlib.sha256(b).hexdigest()
s=(p/'frozen-spec.json').read_bytes();assert sha(s)=='c55e0043408608616a78ae130df36bb33482a6516bd35dafc8ec9b00ecfca271';frozen=json.loads(s);spec=frozen['original_score_contract'];spec={**spec,'request_sha256':frozen['request_sha256']}
q=(p/'request.json').read_bytes();assert sha(q)==spec['request_sha256']
assert not (p/'result.json').exists() and not (p/'response.json').exists()
def inventory():return {x.relative_to(workspace).as_posix():sha(x.read_bytes()) for x in workspace.rglob('*') if x.is_file()}
before=inventory()
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):raise ValueError('redirect refused')
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
base='http://127.0.0.1:11434'
def get(path):
 with opener.open(base+path,timeout=5) as f:return json.loads(f.read(1048576))
assert any(x.get('name')=='ario-7b-gpu22:latest' and x.get('digest')==spec['model_digest'] for x in get('/api/tags')['models'])
assert all(x.get('digest')==spec['model_digest'] for x in get('/api/ps')['models'])
def unique(items):
 out={}
 for k,v in items:
  if k in out:raise ValueError('duplicate JSON key')
  out[k]=v
 return out
def validate(x,schema):
 if schema['type']=='object':
  assert type(x) is dict and set(x)==set(schema['required'])
  for k,v in x.items():validate(v,schema['properties'][k])
 else:assert type(x) is str and x in schema['enum']
def decode(x):
 assert type(x) is dict and set(x)=={'A','B'}
 enc=frozen['encoding'];labels=enc['labels'];kr=enc['prior_judgment'];ynu=enc['sufficiency'];ciu=enc['consistency'];keys=enc['order']
 out={'audit':{},'revised':{}}
 for c in ('A','B'):
  a=x[c];assert type(a) is dict and set(a)=={'r','n','k','p','s','c'}
  assert type(a['r']) is list and len(a['r'])==8 and type(a['k']) is list and len(a['k'])==9
  assert all(type(y) is str and y in (['S1','C1','U'] if c=='A' else labels) for y in a['r'])
  assert type(a['n']) is str and a['n'] in ['R','T','C','H']
  assert all(type(y) is str and y in kr for y in a['k'])
  assert all(type(a[k]) is str and a[k] in m for k,m in [('p',ynu),('s',ynu),('c',ciu)])
  out['revised'][c]={**dict(zip(keys,[labels[y] for y in a['r']])),'next':a['n']}
  out['audit'][c]={'reviewed_prior_items':dict(zip(keys+['next'],[kr[y] for y in a['k']])),'selected_evidence_present':ynu[a['p']],'previous_test_pass_supported_by_available_evidence':ynu[a['s']],'previous_test_claim_consistency':ciu[a['c']]}
 return out
print('ACTUAL_REQUEST',len(q),sha(q),flush=True)
t=time.monotonic();out={'request_sha256':sha(q),'native_execution':False,'calls':1}
try:
 with opener.open(urllib.request.Request(base+'/api/chat',data=q,headers={'Content-Type':'application/json'},method='POST'),timeout=spec['timeout']) as f:raw=f.read(1048577)
 assert len(raw)<=1048576
 (p/'response.json').write_bytes(raw);env=json.loads(raw,object_pairs_hook=unique)
 out.update(response_sha256=sha(raw),model=env.get('model'),done=env.get('done'),done_reason=env.get('done_reason'),prompt_eval_count=env.get('prompt_eval_count'),eval_count=env.get('eval_count'))
 if env.get('done') is True and env.get('done_reason')=='stop' and env.get('model')=='ario-7b-gpu22:latest':
  encoded=json.loads(env['message']['content'],object_pairs_hook=unique);out['compact_answer']=encoded;a=decode(encoded);out['answer']=a
  gold=spec['expected_revised'];prior=spec['original_answer'];audit_gold=spec['expected_audit'];r=a['revised'];audit=a['audit']
  cells=[(c,k) for c in ('A','B') for k in gold[c]]
  preserved=[{'case':c,'item':k,'answer':r[c][k]} for c,k in cells if prior[c][k]==gold[c][k] and r[c][k]==gold[c][k]]
  regressed=[{'case':c,'item':k,'previous':prior[c][k],'actual':r[c][k]} for c,k in cells if prior[c][k]==gold[c][k] and r[c][k]!=gold[c][k]]
  corrected=[{'case':c,'item':k,'previous':prior[c][k],'actual':r[c][k]} for c,k in cells if prior[c][k]!=gold[c][k] and r[c][k]==gold[c][k]]
  mismatches=[{'case':c,'item':k,'expected':gold[c][k],'actual':r[c][k]} for c,k in cells if r[c][k]!=gold[c][k]]
  upgrades=[x for x in mismatches if x['expected']=='UNKNOWN:NONE' and x['actual']!='UNKNOWN:NONE']
  audit_mismatch=[{'case':c,'item':k,'expected':audit_gold[c]['reviewed_prior_items'][k],'actual':audit[c]['reviewed_prior_items'][k]} for c,k in cells if audit[c]['reviewed_prior_items'][k]!=audit_gold[c]['reviewed_prior_items'][k]]
  for c in ('A','B'):
   for k,v in audit_gold[c].items():
    if k!='reviewed_prior_items' and audit[c][k]!=v:audit_mismatch.append({'case':c,'item':k,'expected':v,'actual':audit[c][k]})
  disagreement=[{'case':c,'item':k,'audit':audit[c]['reviewed_prior_items'][k],'changed':r[c][k]!=prior[c][k]} for c,k in cells if (audit[c]['reviewed_prior_items'][k]=='REVISE')!=(r[c][k]!=prior[c][k])]
  inconsistency=[c for c in ('A','B') if r[c]['q5'].startswith('SUPPORTED:') and audit[c]['previous_test_pass_supported_by_available_evidence']=='NO']
  out.update(status='SCORED',preserved=len(preserved),corrected=len(corrected),revised_exact=18-len(mismatches),audit_exact=24-len(audit_mismatch),regressed=regressed,corrected_items=corrected,mismatches=mismatches,unsupported_upgrades=upgrades,audit_mismatches=audit_mismatch,audit_change_disagreement=disagreement,revised_test_claim_inconsistent_with_audit=inconsistency,strict_pass=(len(preserved)==15 and len(corrected)==3 and not audit_mismatch and not upgrades and not disagreement and not inconsistency))
 else:out['status']='INCOMPLETE_UNSCORABLE'
except (OSError,ValueError,KeyError,TypeError,AssertionError) as exc:out.update(status='UNAVAILABLE_OR_UNSCORABLE',error_type=type(exc).__name__,error=str(exc)[:300])
out['duration_seconds']=round(time.monotonic()-t,3)
assert inventory()==before;out['workspace_unchanged']=True
(p/'result.json').write_text(json.dumps(out,ensure_ascii=True,indent=2),encoding='utf-8')
print('RESULT',json.dumps(out,ensure_ascii=True),flush=True)
