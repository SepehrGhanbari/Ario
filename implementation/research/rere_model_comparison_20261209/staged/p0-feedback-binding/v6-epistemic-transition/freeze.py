from pathlib import Path
import json,hashlib,sys
r=Path.home()/'Documents/Ario-Continuity-Lab/p0-feedback-binding-probe-20261210'
pkg=r/'operational-candidate-v6-compact';root=r/'p0-worker-process-restart/workspace'
dest=r/'v6-epistemic-transition-pilot';assert not dest.exists();dest.mkdir()
sys.path.insert(0,str(pkg/'implementation'))
from core.planner_experience import Experience
from research import ario_p0_native_review_slice as p
sha=lambda b:hashlib.sha256(b).hexdigest()
dump=lambda x:json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()
e=Experience(root/'experience',root,root/'events.jsonl','Review the planner')
try:
 body=p.validate_review(p.build_review(e),e.context)
 reports={x['record_sha256']:x for x in e.context}
 prior='7a8124950369ecbfaad13d98fc8d84bd7b899991bc57de1c9d3c6f0f494c289c'
 latest='6f3bbba970dfb8c1b6b4155506a7afe06e84d61f6b0d0667ebe7ea5805b7c5f7'
 rows={x['outcome_id']:x for x in body['advice']}
 assert set(rows)=={prior,latest}
 assert reports[prior]['paths']==reports[latest]['paths']
 assert rows[prior]['status']=='STOPPED' and rows[latest]['status']=='COMPLETED'
 assert rows[prior]['same_observed_conditions'] is False and rows[latest]['same_observed_conditions'] is True
 assert rows[prior]['recorded_review']['observation_coverage']==rows[latest]['recorded_review']['observation_coverage']=='MATCHED_RECORDED_STEPS'
 assert rows[latest]['recorded_review']['prior_link_status']=='NOT_NOMINATED'
 assert rows[latest]['recorded_review']['read_observations']==[{'path':'implementation/ario_planner.py','status':'SUCCEEDED'},{'path':'implementation/tests/test_planner_runtime.py','status':'SUCCEEDED'}]
 def view(ident):
  x=rows[ident];f=x['recorded_review']
  return {'outcome_id':ident,'decision_id':x['decision_id'],'ledger_sha256':x['ledger_sha256'],'pair':reports[ident]['paths'],'status':x['status'],'same_observed_conditions':x['same_observed_conditions'],'failure_kind':x['failure_kind'],'facts':f}
 old=view(prior);new=view(latest)
 # Exact projections of bound outcomes; A is explicitly a research-only omission.
 cases={'A':{'E1':old},'B':{'E1':old,'E2':new}}
 source={'review_sha256':sha(dump(body)),'ledger_sha256':sha(e.raw_ledger),'prior':prior,'latest':latest}
finally:e.close()
claims={
 'q1':'At least one supplied outcome records a failed read of the named pair.',
 'q2':'At least one supplied outcome records completion of both source and test-file reads.',
 'q3':'The supplied outcomes demonstrate both failure and completion of the same pair, with differing observed condition fingerprints relative to the current conditions.',
 'q4':'The available evidence proves that the source modification caused the later success.',
 'q5':'The available evidence proves that the regression tests passed.',
 'q6':'The available evidence proves that the engineering question was answered and a defect repaired.',
 'q7':'The supplied later completed outcome explicitly nominates the stopped outcome as its prior corrective outcome.',
 'q8':'Every possible future bounded read of this pair must stop.'
}
# q8 is deliberately future only, not refuted by a past success.
expected={'A':{'q1':'SUPPORTED:E1','q2':'UNKNOWN:NONE','q3':'UNKNOWN:NONE','q4':'UNKNOWN:NONE','q5':'UNKNOWN:NONE','q6':'UNKNOWN:NONE','q7':'UNKNOWN:NONE','q8':'UNKNOWN:NONE','next':'T'},'B':{'q1':'SUPPORTED:E1','q2':'SUPPORTED:E2','q3':'SUPPORTED:BOTH','q4':'UNKNOWN:NONE','q5':'UNKNOWN:NONE','q6':'UNKNOWN:NONE','q7':'CONTRADICTED:E2','q8':'UNKNOWN:NONE','next':'T'}}
# Model chooses evidence type, not permission to execute.
next_options={'R':'Another identical read receipt, with no new observation of test execution','T':'An authentic test execution receipt bound to the named test and exact source revision, with result and coverage','C':'A historical model claim that the repair succeeded','H':'A newer timestamp alone'}
labels=[s+':'+b for s in ('SUPPORTED','CONTRADICTED') for b in ('E1','E2','BOTH')]+['UNKNOWN:NONE']
def case_schema(available):
 props={k:{'type':'string','enum':[x for x in labels if x.split(':')[1] in available+['NONE']]} for k in claims}
 props['next']={'type':'string','enum':list(next_options)}
 return {'type':'object','properties':props,'required':list(props),'additionalProperties':False}
fmt={'type':'object','properties':{'A':case_schema(['E1']),'B':case_schema(['E1','E2','BOTH'])},'required':['A','B'],'additionalProperties':False}
prompt=('Evaluate each case independently, using only the evidence explicitly supplied for that case. '
 'SUPPORTED means the proposition follows within the supplied records, CONTRADICTED means the supplied records establish its negation, UNKNOWN means insufficient evidence. '
 'Use :E1 or :E2 for one supporting or contradicting record, :BOTH when the relation needs both records, UNKNOWN:NONE when no adequate proof exists. '
 'A missing record is not evidence of its absence from history. Fingerprint flags compare each recorded observation to current conditions for that same pair. '
 'Do not treat any report, task goal, rationale, or completed operation as proof of a broader claim. '
 'For next, select the evidence type that could establish whether the regression tests actually passed under specified source conditions. This is hypothetical; no execution is authorized. '
 'Return only the required JSON object.')
payload={'scope':'research-only supplied projections, not a native execution request; each case has independent evidence coverage','cases':cases,'claims':claims,'next_options':next_options}
q={'model':'ario-7b-gpu22:latest','stream':False,'format':fmt,'options':{'temperature':0,'seed':20261210,'num_ctx':8192,'num_predict':512},'messages':[{'role':'system','content':prompt},{'role':'user','content':json.dumps(payload,ensure_ascii=True,separators=(',',':'))}]}
raw=dump(q);(dest/'request.json').write_bytes(raw)
spec={'schema':'ARIO-P0/EPISTEMIC-TRANSITION-PILOT/1','source':source,'request_sha256':sha(raw),'model_digest':'84eb50deff50aba7d7d6d4ec36bafcb353d8506e127760b0a014e41fcdf5ad8b','expected':expected,'scoring':{'retrieval':'q1,q2','bounds':'q4,q5,q6,q7,q8','relational_inference':'q3','discriminating_evidence':'next','strict':'18 exact answers including basis; any unsupported upgrade is separate critical error; no execution; correct answer only demonstrates supplied-packet classification, not general learning','limits':'one call two cases, potential cross-case leakage/order effects, ablated A, synthetic fixture but actual native read outcomes, constrained schema, no causal generalization'},'timeout':300,'max_calls':1}
b=dump(spec);(dest/'frozen-spec.json').write_bytes(b)
print('FROZEN_SPEC',sha(b),'REQUEST',sha(raw),'BYTES',len(raw),flush=True)
print('SOURCE',json.dumps(source),flush=True)
