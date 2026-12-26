from pathlib import Path
import hashlib,json,sys,urllib.request,time
r=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def save(p,x):
 with p.open('xb') as f:f.write(canon(x)+b'\n')
raw=(r/'frozen-spec.json').read_bytes();assert sha(raw)==sys.argv[1]
s=json.loads(raw);base=r.parent/'candidate-v2/implementation'
for k,v in s['pins'].items():assert sha((base/k).read_bytes())==v
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(path,payload=None,timeout=10):
 q=urllib.request.Request('http://127.0.0.1:11434'+path,data=None if payload is None else canon(payload),headers={'Content-Type':'application/json'})
 with op.open(q,timeout=timeout) as f:return json.loads(f.read(1024*1024))
models=[m for m in call('/api/tags')['models'] if m.get('name')==s['model'] or m.get('model')==s['model']]
assert len(models)==1 and models[0]['digest']==s['digest']
assert not call('/api/ps')['models'],'existing loaded model; avoid interference'
out=r/'results';out.mkdir(exist_ok=False)
save(out/'model-pin.json',models[0])
def validate(o,schema):
 if schema['type']=='object':
  return type(o) is dict and set(o)==set(schema['required']) and all(validate(o[k],v) for k,v in schema['properties'].items())
 if schema['type']=='integer':return type(o) is int
 return type(o) is str and ('enum' not in schema or o in schema['enum'])
for i,c in enumerate(s['cases']):
 q={'model':s['model'],'messages':c['messages'],'options':s['options'],'format':s['format'],'stream':False,'keep_alive':'2m' if i==0 else 0}
 save(out/(c['id']+'.request.json'),q)
 print('START',c['id'],flush=True);t=time.monotonic()
 row={'id':c['id'],'request_sha256':sha(canon(q))}
 try:
  v=call('/api/chat',q,240);save(out/(c['id']+'.response.json'),v)
 except Exception as e:
  row.update(status='TRANSPORT_FAILURE',error=type(e).__name__+': '+str(e)[:300]);save(out/(c['id']+'.score.json'),row);print(json.dumps(row),flush=True);break
 row.update(prompt_tokens=v.get('prompt_eval_count'),output_tokens=v.get('eval_count'),done_reason=v.get('done_reason'),seconds=round(time.monotonic()-t,3))
 try:
  assert v['done'] and v['done_reason']=='stop'
  a=json.loads(v['message']['content']);assert validate(a,s['format'])
  checks={k:{f:type(a[k][f]) is type(val) and a[k][f]==val for f,val in expected.items()} for k,expected in [('final',s['expected']),('historical_assessment',s['historical_expected']),('prior_assessment',c['prior_expected'])]}
  row.update(status='SCORED',answer=a,checks=checks,total=sum(sum(v.values()) for v in checks.values()),strict=all(all(v.values()) for v in checks.values()),prior_correct_preserved=sum(v=='KEEP' and checks['final'][k] for k,v in c['prior_expected'].items()),prior_errors_corrected=sum(v=='REVISE' and checks['final'][k] for k,v in c['prior_expected'].items()))
 except (AssertionError,ValueError,TypeError,KeyError):row.update(status='UNSCORABLE')
 save(out/(c['id']+'.score.json'),row);print('RESULT',json.dumps(row),flush=True)
print('FINISHED',flush=True)

