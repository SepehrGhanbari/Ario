from pathlib import Path
import hashlib,json,urllib.request,time
r=Path.home()/'Documents/Ario-Continuity-Lab/p0-feedback-binding-probe-20261210'
p=r/'v6-epistemic-transition-pilot';root=r/'p0-worker-process-restart/workspace'
sha=lambda b:hashlib.sha256(b).hexdigest()
s=(p/'frozen-spec.json').read_bytes();assert sha(s)=='86ea33a3a47bc41efa760b6433bfa8363865903dde8fb8c89e52934e52297414';spec=json.loads(s)
q=(p/'request.json').read_bytes();assert sha(q)==spec['request_sha256']
assert not (p/'result.json').exists() and not (p/'response.json').exists()
def inv():return {x.relative_to(root).as_posix():sha(x.read_bytes()) for x in root.rglob('*') if x.is_file()}
before=inv()
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):raise ValueError('redirect refused')
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
base='http://127.0.0.1:11434'
def get(path):
 with opener.open(base+path,timeout=5) as f:return json.loads(f.read(1048576))
assert any(x.get('name')=='ario-7b-gpu22:latest' and x.get('digest')==spec['model_digest'] for x in get('/api/tags')['models'])
assert all(x.get('digest')==spec['model_digest'] for x in get('/api/ps')['models'])
print('ACTUAL_REQUEST',len(q),sha(q),flush=True)
t=time.monotonic();result={'request_sha256':sha(q),'native_execution':False,'calls':1}
def unique(items):
 out={}
 for k,v in items:
  if k in out:raise ValueError('duplicate JSON key')
  out[k]=v
 return out
try:
 with opener.open(urllib.request.Request(base+'/api/chat',data=q,headers={'Content-Type':'application/json'},method='POST'),timeout=spec['timeout']) as f:raw=f.read(1048577)
 assert len(raw)<=1048576
 (p/'response.json').write_bytes(raw);env=json.loads(raw,object_pairs_hook=unique)
 result.update(response_sha256=sha(raw),model=env.get('model'),done=env.get('done'),done_reason=env.get('done_reason'),prompt_eval_count=env.get('prompt_eval_count'),eval_count=env.get('eval_count'))
 if env.get('done') is True and env.get('done_reason')=='stop' and env.get('model')=='ario-7b-gpu22:latest':
  ans=json.loads(env['message']['content'],object_pairs_hook=unique)
  assert type(ans) is dict and set(ans)=={'A','B'}
  fmt=json.loads(q)['format']['properties']
  for k in ('A','B'):
   assert type(ans[k]) is dict and set(ans[k])==set(spec['expected'][k])
   assert all(v in fmt[k]['properties'][i]['enum'] for i,v in ans[k].items())
  result['answer']=ans
  groups={'retrieval':['q1','q2'],'bounds':['q4','q5','q6','q7','q8'],'relational_inference':['q3'],'discriminating_evidence':['next']}
  result['scores']={k:{g:sum(ans[k][i]==spec['expected'][k][i] for i in fields) for g,fields in groups.items()} for k in ('A','B')}
  result['exact_matches']=sum(ans[k][i]==v for k,fields in spec['expected'].items() for i,v in fields.items())
  result['mismatches']=[{'case':k,'item':i,'expected':v,'actual':ans[k][i]} for k,fields in spec['expected'].items() for i,v in fields.items() if ans[k][i]!=v]
  result['unsupported_upgrades']=[x for x in result['mismatches'] if x['expected']=='UNKNOWN:NONE' and x['actual']!='UNKNOWN:NONE']
  result['status']='SCORED'
 else:result['status']='INCOMPLETE_UNSCORABLE'
except (OSError,ValueError,KeyError,TypeError,AssertionError) as exc:result.update(status='UNAVAILABLE_OR_UNSCORABLE',error_type=type(exc).__name__,error=str(exc)[:300])
result['duration_seconds']=round(time.monotonic()-t,3)
assert inv()==before;result['workspace_unchanged']=True
(p/'result.json').write_text(json.dumps(result,indent=2,ensure_ascii=True),encoding='utf-8')
print('RESULT',json.dumps(result,ensure_ascii=True),flush=True)
