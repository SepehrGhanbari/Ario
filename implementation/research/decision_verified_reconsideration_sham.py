"""Exploratory no-fact re-ask, separate from the frozen primary study."""
import json,tempfile,subprocess
from pathlib import Path
import decision_verified_reconsideration_probe as q
case_id,seed,counts,_=next(c for c in q.CASES if c[0]=="move_right")
sources={x:subprocess.check_output(["git","-C","repo","show",f"{q.b.HEAD}:{x}"]).decode().splitlines()[0]
 for pair in q.PAIRS for x in pair}
with tempfile.TemporaryDirectory() as d:
 root=Path(d); workspace=root/"workspace";workspace.mkdir()
 exp=q.b.Experience(root/"history",workspace,root/"not-executed.jsonl",q.GOAL)
 try:
  q.fixture(workspace,sources,counts)
  card=q.extract(q.native.build_observation(workspace)["planning_context"])
  metadata={k:[{"path":v["path"],"role":v["role"],"state":"RETURN_TO_ORIGINAL_SOURCE"} for v in vs] for k,vs in card.items()}
  suffix=" A separate audit asks you to reread the original sources. Candidate source locations, without new counts or a recommendation: "+json.dumps(metadata,separators=(",",":"))+". Check each pair before choosing."
  with q.b.patch.object(q,"GOAL",q.GOAL+suffix):
   result=q.plan(exp,case_id,seed,17872,card,False)
  assert not exp.ledger.exists()
 finally: exp.close()
 exp=q.b.Experience(root/"history",workspace,root/"not-executed.jsonl",q.GOAL)
 try: assert exp.rows[0]["sha256"]==result["native_choice_record"]
 finally: exp.close()
print(json.dumps({"phase":"EXPLORATORY_AFTER_OBSERVING_PRIMARY_CORRECTION", "intervention":"NEW_REVIEW_PROMPT_WITH_LOCATIONS_NO_DUPLICATED_SCALAR_FACTS","case_id":case_id,"actions_executed":0,"authority":"NONE","result":result},indent=2))
