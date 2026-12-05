"""v0.63: distinguish changes in declared valuation from latent origin."""
from copy import deepcopy
from itertools import product
from artistic_meaning_v62 import evaluate as art_evaluate
from preference_evolution_v35 import assess as history_assess
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_VALUE_FORMATION_V1"
PHASES=("before","control","after","delayed")
CELLS=set(product((0,1),repeat=2))
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=200

def freeze(args,art,ap,result,rh,candidate,cases,*,unrepresented):
    a=art["record"];r=result["record"]
    require(rh==result["sha256"]==digest(r) and art_evaluate(*args,art,ap,r["interpretations"])==result,"art replay mismatch")
    require(type(candidate) is dict and set(candidate)=={"old_dimension","candidate_dimension","source_ref"} and
            all(text(x) for x in candidate.values()) and candidate["old_dimension"]!=candidate["candidate_dimension"],"bad dimensions")
    refs=set(a["used_refs"])
    for z in r["interpretations"].values():
        refs.add(z["source_ref"])
        for h in z["histories"].values():refs.update(e["event"]["source_ref"] for e in h["record"]["events"])
    require(candidate["source_ref"] not in refs,"reused reference")
    refs.add(candidate["source_ref"])
    require(type(unrepresented) is list and len(unrepresented)<=16 and all(text(x) for x in unrepresented)
            and len(set(unrepresented))==len(unrepresented) and not set(unrepresented)&set(a["readers"]),"bad missing roster")
    require(type(cases) is list and 16<=len(cases)<=128,"case bound")
    ids=set();coverage={p:set() for p in PHASES}
    for c in cases:
        require(type(c) is dict and set(c)=={"id","phase","bits","source_ref","comparison","admissibility"}
            and text(c["id"]) and c["id"] not in ids and text(c["source_ref"]) and c["source_ref"] not in refs
            and c["phase"] in PHASES and text(c["comparison"]) and c["admissibility"] in ("allowed","denied","unknown"),"bad case")
        require(type(c["bits"]) is list and len(c["bits"])==2 and all(type(b) is int and b in (0,1) for b in c["bits"]),"bad factors")
        ids.add(c["id"]);refs.add(c["source_ref"]);coverage[c["phase"]].add(tuple(c["bits"]))
    require(all(v==CELLS for v in coverage.values()),"need full grid per phase")
    return wrap({"schema":SCHEMA,"art_plan_sha256":ap,"art_result_sha256":rh,"candidate":deepcopy(candidate),
        "cases":deepcopy(cases),"readers":a["readers"],"art_status":{k:v["status"] for k,v in r["reports"].items()},
        "unrepresented":sorted(set(unrepresented)|set(a["unrepresented"])),"used_refs":sorted(refs),"action_authorized":False})

def proposition(plan,who,case_id):
    p=plan["record"];c=next((x for x in p["cases"] if x["id"]==case_id),None)
    require(who in p["readers"] and c is not None,"bad proposition scope")
    return {"plan_sha256":plan["sha256"],"reader":who,"case":c,"dimensions":p["candidate"],
        "meaning":"ENDORSE_OPTION_OVER_REFERENCE_NOT_ADOPT_VALUE"}

def evaluate(args,art,ap,result,rh,plan,pin,histories):
    p=plan["record"]
    require(pin==plan["sha256"]==digest(p) and freeze(args,art,ap,result,rh,p["candidate"],p["cases"],
        unrepresented=p["unrepresented"])==plan,"plan replay mismatch")
    require(type(histories) is dict and set(histories)<=set(p["readers"]),"bad reader roster")
    ids={c["id"] for c in p["cases"]};refs=set(p["used_refs"]);reports={}
    for who in p["readers"]:
        hs=histories.get(who,{})
        require(type(hs) is dict and set(hs)<=ids,"bad case roster")
        rows=[];tables={phase:{} for phase in PHASES}
        for c in p["cases"]:
            label=None;origin="ORIGIN_UNRESOLVED";state="MISSING";pressure="PRESSURE_UNKNOWN"
            if c["id"] in hs:
                h=hs[c["id"]];a=history_assess(h,h["sha256"])["record"]
                require(a["party"]==who and a["subject"]=="formation:"+c["id"] and
                    a["proposition_sha256"]==digest(proposition(plan,who,c["id"])),"history mismatch")
                for e in h["record"]["events"]:
                    ref=e["event"]["source_ref"];require(ref not in refs,"reused reference");refs.add(ref)
                last=a["latest_declaration"];origin=a["origin_status"];pressure=a["pressure_status"]
                if last and a["fresh_declaration"]:
                    state=last["endorsement"]
                    if c["admissibility"]=="allowed" and pressure=="NO_CURRENT_PRESSURE_REPORTED" and not a["pressure_report_ids"] and last["setting"]=="private":
                        if state=="endorsed":label=1
                        elif state=="not_endorsed":label=0
            tables[c["phase"]].setdefault(tuple(c["bits"]),set()).add(label)
            rows.append({"id":c["id"],"phase":c["phase"],"bits":c["bits"],"label":label,
                "origin":origin,"declaration":state,"pressure":pressure})
        complete=all(len(v)==1 and None not in v for t in tables.values() for v in t.values())
        conflict=any(len(v-{None})>1 for t in tables.values() for v in t.values())
        def dep(t):
            return any(t[(o,0)]!=t[(o,1)] for o in (0,1))
        before,control,after,delayed=(tables[k] for k in PHASES)
        status="UNRESOLVED_COVERAGE";contrasts=[]
        if conflict:status="CONFLICTING_DECLARATIONS"
        elif complete and not p["unrepresented"]:
            for phase,t in tables.items():
                contrasts.append({"phase":phase,"candidate_dependence":dep(t),
                    "old_dependence":any(t[(0,n)]!=t[(1,n)] for n in (0,1)),
                    "table":[next(iter(t[k])) for k in sorted(CELLS)]})
            if before!=control:status="CONTROL_SHIFT"
            elif after!=delayed:status="DELAYED_PATTERN_CHANGED"
            elif dep(before) and before==after:status="PRIOR_CANDIDATE_PATTERN_RECORDED"
            elif dep(before):status="PRIOR_CANDIDATE_PATTERN_REVISED"
            elif dep(after):status="NEW_RECORDED_DIMENSION_PATTERN"
            elif before!=after:status="OLD_DIMENSION_PATTERN_REVISED"
            else:status="NO_RECORDED_CHANGE"
        reports[who]={"rows":rows,"contrasts":contrasts,"status":status,"art_status":p["art_status"][who],
            "origin_claims":sorted({x["origin"] for x in rows}),"latent_preexistence":"NOT_EXCLUDED"}
    return wrap({"schema":"ARIO_208_VALUE_FORMATION_RESULT_V1","plan_sha256":pin,"histories":deepcopy(histories),
        "reports":reports,"scope":"DECLARED_TWO_FACTOR_GRID_AND_PHASES_ONLY","causal_origin":"NOT_IDENTIFIED",
        "new_value":"NOT_ESTABLISHED","adoption":"NONE","consent":"NOT_AUTHENTICATED","action_authorized":False})
