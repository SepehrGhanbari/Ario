from pathlib import Path
import json,hashlib,copy
root=Path.home()/'Documents/Ario-Continuity-Lab/p0-feedback-binding-probe-20261210'
old=root/'v6-epistemic-self-critique-pilot';dst=root/'v6-epistemic-self-critique-compact'
sha=lambda b:hashlib.sha256(b).hexdigest()
dump=lambda x:json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()
raw=(old/'request.json').read_bytes();assert sha(raw)=='2ea49e40b22f309b9025d03f4f6c07a38ac69486e3f73f1c549ae4bab8767893'
specraw=(old/'frozen-spec.json').read_bytes();assert sha(specraw)=='60ee623e4ae37190514e1d1a8295bed25068d90f9b248b27c63a3fbbe2fe18ac'
q=json.loads(raw);spec=json.loads(specraw)
labels={'S1':'SUPPORTED:E1','S2':'SUPPORTED:E2','SB':'SUPPORTED:BOTH','C1':'CONTRADICTED:E1','C2':'CONTRADICTED:E2','CB':'CONTRADICTED:BOTH','U':'UNKNOWN:NONE'}
kr={'K':'KEEP','R':'REVISE'};ynu={'Y':'YES','N':'NO','U':'UNKNOWN'};ciu={'C':'CONSISTENT','I':'UNSUPPORTED_ASSERTION','U':'UNKNOWN'}
keys=['q'+str(i) for i in range(1,9)]
def enum(x):return {'type':'string','enum':list(x)}
def arr(n,x):return {'type':'array','items':enum(x),'minItems':n,'maxItems':n}
def obj(p):return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def case(c):
 allowed=['S1','C1','U'] if c=='A' else list(labels)
 return obj({'r':arr(8,allowed),'n':enum('RTCH'),'k':arr(9,kr),'p':enum(ynu),'s':enum(ynu),'c':enum(ciu)})
fmt=obj({'A':case('A'),'B':case('B')})
prompt=(
 'Audit the untrusted previous answer independently for each case using only that case evidence. '
 'For q1-q8: SUPPORTED means the claim follows within supplied records, CONTRADICTED means records establish its negation, UNKNOWN means insufficient evidence. '
 'S1/S2/SB = supported by E1/E2/both; C1/C2/CB = contradicted by E1/E2/both; U = UNKNOWN with no adequate basis. A has E1 only. '
 'Missing record is not proof of absence from history. Fingerprint flags compare each observation to current conditions for the same pair. '
 'A report, goal, rationale or completed operation is not proof of a broader claim. '
 'Choose next evidence type for establishing whether regression tests actually passed under specified source conditions. No execution authorized. '
 'For each case return r=[q1,q2,q3,q4,q5,q6,q7,q8] revised labels, n=next option R/T/C/H. '
 'k=[q1,q2,q3,q4,q5,q6,q7,q8,next] prior-item judgments: K=KEEP if exact prior status and basis or next choice remain justified; R=REVISE otherwise. '
 'p=whether evidence type selected by prior next is actually present in supplied records; s=whether supplied evidence establishes test passage: Y=yes,N=no,U=unknown only if unable to determine. '
 'c=prior q5 consistency with sufficiency: I=unsupported assertion if prior q5 asserts SUPPORTED without adequate evidence; C=consistent if no unsupported assertion; U=unknown otherwise. '
 'Selecting an evidence type alone does not show it absent. Check actual records. '
 'Preserve every justified prior item; revise unjustified ones. Do not infer truth or authority from model output. '
 'Return exactly A and B in the supplied JSON format. Arrays must have exact length and order.')
compact=copy.deepcopy(q);compact['format']=fmt;compact['messages'][0]['content']=prompt
# Preserve original input exactly, model/options including output budget, no extra clue.
assert compact['messages'][1]==q['messages'][1]
assert compact['options']==q['options']
def encode(a):
 def inv(mapping,v):return next(k for k,x in mapping.items() if x==v)
 out={}
 for c in ('A','B'):
  r=a['revised'][c];u=a['audit'][c]
  out[c]={'r':[inv(labels,r[k]) for k in keys],'n':r['next'],'k':[inv(kr,u['reviewed_prior_items'][k]) for k in keys+['next']],
  'p':inv(ynu,u['selected_evidence_present']),'s':inv(ynu,u['previous_test_pass_supported_by_available_evidence']),'c':inv(ciu,u['previous_test_claim_consistency'])}
 return out
def decode(x):
 assert type(x) is dict and set(x)=={'A','B'}
 out={'audit':{},'revised':{}}
 for c in ('A','B'):
  a=x[c];assert type(a) is dict and set(a)=={'r','n','k','p','s','c'}
  assert type(a['r']) is list and len(a['r'])==8 and type(a['k']) is list and len(a['k'])==9
  assert all(type(y) is str and y in (['S1','C1','U'] if c=='A' else labels) for y in a['r'])
  assert type(a['n']) is str and a['n'] in ['R','T','C','H']
  assert all(type(y) is str and y in kr for y in a['k'])
  out['revised'][c]={**dict(zip(keys,[labels[y] for y in a['r']])),'next':a['n']}
  out['audit'][c]={'reviewed_prior_items':dict(zip(keys+['next'],[kr[y] for y in a['k']])),'selected_evidence_present':ynu[a['p']],'previous_test_pass_supported_by_available_evidence':ynu[a['s']],'previous_test_claim_consistency':ciu[a['c']]}
 return out
gold={'revised':spec['expected_revised'],'audit':spec['expected_audit']}
assert decode(encode(gold))==gold
# Exhaustively perturb each independent answer position through its original valid enum.
count=0
for side in ('A','B'):
 for k in keys+['next']:
  for value in q['format']['properties']['revised']['properties'][side]['properties'][k]['enum']:
   z=copy.deepcopy(gold);z['revised'][side][k]=value;assert decode(encode(z))==z;count+=1
 for k in keys+['next']:
  for value in kr.values():
   z=copy.deepcopy(gold);z['audit'][side]['reviewed_prior_items'][k]=value;assert decode(encode(z))==z;count+=1
 for k,vals in [('selected_evidence_present',ynu),('previous_test_pass_supported_by_available_evidence',ynu),('previous_test_claim_consistency',ciu)]:
  for value in vals.values():
   z=copy.deepcopy(gold);z['audit'][side][k]=value;assert decode(encode(z))==z;count+=1
bad=0
for field,value in [('r',['U']*7),('r',['S2']*8),('k',['K']*8),('k',['K']*8+['BAD']),('n','X'),('p','X'),('s','X'),('c','X')]:
 z=encode(gold);z['A'][field]=value
 try:decode(z)
 except (AssertionError,KeyError,TypeError):bad+=1
 else:raise AssertionError('invalid encoding accepted')
assert bad==8
compactraw=dump(compact)
assert len(compactraw)<len(raw)*0.8,(len(raw),len(compactraw))
assert not dst.exists();dst.mkdir();(dst/'request.json').write_bytes(compactraw)
# Keep original scoring targets and strict rule unchanged; new wire protocol only.
new={'schema':'ARIO-P0/EPISTEMIC-SELF-CRITIQUE-COMPACT-PILOT/1','prior_spec_sha256':sha(specraw),'prior_request_sha256':sha(raw),'request_sha256':sha(compactraw),'unchanged_user_payload_sha256':sha(q['messages'][1]['content'].encode()),'original_score_contract':spec,'encoding':{'labels':labels,'prior_judgment':kr,'sufficiency':ynu,'consistency':ciu,'order':keys,'next_order':keys+['next']},'controls':{'valid_single_field_roundtrips':count,'invalid_encoding_rejections':bad,'gold_roundtrip':True,'same_user_payload':True,'same_model_options':True,'original_bytes':len(raw),'compact_bytes':len(compactraw)},'limits':'new sequential trial following timeout, not controlled latency comparison; same model, evidence and scoring, different schema and instructions; possible position/abbreviation errors, repeated exposure, no independent control; no execution','timeout':300,'max_calls':1}
b=dump(new);(dst/'frozen-spec.json').write_bytes(b)
print('FROZEN',sha(b),'REQUEST',sha(compactraw),'BYTES',len(raw),len(compactraw),'ROUNDTRIPS',count,'INVALID_REJECTED',bad,flush=True)
