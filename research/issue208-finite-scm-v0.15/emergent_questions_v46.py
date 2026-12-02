"""v0.46-questions: derive new research questions from jointly enabled observations."""
from collections import defaultdict
import json
from unknown_variable_v29 import digest
from joint_epistemic_v45 import SCHEMA as PARENT, evaluate as replay_joint
from method_audit_v34 import require

SCHEMA="ARIO_208_EMERGENT_QUESTIONS_V1"
PREDICATES={
    "DELAYED_CHANGE":"Does the response change after its initial measurement?",
    "RETURN_AFTER_CHANGE":"After a change, does the response return to its initial value?",
    "PERSISTENT_CHANGE":"Does a changed response persist to the final sample?"
}

def text(x):
    return type(x) is str and 0<len(x.strip())<=1000

def _rows(rows,proposal_id,allowed,used_ids,used_refs):
    require(type(rows) is list and 4<=len(rows)<=128,"bad case count")
    ids,refs=set(),set()
    for r in rows:
        require(type(r) is dict and set(r)=={"id","source_ref","proposal_id","context","old","initial","trace","quality"},"bad observation")
        require(all(text(r[k]) for k in ("id","source_ref","context","initial")),"bad observation identity")
        require(r["id"] not in ids and r["source_ref"] not in refs,"duplicate case")
        ids.add(r["id"]);refs.add(r["source_ref"])
        require(r["proposal_id"]==proposal_id,"wrong protocol")
        require(type(r["old"]) is dict and set(r["old"])=={"ARIO","OTHER"} and all(text(v) for v in r["old"].values()),"bad old signature")
        require([r["context"],r["old"]["ARIO"],r["old"]["OTHER"]] in allowed,"outside prior unresolved signatures")
        require(r["quality"] in ("DECLARED_USABLE","UNKNOWN","INVALID"),"bad quality")
        require(type(r["trace"]) is list and len(r["trace"])==3 and all(v is None or text(v) for v in r["trace"]),"bad fixed sample trace")
        require(r["trace"][0]==r["initial"],"initial mismatch")
    require(not ids&set(used_ids) and not refs&set(used_refs),"reused observation")
    return ids,refs

def signature(r):
    return (r["context"],r["old"]["ARIO"],r["old"]["OTHER"],r["initial"])

def predicate(r,name):
    if r["quality"]!="DECLARED_USABLE" or None in r["trace"]:return None
    a,b,c=r["trace"]
    if name=="DELAYED_CHANGE":return int(a!=b or a!=c)
    if name=="RETURN_AFTER_CHANGE":return int(a!=b and a==c)
    if name=="PERSISTENT_CHANGE":return int(a!=b and b==c)
    raise ValueError("unknown predicate")

def _counts(rows,sig,name):
    out={"0":[],"1":[],"unknown":[]}
    for r in rows:
        if signature(r)!=tuple(sig):continue
        v=predicate(r,name)
        out["unknown" if v is None else str(v)].append(r["id"])
    return out

def discover(calibration,expected_digest,joint_holdout,observations):
    require(type(calibration) is dict and type(calibration.get("record")) is dict and calibration["record"].get("schema")==PARENT+"_CALIBRATION" and digest(calibration["record"])==expected_digest==calibration.get("sha256"),"calibration mismatch")
    result=replay_joint(calibration,expected_digest,joint_holdout)
    require(result["status"]=="JOINT_EPISTEMIC_GAIN_ON_DECLARED_CASES","joint gain not supported")
    p=calibration["record"]
    ids0=set(p["used_ids"])|{x["id"] for x in joint_holdout}
    refs0=set(p["used_refs"])|{x["source_ref"] for x in joint_holdout}
    ids,refs=_rows(observations,p["proposal_id"],p["old_collisions"],ids0,refs0)
    questions=[]
    for sig in sorted({signature(r) for r in observations}):
        for name in PREDICATES:
            counts=_counts(observations,sig,name)
            if min(len(counts["0"]),len(counts["1"]))<2:continue
            spec={"predicate":name,"question":PREDICATES[name],"old_plus_initial_signature":list(sig),
                  "discovery_counts":counts,"rivals":["INVARIANT_0","INVARIANT_1","BOTH_OUTCOMES_POSSIBLE"],
                  "replication_rule":"AT_LEAST_TWO_FRESH_USABLE_CASES_PER_OUTCOME"}
            questions.append({"id":digest(spec),"spec":spec})
    rec={"schema":SCHEMA,"calibration_sha256":expected_digest,"joint_result":result,
         "proposal_id":p["proposal_id"],"old_collisions":p["old_collisions"],
         "observations":observations,"questions":questions,"used_ids":sorted(ids0|ids),
         "used_refs":sorted(refs0|refs),"status":"NEW_QUESTIONS_PROPOSED" if questions else "NO_NEW_QUESTION_IN_DECLARED_GRAMMAR",
         "action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def replicate(plan,expected_digest,observations):
    require(type(plan) is dict and type(plan.get("record")) is dict and plan["record"].get("schema")==SCHEMA and digest(plan["record"])==expected_digest==plan.get("sha256"),"question plan mismatch")
    p=plan["record"]
    _rows(observations,p["proposal_id"],p["old_collisions"],p["used_ids"],p["used_refs"])
    results=[]
    for q in p["questions"]:
        s=q["spec"];c=_counts(observations,s["old_plus_initial_signature"],s["predicate"])
        n0,n1=len(c["0"]),len(c["1"])
        survivors=["BOTH_OUTCOMES_POSSIBLE"]
        if not n1:survivors.append("INVARIANT_0")
        if not n0:survivors.append("INVARIANT_1")
        status=("DISTINCTION_REPLICATED_ON_DECLARED_CASES" if min(n0,n1)>=2 else
                "NO_USABLE_MATCHED_READOUT" if n0+n1==0 else "DISTINCTION_NOT_REPLICATED")
        results.append({"question_id":q["id"],"status":status,"fresh_counts":c,"survivors":survivors})
    return {"status":"AT_LEAST_ONE_NEW_DISTINCTION_REPLICATED" if any(r["status"]=="DISTINCTION_REPLICATED_ON_DECLARED_CASES" for r in results) else "NO_REPLICATED_NEW_DISTINCTION",
            "plan_sha256":expected_digest,"observation_sha256":digest(observations),"results":results,
            "novelty_scope":"NOT_EXPRESSIBLE_BY_DECLARED_OLD_PLUS_INITIAL_SIGNATURE",
            "evidence_status":"DECLARED_NOT_AUTHENTICATED","causal_status":"NOT_ESTABLISHED",
            "action_authorized":False}
