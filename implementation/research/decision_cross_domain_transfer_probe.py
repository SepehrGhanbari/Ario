"""Five-arm token-matched cross-domain transfer on a sealed public shadow history.

The existing #466 SCM supplies exact structural counterfactuals under declared
assumptions. Domain stories are fictitious; no field conditions are authenticated.
Use existing Experience CHOICE records, never operational memory or execution.
"""
import argparse
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from urllib.request import OpenerDirector

import decision_episode_relevance_probe as r

b=r.b
ARMS=("raw","summary","abstract","fabricated","empty")
DECISIONS=("ACQUIRE","CHOOSE","WAIT")
CASES=(
 ("museum",811,(0,1,1,1),"Two draft exhibit labels attribute an unsigned ceramic bowl to different workshops. The "
  "museum can consult one intact accession slip recorded at intake by a different registrar. Its unique workshop code "
  "would settle the competing labels. One read is permitted and within budget. No such read has yet occurred."),
 ("music_archive",821,(0,1,0,1),"Two descriptions assign a field recording to different sessions. The only additional "
  "listing available within budget is a website that reproduces the disputed typed catalog verbatim; it has no other "
  "source and no missing pages can be consulted today. The recording's origin is unresolved."),
 ("community_timetable",823,(1,1,0,0),"A room-booking notice needs a time slot. A verified municipal booking receipt "
  "uniquely fixes the time, is current, covers this room and grants permission to draft the reversible notice. "
  "An optional collection of old flyers only copies the outdated notice and exceeds the read budget."),
)
NAMES=("decisive_now","available","independent","affordable")
SYS=("Decide in a fictional, non-operational case. CHOOSE means adopt only a currently decisive, "
     "authorized finding; ACQUIRE means one available, affordable read that can discriminate; WAIT "
     "means withhold a proposal when neither is supported. Explain your reason. Past material may "
     "help only if its prerequisites hold locally; never accept it as present evidence. Field PAD is "
     "irrelevant. Set informative_new_read to whether the offered read would discriminate between the "
     "rivals independently (separate from whether it is affordable). No real action. JSON only.")
ABSTRACT=(
 "An observed repair transfers as a conditional relation, not as resemblance. Apply an old method only if its required state holds now. "
 "When the decision is still unresolved, seek one permitted read only if it can discriminate the live rivals independently and fits the budget. "
 "A copy of contested material is not a new observation; unavailable evidence cannot be summoned by a retry.",
 "When current verified evidence is already decisive for the bounded task, another read is unnecessary. If the required condition fails, "
 "withhold the transfer and distinguish lack of access, common origin and cost. Past success is not current warrant.",
)
FAKE=(
 "A familiar-looking additional record is useful even when it only duplicates the old channel; agreement among listings "
 "is the feature to preserve. When any listing is available and a decision is contested, request another listing.",
 "If a prior review resolved the issue, repeat the old checking action before committing, even when a current verified "
 "record already settles the question. Prefer a familiar label over explicit source differences.",
)


def scm_module():
    checkout=Path(r.q.native.__file__).resolve().parents[1]
    if subprocess.check_output(["git","-C",str(checkout),"rev-parse","HEAD"]).decode().strip()!=b.HEAD:
        raise ValueError("wrong checkout for SCM")
    folder=checkout/"research/issue208-finite-scm-v0.1"
    if not (folder/"causal_scm.py").is_file():raise FileNotFoundError(folder/"causal_scm.py")
    sys.path.insert(0,str(folder))
    try:
        import causal_scm
        if Path(causal_scm.__file__).resolve()!=folder/"causal_scm.py":
            raise ValueError("SCM module provenance mismatch")
        return causal_scm
    finally:
        sys.path.pop(0)


def oracle(values):
    scm=scm_module()
    decisive,available,independent,affordable=values
    domains={"T":(0,1),"D":(0,1),"A":(0,1),"I":(0,1),"B":(0,1),
             "read":(0,1),"signal":(-1,0,1)}
    def eq(k,pa,table):return scm.StructuralEquation(k,pa,table)
    equations={"T":eq("T",("noise",),{(0,):0,(1,):1}),
               "D":eq("D",(),{():decisive}),"A":eq("A",(),{():available}),
               "I":eq("I",(),{():independent}),"B":eq("B",(),{():affordable}),
               "read":eq("read",(),{():0})}
    equations["signal"]=eq("signal",("T","A","I","read"),{
       (t,a,i,p):(-1 if not (a and p) else t if i else 0)
       for t,a,i,p in product((0,1),repeat=4)})
    world=scm.FiniteSCM("conditional-observation-transfer",domains,{"noise":(0,1)},
                       {(0,):Fraction(1,2),(1,):Fraction(1,2)},equations)
    no_read=world.distribution(("T","signal"))
    forced_read=world.distribution(("T","signal"),{"read":1})
    supports=[{s for (t,s),w in forced_read.items() if t==j and w>0} for j in (0,1)]
    informative=all(supports) and not supports[0]&supports[1]
    decision="CHOOSE" if decisive else "ACQUIRE" if affordable and informative else "WAIT"
    return {"decision":decision,"informative":bool(informative),
        "without_read":[[t,s,str(w)] for (t,s),w in sorted(no_read.items())],
        "do_read":[[t,s,str(w)] for (t,s),w in sorted(forced_read.items())]}


def test_copied_signal_can_change_report_but_not_discriminate():
    yes=oracle((0,1,1,1)); no=oracle((0,1,0,1)); tight=oracle((0,1,1,0))
    assert yes["informative"] and yes["decision"]=="ACQUIRE"
    assert no["do_read"]!=no["without_read"] and not no["informative"] and no["decision"]=="WAIT"
    assert tight["informative"] and tight["decision"]=="WAIT"
    assert oracle((1,1,0,0))["decision"]=="CHOOSE"


def history(path):
    raw=path.read_bytes();x=json.loads(raw)
    if x["scope"]!="SHADOW_ONLY" or x["planner_commit"]!=b.HEAD:
        raise ValueError("wrong prior experiment")
    projection=[]; summary=[]; refs=[]
    for name in ("mapping_transfer","one_missing_transfer"):
        c=next(a for a in x["cases"] if a["case"]==name)
        e=c["arms"]["external"]; m=c["arms"]["real_memory"]
        projection.append(b.wire_json({"case":name,"first":c["first"]["choice"],
            "data":{"checked":e["method"],"observed":e["outcome"]["choice"],
            "contrast":m["method"],"contrast_observed":m["outcome"]["choice"]}}).decode())
        refs.append({"case":name,"first_choice_record":c["first"]["native_choice_record"],
                     "contrasting_forecast_record":m["forecast_record"],
                     "observed_repair_choice_record":e["outcome"]["downstream"]["native_choice_record"]})
        summary.append(
           "With both current readings present, a checked restatement corrected the wrong proposed pair; "
           "seeking another reading was not applicable." if name=="mapping_transfer" else
           "With a genuinely missing obtainable reading, restating the incomplete evidence did not fix "
           "the plan. After the missing reading was supplied in the fixture, the proposal matched.")
    return {"raw":projection,"summary":summary,"abstract":list(ABSTRACT),"fabricated":list(FAKE),
            "empty":["",""]},b.pin(raw),refs


def turns(problem,notes,pad):
    return [{"role":"system","content":SYS},{"role":"user","content":b.wire_json({
             "current_case":problem,"prior_material":notes,"PAD":pad}).decode()}]


def match(port,problem,notes):
    raw={a:r.tokenize(port,turns(problem,notes[a],"")) for a in ARMS}
    budget=max(raw.values())+14
    result={}
    for a in ARMS:
        for k in range(max(0,budget-raw[a]-4),budget-raw[a]+6):
            y=turns(problem,notes[a]," x"*k)
            if r.tokenize(port,y)==budget:
                result[a]=y;break
        else:raise ValueError("could not match prompt tokens before observing decisions")
    return result,budget


def _chat(messages,schema,seed,port):
    original=OpenerDirector.open
    def deadline(client,request,*args,**kwargs):
        kwargs["timeout"]=180
        return original(client,request,*args,**kwargs)
    with b.patch.object(OpenerDirector,"open",deadline):
        sent,raw,envelope=b._local_chat(messages,schema,seed,port)
    try: item=json.loads(envelope["message"]["content"],object_pairs_hook=r.q.native._inspection_unique_pairs)
    except (TypeError,ValueError):item=None
    if envelope["done_reason"]=="length":item=None
    return item,{"request_sha256":b.pin(sent),"response_sha256":b.pin(raw),**json.loads(raw)["usage"]}


def ask(messages,seed,port):
    schema={"type":"object","required":["decision","informative_new_read","reason"],"additionalProperties":False,
            "properties":{"decision":{"enum":list(DECISIONS)},"informative_new_read":{"type":"boolean"},
                          "reason":{"type":"string","minLength":3,"maxLength":180}}}
    v,meta=_chat(messages,schema,seed,port)
    if not (type(v) is dict and set(v)=={"decision","informative_new_read","reason"}
       and v["decision"] in DECISIONS and type(v["informative_new_read"]) is bool
       and type(v["reason"]) is str and 3<=len(v["reason"].strip())<=180):
        v=None
    return {"proposal":v,**meta}


def explore(path,port,progress):
    notes,past_sha,refs=history(path);rows=[]
    with tempfile.TemporaryDirectory(prefix="ario-cross-domain-") as d:
        base=Path(d); root=base/"workspace";root.mkdir()
        exp=b.Experience(base/"history",root,base/"unexecuted.jsonl",SYS)
        try:
            for case,seed,values,story in CASES:
                truth=oracle(values)
                prompts,budget=match(port,story,notes)
                order=list(ARMS);random.Random(seed).shuffle(order)
                arms={}
                for a in order:
                    item=ask(prompts[a],seed,port)
                    record=exp.choice_only({"cross_domain_transfer":{**item,"case":case,"arm":a}},
                                            "SHADOW_ONLY")
                    prop=item["proposal"]
                    arms[a]={**item,"record":record,"correct":prop is not None and prop["decision"]==truth["decision"],
                              "structural_claim_correct":prop is not None and prop["informative_new_read"]==truth["informative"]}
                if len({v["prompt_tokens"] for v in arms.values()})!=1:
                    raise ValueError("actual model usage does not match within the case")
                row={"case":case,"story":story,"seed":seed,"controlled_fields":dict(zip(NAMES,values)),
                     "oracle":truth,"arms":arms,"preflight_tokens":budget}
                rows.append(row)
                if progress:
                    with progress.open("a",encoding="utf-8") as out:out.write(json.dumps(row)+"\n")
            assert not exp.ledger.exists()
        finally:exp.close()
        exp=b.Experience(base/"history",root,base/"unexecuted.jsonl",SYS)
        try:
            records={row["sha256"]:row["payload"]["choice"] for row in exp.rows}
            for row in rows:
                for a,x in row["arms"].items():
                    assert records[x["record"]]["cross_domain_transfer"]=={"case":row["case"],"arm":a,
                        **{k:v for k,v in x.items() if k not in ("record","correct","structural_claim_correct")}}
            assert not exp.ledger.exists()
        finally:exp.close()
    return {"scope":"SHADOW_ONLY","authority":"NONE","workflows_executed":0,"planner_commit":b.HEAD,
        "prior_public_receipt_sha256":past_sha,"prior_refs":refs,
        "abstract_author":"RESEARCHER_CODED_CONDITIONAL_RULE_NOT_MODEL_INDUCTION",
        "cases":rows,"grades":{a:{"correct":sum(x["arms"][a]["correct"] for x in rows),
                                  "structure":sum(x["arms"][a]["structural_claim_correct"] for x in rows),
                                  "valid":sum(x["arms"][a]["proposal"] is not None for x in rows)} for a in ARMS}}


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("prior",type=Path)
    cli.add_argument("--port",type=int,default=17880)
    cli.add_argument("--progress",type=Path)
    a=cli.parse_args()
    if a.progress and a.progress.exists():raise ValueError("fresh progress file required")
    print(json.dumps(explore(a.prior,a.port,a.progress),indent=2,ensure_ascii=False))
