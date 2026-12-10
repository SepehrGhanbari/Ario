import json
import pytest
import ario_planner as planner
from research import ario_mci_cycle as cycle
from test_scoped_critique_audit import bound
from test_critique_handoff import record
from test_planner_result_revision import responses
from test_planner_deliberation import payload

def test_compact_keeps_exact_evidence(bound,monkeypatch):
 exp,key,diff,ledger,_=bound;rid=record(exp,key,diff);root,directory=exp.root,exp.directory;before=ledger.read_bytes();exp.close()
 try:
  args=dict(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=directory,p0_critique_record=rid,model='ario-7b-gpu22:latest')
  observations=[]
  original=planner.build_observation
  def capture(root):
   view=original(root);observations.append(view);return view
  monkeypatch.setattr(planner,'build_observation',capture)
  t=responses(monkeypatch,payload('ORDINARY','STOP',None)); a=cycle.run_step(**args)
  full=t.call_args.args[0].data;f=json.loads(full);u=json.loads(f['messages'][1]['content'])
  t=responses(monkeypatch,{'choice':'STOP','question':None,'reason':None,'evidence':[]}); b=cycle.run_step(**args,p0_compact_review=True)
  short=t.call_args.args[0].data;s=json.loads(short);v=planner._p0_expand_shared(json.loads(s['messages'][1]['content']))
  for k in ('p0_native_review','p0_retained_critique_audit','retained_experience','retained_gate_preview','goal'):
   assert u[k]==v[k],k
  # Each invocation records its own complete observation. The first STOP
  # adds a CHOICE file, so the second inventory legitimately differs.
  assert len(observations)==2
  assert u['workspace_observation']==observations[0]
  assert observations[1]=={**v['workspace_metadata'],'planning_context':v['planning_context']}
  assert observations[0]['planning_context']==observations[1]['planning_context']
  assert {k:x for k,x in observations[0].items() if k!='entries'}=={k:x for k,x in observations[1].items() if k!='entries'}
  first={x['path']:x for x in observations[0]['entries']}
  second={x['path']:x for x in observations[1]['entries']}
  assert all(second.get(k)==x for k,x in first.items())
  assert set(second)-set(first)=={'experience/'+a['choice_record']+'.experience.json'}
  assert len(short)<len(full)*0.55 and len(short)<=16384
  assert b['choice']['p0_compact_request_bytes']==len(short)
  assert not a['execution_started'] and not b['execution_started'] and ledger.read_bytes()==before
  assert b['choice']['p0_critique_context_status']=='INCLUDED_IN_REQUEST_NOT_PROVEN_USED'
  print('WIRE_BYTES',len(full),len(short))
 finally:exp.lock.mkdir()

def test_compact_requires_nomination(bound,monkeypatch):
 exp,key,diff,ledger,_=bound;root,directory=exp.root,exp.directory;rid=record(exp,key,diff);exp.close()
 try:
  t=responses(monkeypatch,{'choice':'STOP','question':None,'reason':None,'evidence':[]})
  args=dict(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=directory,p0_compact_review=True)
  with pytest.raises(ValueError):cycle.run_step(**args)
  with pytest.raises(ValueError):cycle.run_step(**args,p0_critique_record=rid,revise=True,prior_outcome=key)
  assert t.call_count==0
 finally:exp.lock.mkdir()

def test_compact_budget_fails_without_dropping(bound,monkeypatch):
 exp,key,diff,ledger,_=bound;root,directory=exp.root,exp.directory;rid=record(exp,key,diff);before=ledger.read_bytes();exp.close()
 try:
  t=responses(monkeypatch,{'choice':'STOP','question':None,'reason':None,'evidence':[]})
  original=planner.build_observation
  def expanded(root):
   x=original(root);x['note']='x'*17000;return x
  monkeypatch.setattr(planner,'build_observation',expanded)
  b=cycle.run_step(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=directory,p0_critique_record=rid,p0_compact_review=True)
  assert b['status']=='PLANNING_UNAVAILABLE' and 'no evidence dropped' in b['choice']['planning_error']['message']
  assert t.call_count==0 and ledger.read_bytes()==before and not b['execution_started']
 finally:exp.lock.mkdir()

def _alternate_compact(root):
 pairs,catalog=planner._compact_review_context(planner.build_observation(root),'Review the planner')
 key=next(k for k,v in pairs.items() if 'implementation/ario_workflow.py' in v)
 eid=next(k for k,v in catalog.items() if v['path']=='implementation/ario_workflow.py')
 return {'choice':key,'question':'Check the bounded alternate workflow source review.','reason':'Compare the actual alternate source and test excerpts.','evidence':[eid]}

def _with_interpretation(root,folder,ledger,rid,data):
 from core.planner_experience import Experience
 from research import ario_p0_native_review_slice as p
 exp=Experience(folder,root,ledger,'Review the planner')
 try:
  handoff=exp.rebind_p0_critique(rid);exp.select_nominated_p0_context(handoff)
  body=p.validate_review(p.build_review(exp),exp.context)
  target=handoff['outcome_id'];ref='E'+str(1+next(i for i,x in enumerate(exp.context) if x['record_sha256']==target))
  d=next(x for x in body['feedback_discrepancies'] if x['outcome_id']==target)
  return {**data,'p0_experience_ref':ref,'p0_native_kind':d['native_projection']['failure_kind'],
          'p0_historical_kind':d['historical_report']['failure_kind']}
 finally:exp.close()


def test_compact_continue_executes_native_bounded_read(bound,monkeypatch):
 exp,key,diff,ledger,_=bound;rid=record(exp,key,diff);root,directory=exp.root,exp.directory;before=ledger.read_bytes();exp.close()
 try:
  t=responses(monkeypatch,_with_interpretation(root,directory,ledger,rid,_alternate_compact(root)))
  result=cycle.run_step(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=directory,p0_critique_record=rid,p0_compact_review=True)
  assert t.call_count==1 and result['status']=='COMPLETED'
  assert result['execution_started'] and result['outcome'] and ledger.read_bytes().startswith(before) and ledger.read_bytes()!=before
  assert result['claim_truth']=='UNKNOWN' and result['repair_verified']=='UNKNOWN'
  assert not result['causal_action_authorized']
  from core.planner_experience import Experience
  reopened=Experience(directory,root,ledger,'Review the planner')
  try:
   assert reopened.rebind_p0_critique(rid)['record_sha256']==rid
   assert any(x['record_sha256']==result['outcome'] for x in reopened.relevant)
  finally:reopened.close()
 finally:exp.lock.mkdir()

def test_compact_cross_pair_evidence_rejected(bound,monkeypatch):
 exp,key,diff,ledger,_=bound;rid=record(exp,key,diff);root,directory=exp.root,exp.directory;before=ledger.read_bytes();exp.close()
 try:
  data=_with_interpretation(root,directory,ledger,rid,_alternate_compact(root))
  pairs,catalog=planner._compact_review_context(planner.build_observation(root),'Review the planner')
  data['evidence']=[next(k for k,v in catalog.items() if v['path'] not in pairs[data['choice']])]
  t=responses(monkeypatch,data)
  result=cycle.run_step(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=directory,p0_critique_record=rid,p0_compact_review=True)
  assert t.call_count==1 and not result['execution_started'] and ledger.read_bytes()==before
  assert result['choice']['reason']=='COMPACT_EVIDENCE_OUTSIDE_SELECTED_PAIR'
 finally:exp.lock.mkdir()

def test_compact_receipt_change_rejected_before_execute(bound,monkeypatch):
 exp,key,diff,ledger,_=bound;rid=record(exp,key,diff);root,directory=exp.root,exp.directory;before=ledger.read_bytes();exp.close()
 try:
  t=responses(monkeypatch,_with_interpretation(root,directory,ledger,rid,_alternate_compact(root)))
  real=planner.request_plan
  def changed(*args,**kwargs):
   w=real(*args,**kwargs);(directory/(rid+'.experience.json')).unlink();return w
  monkeypatch.setattr(planner,'request_plan',changed)
  result=cycle.run_step(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=directory,p0_critique_record=rid,p0_compact_review=True)
  assert t.call_count==1 and result['status']=='P0_CRITIQUE_CHANGED_DURING_PLANNING'
  assert not result['execution_started'] and ledger.read_bytes()==before
 finally:exp.lock.mkdir()
