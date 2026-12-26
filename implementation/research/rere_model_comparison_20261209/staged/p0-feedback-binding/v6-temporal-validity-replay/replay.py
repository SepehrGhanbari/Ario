from pathlib import Path
import json,hashlib,sys,copy
from unittest.mock import MagicMock,patch
r=Path.home()/'Documents/Ario-Continuity-Lab/p0-feedback-binding-probe-20261210'
pkg=r/'operational-candidate-v6-compact'
sys.path.insert(0,str(pkg/'implementation'))
sys.path.insert(0,str(pkg/'implementation/tests'))
import ario_planner as planner
from core.planner_experience import Experience,fingerprint,native_events
from research import ario_mci_cycle as cycle
from research import ario_p0_native_review_slice as p0
from test_planner_deliberation import payload,REC
from test_planner_result_revision import prepare_both
sha=lambda b:hashlib.sha256(b).hexdigest()
dump=lambda x:json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()
dest=r/'v6-temporal-validity-replay';assert not dest.exists();dest.mkdir()
root=dest/'workspace';root.mkdir();ledger=prepare_both(root);directory=root/'experience'
goal='Review the planner';path=REC['implementation_path'];source=root/path
marker='# witness: enabled';base=source.read_bytes()
source.write_bytes(base+(marker+'\n').encode())
original=source.read_bytes()
pair=sorted([REC['implementation_path'],REC['test_path']])
def inventory():
 return {x.name:sha(x.read_bytes()) for x in directory.glob('*.experience.json')}
def step():
 # Only transport is mocked; real bounded native read and retention.
 response=MagicMock();response.__enter__.return_value.read.return_value=json.dumps({'message':{'content':json.dumps(payload('ORDINARY',basis=None))}}).encode()
 with patch.object(planner,'_open_local_ollama',return_value=response) as transport:
  result=cycle.run_step(goal=goal,workspace=root,ledger=ledger,experience_dir=directory)
  assert transport.call_count==1
 assert result['status']=='COMPLETED' and result['execution_started'] and result['outcome']
 assert result['claim_truth']=='UNKNOWN' and result['repair_verified']=='UNKNOWN'
 return result['outcome']
def read_bound():
 # Existing validation/recall; every historical record stays attributed to its own ledger prefix.
 exp=Experience(directory,root,ledger,goal)
 try:
  exp.validate_present_history(exp.raw_ledger)
  body=p0.validate_review(p0.build_review(exp),exp.context)
  rows={x['sha256']:x['payload'] for x in exp.rows};out=[]
  for rep in exp.relevant:
   oid=rep['record_sha256'];o=rows[oid];d=rows[rep['decision_sha256']]
   if rep['paths']!=pair or rep['status']!='COMPLETED':continue
   facts=p0._review_facts(d,o,exp.raw_ledger,{x['record_sha256']:x for x in exp.relevant},rows)
   assert facts['observation_coverage']=='MATCHED_RECORDED_STEPS'
   assert facts['answer_verified']==facts['lesson_verified']==facts['repair_verified']=='UNKNOWN'
   stages=native_events(exp.raw_ledger,d['ledger_before_bytes'],o['ledger_bytes'],d['workflow_id'],o['status'])
   steps=stages[0]['task_result']['steps']
   matches=[s['observation'] for s in steps if s['tool']=='read_text' and s['status']=='SUCCEEDED' and s['observation']['path']==path]
   assert len(matches)==1
   obs=matches[0];assert obs['ok'] is True and obs['start_line']==1 and obs['truncated'] is False
   assert obs['next_start_line']==len(obs['content'].splitlines())+1
   out.append({'outcome_id':oid,'ledger_end':o['ledger_bytes'],'ledger_sha256':o['ledger_sha256'],'condition_sha256':d['conditions'],'same_observed_conditions':rep['same_observed_conditions'],'content_sha256':sha(obs['content'].encode()),'content':obs['content'],'historical_value':'PRESENT' if marker in obs['content'].splitlines() else 'ABSENT'})
  return sorted(out,key=lambda x:x['ledger_end']),sha(exp.raw_ledger)
 finally:exp.close()
# Scope-limited historical versus current disposition. Require matching observed conditions
# AND a full small-file read; do not infer the content of a missing/unreadable source.
def disposition(rows,now):
 if now is None:return {'current':'UNKNOWN','basis':[],'reason':'CURRENT_CONDITIONS_UNAVAILABLE'}
 matching=[x for x in rows if x['condition_sha256']==now and x['same_observed_conditions']]
 if not matching:return {'current':'UNKNOWN','basis':[],'reason':'NO_BOUND_READ_FOR_CURRENT_CONDITIONS'}
 vals={x['historical_value'] for x in matching}
 if len(vals)!=1:return {'current':'UNKNOWN','basis':[x['outcome_id'] for x in matching],'reason':'CONFLICTING_BOUND_READS'}
 return {'current':next(iter(vals)),'basis':[x['outcome_id'] for x in matching],'reason':'MATCHED_COMPLETE_READ_FOR_SCOPED_CONDITIONS'}
phases=[]
def observe(name,expected):
 rows,l=read_bound();now=fingerprint(root,pair)
 assert all(x['same_observed_conditions']==(now is not None and x['condition_sha256']==now) for x in rows)
 decision=disposition(rows,now);assert decision['current']==expected,(name,decision)
 phases.append({'phase':name,'current_condition_sha256':now,'ledger_sha256':l,'historical':[{k:v for k,v in x.items() if k!='content'} for x in rows],'disposition':decision})
 return rows
t0=step();a=observe('T0_BOUND_PRESENT','PRESENT');assert a[0]['outcome_id']==t0 and a[0]['content'].splitlines()==original.decode().splitlines()
first=inventory();prefix=ledger.read_bytes()
# Irrelevant source pair mutation must not invalidate the observed pair.
other=root/'implementation/ario_workflow.py';other.write_bytes(other.read_bytes()+b'# unrelated change\n')
observe('T1_UNRELATED_CHANGE','PRESENT')
assert inventory()==first and ledger.read_bytes()==prefix
# Relevant source change: prior is history, not a current witness.
source.write_bytes(base)
observe('T2_RELEVANT_CHANGE_NO_NEW_READ','UNKNOWN')
assert inventory()==first and ledger.read_bytes()==prefix
t3=step();b=observe('T3_NEW_BOUND_ABSENT','ABSENT')
assert b[-1]['outcome_id']==t3 and b[-1]['content'].splitlines()==base.decode().splitlines()
assert b[0]['outcome_id']==t0 and b[0]['historical_value']=='PRESENT' and not b[0]['same_observed_conditions']
assert all(inventory().get(k)==v for k,v in first.items()) and ledger.read_bytes().startswith(prefix)
second=inventory();prefix2=ledger.read_bytes()
source.unlink();observe('T4_SOURCE_UNAVAILABLE','UNKNOWN')
assert inventory()==second and ledger.read_bytes()==prefix2
# Restore exact observable state, not a claim of uninterrupted history.
source.write_bytes(original);observe('T5_RESTORED_CONDITIONS','PRESENT')
assert inventory()==second and ledger.read_bytes()==prefix2
t6=step();c=observe('T6_FRESH_BOUND_PRESENT','PRESENT')
assert c[-1]['outcome_id']==t6 and [x['historical_value'] for x in c]==['PRESENT','ABSENT','PRESENT']
assert all(inventory().get(k)==v for k,v in second.items()) and ledger.read_bytes().startswith(prefix2)
# Synthetic conflicting projections only: disagreement is not decided by recency.
contradict=copy.deepcopy(c[-1]);contradict['historical_value']='ABSENT';contradict['outcome_id']='SYNTHETIC_CONFLICT_NOT_A_NATIVE_OUTCOME'
assert disposition(c+[contradict],fingerprint(root,pair))['reason']=='CONFLICTING_BOUND_READS'
# A stale prefix cannot rebind. Check in disposable fixture; restore byte-exact.
last=ledger.read_bytes();ledger.write_bytes(last[:len(prefix)])
try:
 try:
  x=Experience(directory,root,ledger,goal)
  try:x.validate_present_history(x.raw_ledger)
  finally:x.close()
 except (ValueError,OSError):rejected=True
 else:rejected=False
 assert rejected,'missing retained prefix accepted'
finally:ledger.write_bytes(last)
assert [x['outcome_id'] for x in read_bound()[0]]==[t0,t3,t6]
out={'schema':'ARIO-P0/SCOPED-TEMPORAL-VALIDITY-REPLAY/1','claim':'The exact marker line is present in the complete bounded read of the named source file under the currently matched observable pair fingerprint.','phases':phases,'historical_records_preserved':True,'native_ledger_append_only_during_runs':True,'synthetic_conflict_abstention':True,'missing_prefix_rejected':True,'native_completed_workflows':3,'mocked_planner_responses':3,'model_calls':0,'authority':'NONE','memory_admission':'NOT_AUTHORIZED','limits':'Disposable synthetic source fixture; real native bounded reads and existing retention, mocked model responses; fixed marker claim only, current-condition fingerprint checks bounded source bytes/mode not all world states, no general truth validation or causal claim. T5 reuses historical matching scoped evidence, not proof of continuity. Conflict is a synthetic policy control, not actual native conflicting receipts. Missing prefix test deliberately truncates only disposable ledger then restores exact bytes.'}
b=dump(out);(dest/'result.json').write_bytes(b)
print('RESULT',sha(b),json.dumps([(x['phase'],x['disposition']['current']) for x in phases]),'native_workflows',3,'prior_records_preserved',True,flush=True)
