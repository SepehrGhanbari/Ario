"""One local feedback-driven rule revision; a retest, not a fresh holdout."""
import argparse
import json
from pathlib import Path
import tempfile
from urllib.request import OpenerDirector

import decision_episode_criterion_probe as c

b=c.b
SYS=("Revise a rule for recalling past strategies. You will see the old checks and the two "
     "observed incorrect eligibility judgments. Use those feedback examples and choose a revised "
     "nonempty conjunction from the same vocabulary. Explain the change succinctly. No action. JSON only.")


def run(path,port):
 raw=path.read_bytes(); old=json.loads(raw)
 assert old["scope"]=="CONTROLLED_RULE_PROPOSAL" and old["authority"]=="NONE"
 if not old["model_rule"]:return {"scope":"SHADOW_ONLY","status":"NO_VALID_ORIGINAL"}
 mismatches=[r for r in old["heldout_counterexamples"] if r["rule_eligible"]!=r["expected_eligible"]]
 if not mismatches:return {"scope":"SHADOW_ONLY","status":"NO_FALSIFYING_OBSERVATION"}
 obj={"old_checks":old["model_rule"]["checks"],"observed_counterexamples":mismatches,"checks":c.OBSERVABLES}
 schema={"type":"object","required":["checks","change"],"additionalProperties":False,
         "properties":{"checks":{"type":"array","minItems":1,"maxItems":5,"items":{"enum":list(c.OBSERVABLES)}},
                       "change":{"type":"string","minLength":3,"maxLength":180}}}
 original=OpenerDirector.open
 def deadline(client,request,*args,**kwargs):
    kwargs["timeout"]=180
    return original(client,request,*args,**kwargs)
 with b.patch.object(OpenerDirector,"open",deadline):
    sent,result,envelope=b._local_chat([{"role":"system","content":SYS},
               {"role":"user","content":b.wire_json(obj).decode()}],schema,731,port)
 try:item=json.loads(envelope["message"]["content"],object_pairs_hook=c.p.q.native._inspection_unique_pairs)
 except (ValueError,TypeError):item=None
 if not (envelope["done_reason"]!="length" and type(item) is dict and set(item)=={"checks","change"}
    and type(item["checks"]) is list and 1<=len(item["checks"])<=5
    and all(type(k) is str and k in c.OBSERVABLES for k in item["checks"])
    and len(set(item["checks"]))==len(item["checks"]) and type(item["change"]) is str):
     item=None
 retest=c.assess(item["checks"]) if item else []
 record={"scope":"SHADOW_ONLY","authority":"NONE","actions_executed":0,
         "criterion_receipt_sha256":b.pin(raw),"original_native_record":old["native_choice_record"],
         "proposed_revision":item,"retest_correct":sum(r["rule_eligible"]==r["expected_eligible"] for r in retest),
         "retest_total":len(retest),"retest_is_not_fresh_holdout":True,
         "request_sha256":b.pin(sent),"response_sha256":b.pin(result)}
 with tempfile.TemporaryDirectory(prefix="ario-criterion-feedback-") as name:
    root=Path(name); work=root/"workspace";work.mkdir()
    exp=b.Experience(root/"history",work,root/"noexec.jsonl",SYS)
    try: pin=exp.choice_only({"episode_criterion_feedback":record},"SHADOW_ONLY")
    finally: exp.close()
    exp=b.Experience(root/"history",work,root/"noexec.jsonl",SYS)
    try:
        assert exp.rows[0]["sha256"]==pin and not exp.ledger.exists()
        assert exp.rows[0]["payload"]["choice"]["episode_criterion_feedback"]==record
    finally: exp.close()
 assert b.pin(path.read_bytes())==record["criterion_receipt_sha256"]
 return {**record,"native_choice_record":pin}


if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("criterion",type=Path);p.add_argument("--port",type=int,default=17879)
 a=p.parse_args();print(json.dumps(run(a.criterion,a.port),indent=2))
