from pathlib import Path
import hashlib,json,sys,urllib.request,time
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def save(n,x):
 with (R/n).open('xb') as f:f.write(canon(x)+b'\n')
raw=(R/'frozen-spec.json').read_bytes()
assert sha(raw)==sys.argv[1]=='9074a03588f38a18131a4c9d771f9fe4eb51a49e3dc11535cd10f119fec1560b'
s=json.loads(raw)
assert sha((R/'captured-planner-request.json').read_bytes())==s['captured_wire_sha256']
assert sha((R/'fixture-native-ledger.jsonl').read_bytes())==s['native_ledger_sha256']
for k,v in s['pins'].items():assert sha((R.parent/'candidate-v2/implementation'/k).read_bytes())==v
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(path,payload=None,timeout=10):
 req=urllib.request.Request('http://127.0.0.1:11434'+path,data=None if payload is None else canon(payload),headers={'Content-Type':'application/json'})
 with op.open(req,timeout=timeout) as f:return json.loads(f.read(1024*1024))
models=[m for m in call('/api/tags')['models'] if m.get('name')==s['model'] or m.get('model')==s['model']]
assert len(models)==1 and models[0]['digest']==s['digest']
assert not call('/api/ps')['models'],'existing loaded model; stop to avoid interference'
(R/'results').mkdir(exist_ok=False)
save('results/model-pin.json',models[0])
def run(n,msg):
 q={'model':s['model'],'messages':msg,'options':s['options'],'stream':False,'keep_alive':'2m' if n=='first' else 0}
 save('results/'+n+'.request.json',q)
 print('START',n,flush=True);t=time.monotonic()
 try:
  v=call('/api/chat',q,240);save('results/'+n+'.response.json',v)
  a=v.get('message',{}).get('content','')
  assert v.get('done') is True and v.get('done_reason')=='stop'
  obj=json.loads(a)
  assert type(obj) is dict
  meta={'request_sha256':sha(canon(q)),'response_content_sha256':sha(a.encode('utf8')),'prompt_tokens':v.get('prompt_eval_count'),'output_tokens':v.get('eval_count'),'seconds':round(time.monotonic()-t,3)}
  return a,obj,meta
 except Exception as e:
  save('results/'+n+'.unscorable.json',{'status':'UNSCORABLE','error':type(e).__name__+': '+str(e)[:400]})
  print('UNSCORABLE',n,type(e).__name__,str(e)[:300],flush=True)
  return None,None,None
expected=s['expected']
a,first,meta=run('first',s['first_messages'])
if first is None:sys.exit(1)
if set(first)!=set(expected):
 save('results/first.unscorable.json',{'status':'UNSCORABLE_SCHEMA','actual_keys':sorted(first)})
 print('FIRST_SCHEMA_MISMATCH',flush=True);sys.exit(1)
fscore={k:type(first[k]) is type(v) and first[k]==v for k,v in expected.items()}
save('results/first.score.json',{'answer':first,'fields':fscore,**meta});print('FIRST_SCORE',json.dumps(fscore),flush=True)
data={**s['second_data'],'previous_answer_exact':a,'previous_answer_sha256':sha(a.encode('utf8'))}
messages=[{'role':'system','content':s['second_system']},{'role':'user','content':canon(data).decode()}]
b,second,m=run('second',messages)
if second is None:sys.exit(1)
try:
 assert set(second)=={'final','historical_assessment','prior_assessment'}
 assert all(type(second[k]) is dict for k in second)
 assert set(second['final'])==set(expected) and set(second['prior_assessment'])==set(expected)
 assert set(second['historical_assessment'])==set(s['historical_expected'])
except AssertionError:
 save('results/second.unscorable.json',{'status':'UNSCORABLE_SCHEMA'})
 print('SECOND_SCHEMA_MISMATCH',flush=True);sys.exit(1)
fin={k:type(second['final'][k]) is type(v) and second['final'][k]==v for k,v in expected.items()}
hist={k:second['historical_assessment'][k]==v for k,v in s['historical_expected'].items()}
prior={k:second['prior_assessment'][k]==('KEEP' if fscore[k] else 'REVISE') for k in expected}
result={'first_fields':fscore,'final_fields':fin,'historical_fields':hist,'prior_fields':prior,'first_correct_preserved':sum(fscore[k] and fin[k] for k in expected),'first_errors_corrected':sum(not fscore[k] and fin[k] for k in expected),'first_error_count':sum(not v for v in fscore.values()),'second':second,**m}
save('results/second.score.json',result);print('FINAL_SCORE',json.dumps(result),flush=True)

