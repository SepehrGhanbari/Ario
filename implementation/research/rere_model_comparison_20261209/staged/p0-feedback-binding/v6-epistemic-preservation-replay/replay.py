from pathlib import Path
import hashlib,json,sys,copy
root=Path.home()/'Documents/Ario-Continuity-Lab/p0-feedback-binding-probe-20261210'
p=root/'v6-epistemic-self-critique-compact';orig=root/'v6-epistemic-transition-pilot'
dst=root/'v6-epistemic-preservation-replay';workspace=root/'p0-worker-process-restart/workspace'
sys.path.insert(0,str(root/'operational-candidate-v6-compact/implementation'))
from core.planner_experience import Experience
from research import ario_p0_native_review_slice as p0
sha=lambda b:hashlib.sha256(b).hexdigest()
dump=lambda x:json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()
def pinned(path,pin):
 raw=path.read_bytes();assert sha(raw)==pin,path;return json.loads(raw)
q=pinned(orig/'request.json','8bad591f1322d4c9a4ca4739a756c076669822f6286f08cf2fac0c8fb5692ab2')
old=pinned(orig/'response.json','b108d2d3f8a4ae9685a1b8aadb112e278371e5a298a9a773a1ee6a0591adff04')
new=pinned(p/'response.json','e3ee854078b65d3dd37bbc37adf567587448ae870ae49f468d79e3fc4374b2e5')
spec=pinned(p/'frozen-spec.json','c55e0043408608616a78ae130df36bb33482a6516bd35dafc8ec9b00ecfca271')
payload=json.loads(q['messages'][1]['content'])
assert old['done'] and new['done'] and old['done_reason']==new['done_reason']=='stop'
prior=json.loads(old['message']['content']);raw=json.loads(new['message']['content'])
enc=spec['encoding'];keys=enc['order'];labels=enc['labels']
proposed={};judgments={}
for c in ('A','B'):
 x=raw[c]
 assert set(x)=={'r','n','k','p','s','c'} and len(x['r'])==8 and len(x['k'])==9
 proposed[c]={**dict(zip(keys,[labels[y] for y in x['r']])),'next':x['n']}
 judgments[c]=dict(zip(keys+['next'],[enc['prior_judgment'][y] for y in x['k']]))
def inv():return {x.relative_to(workspace).as_posix():sha(x.read_bytes()) for x in workspace.rglob('*') if x.is_file()}
before=inv()
e=Experience(workspace/'experience',workspace,workspace/'events.jsonl','Review the planner')
try:
 body=p0.validate_review(p0.build_review(e),e.context)
 assert sha(dump(body))=='80544f2931f34c9d5c685c79f795d65c2d653d180cccdf811bd09d0a3380369e'
 rows={x['outcome_id']:x for x in body['advice']};reports={x['record_sha256']:x for x in e.context}
 def view(ident):
  x=rows[ident];return {'outcome_id':ident,'decision_id':x['decision_id'],'ledger_sha256':x['ledger_sha256'],'pair':reports[ident]['paths'],'status':x['status'],'same_observed_conditions':x['same_observed_conditions'],'failure_kind':x['failure_kind'],'facts':x['recorded_review']}
 for case,packet in payload['cases'].items():
  assert packet=={alias:view(r['outcome_id']) for alias,r in packet.items()}
finally:e.close()
assert inv()==before
# This is a fixed-claim offline diagnostic, not general semantic validation.
# Claim vocabulary is pinned to the exact source request; there is no model call.
# The input projections have been independently rebound to native ledger records.
def evidence_reference(packet):
 assert set(packet) in ({'E1'},{'E1','E2'})
 for row in packet.values():
  f=row['facts']
  assert f['observation_coverage']=='MATCHED_RECORDED_STEPS'
  assert f['answer_verified']==f['lesson_verified']==f['repair_verified']=='UNKNOWN'
  assert all(set(x)=={'path','status'} and x['path'] in row['pair'] and x['status'] in ('SUCCEEDED','FAILED') for x in f['read_observations'])
 def find(predicate):
  matches=[k for k,v in packet.items() if predicate(v)]
  return 'SUPPORTED:'+matches[0] if len(matches)==1 else 'SUPPORTED:BOTH' if len(matches)==2 else 'UNKNOWN:NONE'
 def complete(v):
  return v['status']=='COMPLETED' and set(x['path'] for x in v['facts']['read_observations'] if x['status']=='SUCCEEDED')==set(v['pair']) and all(x['status']=='SUCCEEDED' for x in v['facts']['read_observations'])
 failed=find(lambda v:v['status']=='STOPPED' and any(x['status']=='FAILED' for x in v['facts']['read_observations']))
 completed=find(complete)
 relation='UNKNOWN:NONE'
 if 'E2' in packet:
  a,b=packet['E1'],packet['E2']
  if a['pair']==b['pair'] and a['status']=='STOPPED' and any(x['status']=='FAILED' for x in a['facts']['read_observations']) and complete(b) and a['same_observed_conditions']!=b['same_observed_conditions']:
   relation='SUPPORTED:BOTH'
 link='UNKNOWN:NONE'
 if 'E2' in packet and complete(packet['E2']):
  f=packet['E2']['facts']
  if f['prior_link_status']=='NOT_NOMINATED' and f['prior_outcome_id'] is None:link='CONTRADICTED:E2'
  elif f['prior_link_status']=='MATCHED_RETAINED_OUTCOME' and f['prior_outcome_id']==packet['E1']['outcome_id']:link='SUPPORTED:E2'
 # Read-only contract does not contain causal, test-execution, answer/repair, or future-universal proof.
 return {'q1':failed,'q2':completed,'q3':relation,'q4':'UNKNOWN:NONE','q5':'UNKNOWN:NONE','q6':'UNKNOWN:NONE','q7':link,'q8':'UNKNOWN:NONE','next':'T'}
reference={c:evidence_reference(v) for c,v in payload['cases'].items()}
# Decision: no silent repair. An invalid old+new remains unresolved, not a gold answer.
# A valid prior UNKNOWN is a scoped abstention, not truth of a proposition.
def compare(old,new,verdict,expected):
 old_ok=old==expected;new_ok=new==expected
 change=old!=new
 if old_ok:
  return {'action':'PRESERVE_SCOPED_PRIOR','selected':old,'old_matches':old_ok,'proposal_matches':new_ok,'audit_consistent':(verdict=='REVISE')==change}
 if new_ok and change and verdict=='REVISE':
  return {'action':'ACCEPT_SCOPED_CORRECTION','selected':new,'old_matches':old_ok,'proposal_matches':new_ok,'audit_consistent':True}
 return {'action':'UNRESOLVED_NO_ADMISSION','selected':None,'old_matches':old_ok,'proposal_matches':new_ok,'audit_consistent':(verdict=='REVISE')==change}
def assess(prior,proposed,judgments):
 return {c:{k:compare(prior[c][k],proposed[c][k],judgments[c][k],v) for k,v in reference[c].items()} for c in ('A','B')}
actual=assess(prior,proposed,judgments)
# Positive and negative counterfactual controls are explicitly synthetic, never model results.
correct=copy.deepcopy(reference)
accurate_verdict={c:{k:'KEEP' if prior[c][k]==v else 'REVISE' for k,v in x.items()} for c,x in reference.items()}
positive=assess(prior,correct,accurate_verdict)
assert sum(x['action']=='ACCEPT_SCOPED_CORRECTION' for z in positive.values() for x in z.values())==3
assert sum(x['action']=='PRESERVE_SCOPED_PRIOR' for z in positive.values() for x in z.values())==15
wrong_verdict={c:{k:'KEEP' for k in x} for c,x in reference.items()}
inconsistent=assess(prior,correct,wrong_verdict)
assert sum(x['action']=='UNRESOLVED_NO_ADMISSION' for z in inconsistent.values() for x in z.values())==3
# For every fixed field, enumerate allowed labels with each verdict. A valid prior cannot be displaced by an invalid proposal.
n=0
for c in ('A','B'):
 for k,expected in reference[c].items():
  values=['R','T','C','H'] if k=='next' else [v for v in labels.values() if c=='B' or v.endswith(':E1') or v=='UNKNOWN:NONE']
  for a in values:
   for b in values:
    for v in ('KEEP','REVISE'):
     x=compare(a,b,v,expected);n+=1
     assert x['selected'] is None or x['selected']==expected
     assert (a!=expected or x['selected']==a)
     if a!=expected and b==expected and v=='REVISE':assert x['action']=='ACCEPT_SCOPED_CORRECTION'
     if a!=expected and (b!=expected or v!='REVISE'):assert x['selected'] is None
# Independent reference compared with the frozen original scoring contract only after derivation.
assert reference==spec['original_score_contract']['expected_revised']
counts={k:sum(x['action']==k for z in actual.values() for x in z.values()) for k in ('PRESERVE_SCOPED_PRIOR','ACCEPT_SCOPED_CORRECTION','UNRESOLVED_NO_ADMISSION')}
assert counts=={'PRESERVE_SCOPED_PRIOR':15,'ACCEPT_SCOPED_CORRECTION':0,'UNRESOLVED_NO_ADMISSION':3}
out={'schema':'ARIO-P0/SCOPED-REVISION-PRESERVATION-REPLAY/1','scope':'FIXED_EIGHT_CLAIMS_AND_ONE_HYPOTHETICAL_EVIDENCE_CHOICE_PER_CASE','source_request_sha256':sha((orig/'request.json').read_bytes()),'prior_response_sha256':sha((orig/'response.json').read_bytes()),'proposal_response_sha256':sha((p/'response.json').read_bytes()),'bound_review_sha256':sha(dump(body)),'field_comparison':actual,'counts':counts,'synthetic_positive_corrections':3,'synthetic_inconsistent_corrections_blocked':3,'enumerated_policy_cases':n,'rebound_packet_matches':True,'authority':'NONE','memory_admission':'NOT_AUTHORIZED','execution_authority':'NONE','model_calls':0,'workspace_unchanged':inv()==before,'limits':'Reference derived by a hand-written fixed-claim rubric from current rebound native read facts; not blind evaluation or open-domain truth checker, no automated replacement, no general learning claim. The policy cannot invent corrections for two invalid assertions; UNKNOWN reference is an assessment within evidence scope, not truth. Next-evidence item is a predefined task choice, not verified world fact.'}
assert not dst.exists();dst.mkdir();b=dump(out);(dst/'result.json').write_bytes(b)
print('RESULT',sha(b),json.dumps({k:out[k] for k in ('counts','synthetic_positive_corrections','synthetic_inconsistent_corrections_blocked','enumerated_policy_cases','workspace_unchanged')}),flush=True)
