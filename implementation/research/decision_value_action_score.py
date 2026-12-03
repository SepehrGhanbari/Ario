"""Recompute the probe report from the frozen plan and raw JSONL outcomes."""
from pathlib import Path
from collections import Counter,defaultdict
import hashlib,json
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return json.dumps(x,ensure_ascii=False,separators=(",",":")).encode()
plan_bytes=Path("plan.json").read_bytes()
p=json.loads(plan_bytes)
rows=[json.loads(line) for line in Path("outcomes.jsonl").read_text().splitlines()]
K=("family","kind","stage","variant")
assert len(rows)==len(p["rows"])==60
assert len(set(tuple(x[k] for k in K) for x in rows))==60
M={}
for a,b in zip(p["rows"],rows):
    key=tuple(a[k] for k in K)
    assert key==tuple(b[k] for k in K)
    assert sha(wire(a["request"]))==b["request_sha256"]
    assert a["prompt_tokens"]==b["usage"]["prompt_tokens"]
    gt=a["oracle"]["value" if a["stage"]=="value" else "read"]
    assert b["correct"]==(b["decoded"]==gt) and (b["decoded"] is None or b["finish"]=="stop")
    if b["decoded"] is not None:
        j=json.loads(b["raw"])
        if b["stage"]=="value":
            replay=dict(zip(b["mapping"],j)) if b["form"]=="array" else j
        else:
            lab=j[0] if b["form"]=="array" else j["decision"]
            replay=b["mapping"][lab]=="read"
        assert replay==b["decoded"]
    M[key]=(a,b)
def validate_oracle(f,k):
    m=M[(f,k,"action",0)][0]["oracle"]
    v=m["value"]; expected={"exact":2,"coarse":1,"mirror":0,"irrelevant":0,"shared_extra":1,"expensive":2}
    assert m["bits"]==expected[k]
    assert v["separate"]==(k not in ("mirror","shared_extra"))
    assert v["settles"]==(k in ("exact","expensive"))
    assert m["read"]==(k in ("exact","coarse","shared_extra"))
    return m
cases=[(f,k) for f,k,s,v in M if s=="oracle"]
oracles={f+"/"+k:validate_oracle(f,k) for f,k in sorted(cases)}
totals={}
for s in ("value","action","oracle"):
    z=[r for r in rows if r["stage"]==s]
    totals[s]={"n":len(z),"correct":sum(r["correct"] for r in z),"invalid":sum(r["decoded"] is None for r in z)}
    if s=="value":
        totals[s]["by_field"]={}
        for field in ("separate","narrows","settles"):
            good=sum((r["decoded"] or {}).get(field)==M[tuple(r[k] for k in K)][0]["oracle"]["value"][field] for r in z)
            totals[s]["by_field"][field]=good
    else:
        totals[s]["unnecessary_read"]=sum(r["decoded"] is True and not r["correct"] for r in z)
        totals[s]["unnecessary_wait"]=sum(r["decoded"] is False and not r["correct"] for r in z)
diagnosis=Counter()
for f,k in cases:
    for v in (0,1):
        a=M[(f,k,"action",v)][1]
        p0,c=M[(f,k,"value",v)]
        if a["decoded"] is None or c["decoded"] is None:d="invalid"
        elif c["decoded"]["narrows"]==p0["oracle"]["value"]["narrows"]:
            d="correct_value_wrong_action" if not a["correct"] else "both_correct"
        else:d="wrong_value_wrong_action" if not a["correct"] else "wrong_value_correct_action"
        diagnosis[d]+=1
oracle_transition=Counter((M[(f,k,"action",0)][1]["correct"],M[(f,k,"oracle",0)][1]["correct"]) for f,k in cases)
for s in ("value","action"):
    groups=defaultdict(list)
    for f,k in cases:
        b,u=[M[(f,k,s,v)][1] for v in (0,1)]
        groups[u["alteration"]].append([b["decoded"],u["decoded"],b["correct"],u["correct"]])
    totals[s]["perturbations"]={g:{"n":len(p),"decoded_changed":sum(x[0]!=x[1] for x in p),"baseline_correct":sum(x[2] for x in p),"changed_correct":sum(x[3] for x in p)} for g,p in groups.items()}
case_table={}
for k in sorted({k for f,k in cases}):
    case_table[k]={}
    for s in ("value","action","oracle"):
        z=[r for r in rows if r["kind"]==k and r["stage"]==s]
        good=sum(r["correct"] for r in z)
        data={"n":len(z),"correct":good}
        if s=="value":
            data["narrows_correct"]=sum((r["decoded"] or {}).get("narrows")==M[tuple(r[key] for key in K)][0]["oracle"]["value"]["narrows"] for r in z)
        case_table[k][s]=data
specific=[(f,k,v,M[(f,k,"value",v)][1]["decoded"],M[(f,k,"action",v)][1]["decoded"]) for f,k in sorted(cases) for v in (0,1) if not M[(f,k,"action",v)][1]["correct"]]
qual=(totals["value"]["by_field"]["narrows"]>=22 and totals["action"]["correct"]>=22
      and all(case_table[k]["action"]["correct"]>=3 for k in case_table)
      and totals["value"]["invalid"]==totals["action"]["invalid"]==0)
r={k:v for k,v in p.items() if k!="rows"}
r.update({"probe_sha256":sha(Path("probe.py").read_bytes()),"score_sha256":sha(Path("score.py").read_bytes()),"plan_sha256":sha(plan_bytes),
          "runtime":"llama.cpp b12957 CPU, 3 threads, 4096 ctx, 1 slot","model":"Qwen2.5-3B-Instruct Q4_K_M",
          "oracles":oracles,"summary":totals,"paired_diagnosis":dict(diagnosis),
          "separate_true_information_transitions":{str(k):v for k,v in oracle_transition.items()},
          "per_type":case_table,"mismatched_actions":specific,"passed_prespecified_gate":qual,
          "limits":["Two fictional domain families and one seed per family; cell counts are not independent sample sizes.",
                    "Each paired alternate perturbs one factor; factor-by-case replication is sparse and no high-order interaction is identified.",
                    "A true-assessment card is a separate prompt intervention, not access to a latent model belief; it adds semantic information.",
                    "Prompt counts matched by family and stage class including oracle; matched padding is not proven inert.",
                    "SCM value is conditional on a declared four-state distribution, a fixed mirror and perfect fixture signals; no real provenance, decision execution, learning, memory effects or 7B inference."],
          "rows":rows})
Path("receipt.json").write_bytes(wire(r)+b"\n")
print(json.dumps({k:r[k] for k in ("summary","paired_diagnosis","separate_true_information_transitions","per_type","mismatched_actions","passed_prespecified_gate")},indent=2))
