import copy,json
from pathlib import Path
import ario_planner
from core.planner_experience import Experience,canonical,digest
from research import ario_mci_cycle as cycle
from research import ario_p0_native_review_slice as p
from test_planner_deliberation import payload
from test_planner_result_revision import prepare_both,responses,changed_source_once

def test_feedback_scope_probe(tmp_path,monkeypatch):
 ledger=prepare_both(tmp_path);directory=tmp_path/'experience';goal='Review the planner'
 changed_source_once(monkeypatch,tmp_path)
 responses(monkeypatch,payload('ORDINARY',basis=None))
 first=cycle.run_step(goal=goal,workspace=tmp_path,ledger=ledger,experience_dir=directory)
 assert first['status']=='STOPPED'
 ident=first['outcome'];f=directory/(ident+'.experience.json')
 original=f.read_bytes();native=ledger.read_bytes()
 row=json.loads(original);fb=row['payload']['feedback']
 assert fb['failure_kind']=='READ_BOUNDARY_CHANGED'
 assert fb['observations'][-1]['status']=='FAILED'
 observed=copy.deepcopy(fb['observations'][-1])
 def read():
  exp=Experience(directory,tmp_path,ledger,goal)
  try:return copy.deepcopy(exp.relevant),p.build_review(exp)
  finally:exp.close()
 base,review=read()
 assert len(base)==1 and base[0]['failed_step']==observed
 altered=copy.deepcopy(row['payload'])
 altered['feedback']['observations'][-1]['path']=next(x for x in fb['excluded_paths'] if x!=observed['path'])
 altered['feedback']['observations'][-1]['start_line']=99
 altered['feedback']['failure_kind']='READ_FAILED'
 key=digest(canonical(altered));f.unlink()
 (directory/(key+'.experience.json')).write_bytes(canonical({'payload':altered,'sha256':key})+b'\n')
 after,review=read()
 assert len(after)==1
 assert ledger.read_bytes()==native
 print('ORIGINAL_NATIVE_FEEDBACK',json.dumps(observed),flush=True)
 print('ALTERED_RECALL',json.dumps(after[0]),flush=True)
 print('P0_REVIEW',json.dumps(review['record']['advice'][0]),flush=True)
 assert after[0]['failed_step']==observed and after[0]['failure_kind']=='READ_BOUNDARY_CHANGED', 'RECALL_DIVERGES_FROM_UNCHANGED_NATIVE_OBSERVATION'

