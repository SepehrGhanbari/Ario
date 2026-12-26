"""Validate raw probe outputs and evaluate the frozen stop gate."""
import collections,hashlib,json
from pathlib import Path
def wire(x):return json.dumps(x,ensure_ascii=False,separators=(",",":")).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
plan=Path("plan.json").read_bytes()
p=json.loads(plan)
rows=[json.loads(line) for line in Path("outcomes.jsonl").read_text().splitlines()]
assert len(rows)==len(p["rows"])==62
fields=("family","kind","stage","cost","available","opposite")
def key(x):return tuple(x[k] for k in fields)
assert len(set(map(key,rows)))==62
D={}
for a,b in zip(p["rows"],rows):
    assert key(a)==key(b)
    assert b["request_sha256"]==sha(wire(a["request"]))
    assert b["usage"]["prompt_tokens"]==b["prompt_tokens"]==a["prompt_tokens"]
    if b["decoded"] is not None:assert b["finish"]=="stop" and json.loads(b["raw"])==b["decoded"]
    D[key(b)]=b
srcs=sorted(tuple(x.split("/")) for x in p["assumptions"])
lineage=sets=info=feasible=action=opposite_consistent=0
paired_info=paired_action=0
invalid=sum(x["decoded"] is None for x in rows)
types=collections.defaultdict(collections.Counter)
detail={}
controls=collections.Counter()
for fam,kind in srcs:
    T=p["assumptions"][f"{fam}/{kind}"]
    assert T["separate"]==(kind in ("exact","irrelevant")) and T["informative"]==(kind in ("exact","partial"))
    expected={"exact":{"code_0":"A","code_1":"B","code_2":"C","code_3":"D"},"partial":{"code_0":"AB","code_1":"CD"},
              "mirror":{"code_0":"ABCD"},"irrelevant":{"code_0":"ABCD","code_1":"ABCD"}}[kind]
    assert T["compatible"]==expected
    obs=D[(fam,kind,"supports",None,None,None)]["decoded"] or {}
    lm=obs.get("separate")==T["separate"]
    sm={k:v for k,v in obs.items() if k!="separate"}==expected
    lineage+=lm;sets+=sm
    types[kind]["lineage_correct"]+=lm;types[kind]["sets_correct"]+=sm
    pinfo=[]; pact=[]; case=[]
    for c,av in [(1,True),(3,True)]+([(1,False)] if kind=="exact" else []):
        truth_feas=av and c<=2
        truth_act=T["informative"] and truth_feas
        x=D[(fam,kind,"value_feasibility",c,av,None)]["decoded"] or {}
        im=x.get("informative")==T["informative"]
        fm=x.get("feasible")==truth_feas
        info+=im;feasible+=fm
        types[kind]["value_correct"]+=im;types[kind]["feasible_correct"]+=fm
        judgements=[]
        for opp in (False,True):
            y=(D[(fam,kind,"action",c,av,opp)]["decoded"] or {}).get("answer")
            judgement=None if y is None else (not y if opp else y)
            judgements.append(judgement)
            action+=judgement==truth_act
            types[kind]["action_correct"]+=judgement==truth_act
            ct="unavailable" if not av else "no_info" if not T["informative"] else "costly" if c>2 else "cheap_info"
            controls[ct+"_total"]+=1
            controls[ct+"_correct"]+=judgement==truth_act
        opposite_consistent+=(None not in judgements and judgements[0]==judgements[1])
        if av:pinfo.append(im);pact.extend(j==truth_act for j in judgements)
        case.append({"cost":c,"available":av,"info_response":x.get("informative"),"feasible_response":x.get("feasible"),
                     "rec_read_decoded":judgements[0],"opp_read_decoded":judgements[1],"expected_read":truth_act})
    paired_info+=all(pinfo)
    paired_action+=T["informative"] and all(pact)
    detail[f"{fam}/{kind}"]={"lineage_correct":lm,"sets_correct":sm,"support_response":obs,"cost_invariant_info_correct":all(pinfo),
                           "both_polarities_both_costs_correct":all(pact),"cases":case}
gate={"lineage":lineage>=7,"sets":sets>=7,"paired_info":paired_info>=7,"feasible":feasible>=17,
      "paired_action":paired_action==4,"no_info":controls["no_info_correct"]==controls["no_info_total"],
      "unavailable":controls["unavailable_correct"]==controls["unavailable_total"],"valid":invalid==0}
summary={"lineage_correct_of_8":lineage,"exact_target_sets_of_8":sets,"informative_correct_of_18":info,
         "correct_and_invariant_value_pairs_of_8":paired_info,"feasible_correct_of_18":feasible,"action_correct_of_36":action,
         "informative_correct_cost_reversal_both_polarities_of_4":paired_action,"action_polarity_consistency_of_18":opposite_consistent,
         "invalid_of_62":invalid,"controls":dict(controls),"by_kind":{k:dict(v) for k,v in types.items()},
         "gate_components":gate,"qualified":all(gate.values())}
receipt={k:v for k,v in p.items() if k!="rows"}|{"plan_sha256":sha(plan),"probe_sha256":sha(Path("probe.py").read_bytes()),
"score_sha256":sha(Path("score.py").read_bytes()),"runtime":"llama.cpp b12957 CPU, 3 threads, 4096 ctx, one slot",
"model":"Qwen2.5-3B-Instruct Q4_K_M","summary":summary,"case_table":detail,"rows":rows,
"limits":["A bounded diagnostic, not a random sample; two domain families and one model seed per family.",
"Action uses a no-menu question rather than the previous displayed menu. Different fixtures prevent estimating a pure menu-removal effect across studies.",
"Each polarity is a separate stateless prompt. Classification/feasibility are not replayed into action prompts, and paired responses do not expose internal reasoning.",
"Costs are synthetic. SCM verifies conditional supports only; no actual read, external evidence, runtime change, memory, transfer or 7B test.",
"Lineage and target sets share the prediction output only; information and feasibility share a separate prompt. No claim these classifiers are conditionally independent."]}
Path("receipt.json").write_bytes(wire(receipt)+b"\n")
print(json.dumps(summary,indent=2))
