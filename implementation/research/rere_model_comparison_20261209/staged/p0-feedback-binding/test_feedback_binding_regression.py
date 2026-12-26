import copy,json
import pytest
import ario_planner
from core.planner_experience import Experience,canonical,digest
from research import ario_mci_cycle as cycle
from research import ario_p0_native_review_slice as p
from test_planner_deliberation import payload
from test_planner_result_revision import prepare_both,responses,changed_source_once

@pytest.mark.parametrize("mode",["unaltered","wrong_path_and_kind","missing_summary","invented_failure_on_completed"])
def test_native_feedback_binding(tmp_path,monkeypatch,mode):
 ledger=prepare_both(tmp_path);directory=tmp_path/'experience';goal='Review the planner'
 if mode!='invented_failure_on_completed':changed_source_once(monkeypatch,tmp_path)
 responses(monkeypatch,payload('ORDINARY',basis=None))
 first=cycle.run_step(goal=goal,workspace=tmp_path,ledger=ledger,experience_dir=directory)
 ident=first['outcome'];f=directory/(ident+'.experience.json')
 row=json.loads(f.read_bytes());fb=row['payload']['feedback']
 native=ledger.read_bytes()
 altered=copy.deepcopy(row['payload'])
 if mode=='invented_failure_on_completed':
  assert first['status']=='COMPLETED'
  altered['feedback']={'failure_kind':'READ_FAILED','observations':[{'step_id':'step-read-implementation-01','path':'implementation/ario_planner.py','start_line':1,'status':'FAILED'}]}
  expected=None
 else:
  assert first['status']=='STOPPED' and fb['failure_kind']=='READ_BOUNDARY_CHANGED'
  expected=copy.deepcopy(fb['observations'][-1])
  if mode=='wrong_path_and_kind':
   altered['feedback']['observations'][-1]['path']=next(x for x in fb['excluded_paths'] if x!=expected['path'])
   altered['feedback']['observations'][-1]['start_line']=99
   altered['feedback']['failure_kind']='READ_FAILED'
  elif mode=='missing_summary':altered['feedback']={}
 if altered!=row['payload']:
  ident=digest(canonical(altered));f.unlink()
  (directory/(ident+'.experience.json')).write_bytes(canonical({'payload':altered,'sha256':ident})+b'\n')
 before={x.name:x.read_bytes() for x in directory.glob('*.experience.json')}
 for _ in range(2):
  exp=Experience(directory,tmp_path,ledger,goal)
  try:
   assert len(exp.relevant)==1
   rec=exp.relevant[0]
   assert rec['failed_step']==expected
   assert rec['failure_kind']==('READ_BOUNDARY_CHANGED' if expected else None)
   if mode=='unaltered':assert not exp.feedback_discrepancies
   else:
    diff=exp.feedback_discrepancies[ident]
    assert diff['historical_report']=={k:altered['feedback'].get(k) for k in ('failure_kind','observations')}
    assert diff['native_projection']==({k:fb[k] for k in ('failure_kind','observations')} if expected else None)
    assert diff['authority']=='NONE' and diff['claim_truth']=='UNKNOWN'
   review=p.build_review(exp);assert review['record']['advice'][0]['failure_kind']==rec['failure_kind']
   assert p.validate_review(review,exp.context)==review['record']
   transport=responses(monkeypatch,payload('ORDINARY','STOP',None))
   with pytest.raises(ario_planner.PlannerChoiceEnded):p.request_with_review(exp,goal,tmp_path)
   sent=json.loads(json.loads(transport.call_args.args[0].data)['messages'][1]['content'])
   assert sent['retained_experience'][0]['failed_step']==expected
   assert sent['p0_native_review']['advice'][0]['failure_kind']==rec['failure_kind']
  finally:exp.close()
 assert ledger.read_bytes()==native
 assert {x.name:x.read_bytes() for x in directory.glob('*.experience.json')}==before

