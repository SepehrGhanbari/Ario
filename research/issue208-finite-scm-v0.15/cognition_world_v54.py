"""v0.54: declared SCM counterfactuals for cognition/world interaction."""
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
from predictive_revision import digest,model_record
from value_relations_v51 import law,parse
from epistemic_law_scopes_v53 import evaluate as replay_scope
from method_audit_v34 import require

SCHEMA="ARIO_208_COGNITION_WORLD_V1"
V=("C0","P0","K","A","C1","D1","L0","L1")
ARMS={"natural":{}, "without":{"K":0},"with":{"K":1},
      **{"k%d_a%d"%(k,a):{"K":k,"A":a} for k,a in product((0,1),repeat=2)}}

def profile(m):
    """Pair the same exogenous state under every arm, not independent marginals."""
    totals={n:F(0) for n in ("existing_discovery","new_regime_due_to_knowledge",
        "new_regime_without_knowledge","prevented_regime","law_switch_due_to_knowledge",
        "scope_mismatch","action_clamp_0_difference","action_clamp_1_difference")}
    for state,weight in m.exogenous_distribution.items():
        if not weight:continue
        point=replace(m,exogenous_distribution={s:F(s==state) for s in m.exogenous_distribution})
        results={n:dict(zip(V,next(iter(point.distribution(V,iv))))) for n,iv in ARMS.items()}
        lo,hi=results["without"],results["with"]
        require(len({(r["C0"],r["P0"],r["L0"]) for r in results.values()})==1,
                "initial state changed under later intervention")
        c,p=lo["C0"],lo["P0"]
        flags={"existing_discovery":p==1 and lo["D1"]==0 and hi["D1"]==1,
               "new_regime_due_to_knowledge":c==0 and lo["C1"]==0 and hi["C1"]==1,
               "new_regime_without_knowledge":c==0 and lo["C1"]==1,
               "prevented_regime":c==0 and lo["C1"]==1 and hi["C1"]==0,
               "law_switch_due_to_knowledge":lo["L1"]!=hi["L1"],
               "scope_mismatch":any(r["L0"]!=r["C0"] or r["L1"]!=r["C1"] for r in results.values()),
               "action_clamp_0_difference":results["k0_a0"]["C1"]!=results["k1_a0"]["C1"],
               "action_clamp_1_difference":results["k0_a1"]["C1"]!=results["k1_a1"]["C1"]}
        for n,flag in flags.items():totals[n]+=F(weight)*flag
    return {n:str(v) for n,v in totals.items()}

def freeze(axis,ad,parent,pd,scope,sd,scope_holdout,models,observed):
    result=replay_scope(axis,ad,parent,pd,scope,sd,scope_holdout)
    supported=[r["candidate"] for r in result["results"] if r["supported"]]
    require(len(supported)==1 and supported[0]["feature"]=="coupling","need unique supported coupling scope")
    require(2<=len(models)<=8 and len({m.model_id for m in models})==len(models),"bad roster")
    observed=parse(observed,len(V))
    roster=[];retained=[];profiles={};predictions={}
    for m in models:
        m.validate()
        require(set(m.endogenous_domains)==set(V) and all(m.endogenous_domains[v]==(0,1) for v in V)
                and len(m.exogenous_distribution)<=64,"model bound")
        roster.append({"id":m.model_id,"sha256":digest(model_record(m))})
        if law(m,V,{})!=observed:continue
        retained.append(m.model_id)
        profiles[m.model_id]=profile(m)
        predictions[m.model_id]={n:law(m,V,iv) for n,iv in ARMS.items() if n!="natural"}
    refs=set(scope["record"]["used_refs"])
    for w in scope_holdout:
        refs.add(w["structure_ref"]);refs.update(r["source_ref"] for r in w["rows"])
    rec={"schema":SCHEMA,"scope_sha256":sd,"scope_holdout_sha256":digest(scope_holdout),
         "scope_result":result,"law_codes":supported[0]["rules"],"observed":observed,
         "roster":roster,"retained":retained,"profiles":profiles,"predictions":predictions,
         "arms":{n:iv for n,iv in ARMS.items() if n!="natural"},"used_refs":sorted(refs),
         "action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}

def read(axis,ad,parent,pd,scope,sd,scope_holdout,models,plan,pin,observations):
    p=plan["record"]
    require(pin==plan["sha256"]==digest(p) and
            freeze(axis,ad,parent,pd,scope,sd,scope_holdout,models,p["observed"])==plan,
            "plan replay mismatch")
    require(type(observations) is list and len(observations)<=len(p["arms"]),"bad observations")
    seen=set();refs=set(p["used_refs"]);retained=list(p["retained"]);trace=[]
    for row in observations:
        require(type(row) is dict and set(row)=={"arm","plan_sha256","source_ref","law"}
                and row["plan_sha256"]==pin and row["arm"] in p["arms"]
                and row["arm"] not in seen,"bad arm binding")
        ref=row["source_ref"]
        require(type(ref) is str and bool(ref.strip()) and len(ref)<=1000 and ref not in refs,"reused reference")
        seen.add(row["arm"]);refs.add(ref)
        actual=parse(row["law"],len(V));before=list(retained)
        retained=[n for n in retained if p["predictions"][n][row["arm"]]==actual]
        trace.append({"arm":row["arm"],"source_ref":ref,"law":actual,"before":before,"after":retained})
    full=seen==set(p["arms"])
    profiles={n:p["profiles"][n] for n in retained}
    values={k:sorted({x[k] for x in profiles.values()},key=F)
            for k in next(iter(profiles.values()),{})}
    status=("MODEL_CLASS_REFUTED" if not retained else "INCOMPLETE_INTERVENTION_COVERAGE" if not full
            else "ONE_MODEL_RETAINED_NOT_PROVEN" if len(retained)==1 else "RETAINED_RIVALS")
    return {"status":status,"plan_sha256":pin,"trace":trace,"retained":retained,"profiles":profiles,
            "candidate_effect_values":values,"missing_arms":sorted(set(p["arms"])-seen),
            "law_codes":p["law_codes"],"scope":"EXACT_DECLARED_SCM_ONLY",
            "pairing":"SHARED_EXOGENOUS_STATE_ASSUMED_NOT_OBSERVED",
            "blocking":"CONTROLLED_CONTRAST_NOT_NATURAL_MEDIATION",
            "questions":"NEW_REGIME_MAY_MOTIVATE_RESEARCH_NOT_PROOF_OF_NOVEL_UNKNOWN",
            "roster_completeness":"UNVERIFIED","independence":"NOT_ESTABLISHED",
            "adoption_authorized":False,"action_authorized":False}
