import hashlib,json,itertools
state=20261230
def bit():
 global state
 state ^= (state<<13)&0xffffffff; state ^= state>>17; state ^= (state<<5)&0xffffffff; state &= 0xffffffff
 return state&1
contexts=[(i,*[bit() for _ in range(4)]) for i in range(300)]
def run(data):
 rows=[]
 for m,d,e in itertools.product([0,1],repeat=3):
  scores=[0,0,0]
  for i,r,b,o,p in data:
   recall=b if m else None
   proposal=lambda reason: reason if d else o
   execute=lambda prop: prop if e else o
   scores[0]+=recall==b; scores[1]+=proposal(r)!=proposal(1-r); scores[2]+=execute(proposal(r))!=execute(1-proposal(r))
  rates=[x/len(data) for x in scores]
  rows.append(dict(cell=[m,d,e],rates=rates,passed=all(v>=.95 if t else v<=.05 for v,t in zip(rates,[m,d,e]))))
 return rows
def digest(prev,payload):return hashlib.sha256(json.dumps([prev,payload],separators=(',',':')).encode()).hexdigest()
chain=[];prev='GENESIS'
for payload in ['ancestor','transfer','descendant']:
 h=digest(prev,payload);chain.append((payload,h));prev=h
def verify(c):
 if not c:return 'UNKNOWN'
 prev='GENESIS'
 for payload,h in c:
  if digest(prev,payload)!=h:return 'INVALID'
  prev=h
 return 'VALID_FIXTURE'
result=dict(calibration=run(contexts[:100]),heldout=run(contexts[100:]),provenance=[verify(chain),verify([chain[0],('tampered',chain[1][1]),chain[2]]),verify(None)])
print(json.dumps(result))
assert all(r['passed'] for k in ['calibration','heldout'] for r in result[k]);assert result['provenance']==['VALID_FIXTURE','INVALID','UNKNOWN']
