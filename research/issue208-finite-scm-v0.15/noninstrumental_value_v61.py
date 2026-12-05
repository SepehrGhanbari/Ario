"""v0.61: declared noninstrumental preference under matched rival controls."""
from copy import deepcopy
from itertools import product
from preference_evolution_v35 import assess as history_assess
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_NONINSTRUMENTAL_VALUE_V1"
KINDS=("beauty","wonder","discovery")
FACTORS=("candidate","utility","reward","novelty")
CELLS=set(product((0,1),repeat=4))
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=300

def freeze(kind,parties,cases,*,unrepresented):
    require(kind in KINDS,"unknown candidate")
    require(type(parties) is list and 1<=len(parties)<=8 and all(text(p) for p in parties)
            and len(set(parties))==len(parties),"bad parties")
    require(type(unrepresented) is list and len(unrepresented)<=16 and all(text(p) for p in unrepresented)
            and len(set(unrepresented))==len(unrepresented) and not set(parties)&set(unrepresented),"bad coverage")
    require(type(cases) is list and 32<=len(cases)<=128,"case bound")
    ids=set();refs=set();coverage={"calibration":set(),"holdout":set()}
    for c in cases:
        require(type(c) is dict and set(c)=={"id","block","bits","source_ref","comparison","admissibility"}
                and text(c["id"]) and c["id"] not in ids and text(c["source_ref"]) and c["source_ref"] not in refs
                and text(c["comparison"]) and c["block"] in coverage and c["admissibility"] in ("allowed","denied","unknown"),
                "bad case")
        require(type(c["bits"]) is list and len(c["bits"])==4 and all(type(b) is int and b in (0,1) for b in c["bits"]),"bad factors")
        ids.add(c["id"]);refs.add(c["source_ref"]);coverage[c["block"]].add(tuple(c["bits"]))
    require(all(v==CELLS for v in coverage.values()),"need full factorial in each block")
    return wrap({"schema":SCHEMA,"kind":kind,"parties":sorted(parties),"cases":deepcopy(cases),
                 "factors":list(FACTORS),"unrepresented":list(unrepresented),"used_refs":sorted(refs),
                 "action_authorized":False})

def proposition(plan,case_id):
    p=plan["record"]
    c=next((x for x in p["cases"] if x["id"]==case_id),None)
    require(c is not None,"unknown case")
    return {"plan_sha256":plan["sha256"],"case":c,"candidate_kind":p["kind"],
            "meaning":"ENDORSE_OPTION_OVER_DECLARED_REFERENCE; NO_ACTION"}

def evaluate(plan,pin,histories):
    p=plan["record"]
    require(pin==plan["sha256"]==digest(p) and freeze(p["kind"],p["parties"],p["cases"],
            unrepresented=p["unrepresented"])==plan,"plan replay mismatch")
    ids={c["id"] for c in p["cases"]};refs=set(p["used_refs"])
    require(type(histories) is dict and set(histories)<=set(p["parties"]),"bad roster")
    reports={}
    for who in p["parties"]:
        hs=histories.get(who,{})
        require(type(hs) is dict and set(hs)<=ids,"unknown case")
        rows=[]
        for c in p["cases"]:
            label=None;state="MISSING";pressure="PRESSURE_UNKNOWN"
            if c["id"] in hs:
                h=hs[c["id"]];a=history_assess(h,h["sha256"])["record"]
                require(a["party"]==who and a["subject"]=="noninstrumental:"+c["id"] and
                        a["proposition_sha256"]==digest(proposition(plan,c["id"])),"history binding mismatch")
                for e in h["record"]["events"]:
                    ref=e["event"]["source_ref"];require(ref not in refs,"reused evidence");refs.add(ref)
                last=a["latest_declaration"];pressure=a["pressure_status"]
                if last and a["fresh_declaration"]:
                    state=last["endorsement"]
                    if c["admissibility"]=="allowed" and pressure=="NO_CURRENT_PRESSURE_REPORTED" and not a["pressure_report_ids"] and last["setting"]=="private":
                        if state=="endorsed":label=1
                        elif state=="not_endorsed":label=0
            rows.append({"id":c["id"],"block":c["block"],"bits":c["bits"],"label":label,
                         "declaration":state,"pressure":pressure,"admissibility":c["admissibility"]})
        # Fixed rival family, no fitting on held-out declarations. Compare
        # identity and negation of each factor plus constants separately.
        rivals={k:(lambda b,i=i:b[i]) for i,k in enumerate(FACTORS)}
        rivals.update({"not_"+k:(lambda b,i=i:1-b[i]) for i,k in enumerate(FACTORS)})
        rivals.update({"always":lambda b:1,"never":lambda b:0})
        blocks={}
        for block in ("calibration","holdout"):
            rs=[x for x in rows if x["block"]==block]
            blocks[block]={"unknown":[x["id"] for x in rs if x["label"] is None],
                "mismatches":{k:[x["id"] for x in rs if x["label"] is not None and f(x["bits"])!=x["label"]] for k,f in rivals.items()},
                "zero_instrumental_pair":{str(b):[x["id"] for x in rs if x["bits"]==[b,0,0,0] and x["label"]==b] for b in (0,1)}}
        complete=not any(x["label"] is None for x in rows)
        survives={k for k in rivals if all(not z["mismatches"][k] for z in blocks.values())}
        status=("UNRESOLVED_COVERAGE" if not complete or p["unrepresented"] else
                "CANDIDATE_PATTERN_REPLICATED" if survives=={"candidate"} else
                "RIVAL_PATTERN_RETAINED" if survives else "OUTSIDE_DECLARED_SINGLE_FACTOR_GRAMMAR")
        reports[who]={"rows":rows,"blocks":blocks,"surviving_patterns":sorted(survives),"status":status}
    return wrap({"schema":"ARIO_208_NONINSTRUMENTAL_VALUE_RESULT_V1","plan_sha256":pin,"histories":deepcopy(histories),
                 "reports":reports,"scope":"DECLARED_BINARY_FACTORS_AND_PREFERENCES_ONLY",
                 "intrinsic_value":"NOT_ESTABLISHED","subjective_experience":"NOT_ESTABLISHED",
                 "unmeasured_instrumentality":"NOT_EXCLUDED","consent":"NOT_AUTHENTICATED",
                 "aggregation":"NONE","action_authorized":False})
