"""Paired, exact synthetic benchmark. No real experiment is executed."""
from fractions import Fraction as F
from collections import Counter
from itertools import product
from fixtures import m1_x_causes_y,m2_shared_cause
from research_policy import (public_step,initial_check,interval,preference,BY_ID,
                             THRESHOLD,COST_BUDGET,HARM_BUDGET)
from environment import worlds
from adaptive_design import plan,follow
from experiment_design import assess,likelihoods,posterior
from adaptive_fixtures import marker_case,parity_case,routing_case
from design_fixtures import case as frontdoor_case,V
from frontdoor import frontdoor_adjustment

SEEDS=(m1_x_causes_y(),m2_shared_cause())


def exact_episode(world,method,budget=COST_BUDGET,harm_cap=HARM_BUDGET):
    e=[world.initial()]
    cost=F(0); harm=F(0); trace=[]; previous=None
    revisions=0; nofit=0; rejects=0; fallback=0
    if method=="association":
        return {"preference":"ACT","bounds":None,"cost":cost,"harm":harm,
                "trace":trace,"revisions":0,"nofit":0,"rejected":0,"fallback":0}
    for step in range(3):
        if method=="integrated":
            r=public_step(SEEDS,e,budget-cost,harm_cap-harm,previous)
            previous=r["fit"]
            revisions+=previous["status"]=="NEW_HYPOTHESES_COMPATIBLE"
            nofit+=not bool(previous["survivors"])
            rejects+=r["holdout_rejected"]
            fallback+=r["selection_source"]=="DIRECT_ESTIMAND_FALLBACK"
            bounds,pref,selected=r["bounds"],r["preference"],r["selected"]
        else:
            bounds=interval(e)
            pref=preference(bounds)
            order={"fixed_two":("x0","x1"),"fixed_reverse":("x1","x0"),
                   "one_cheap":("x0",),"bounds_only":("x0","x1")}[method]
            selected=order[step] if step<len(order) else None
            if method=="bounds_only" and pref!="UNRESOLVED":
                selected=None
        if selected is None:
            break
        d=BY_ID[selected]
        if d.cost+cost>budget or d.harm+harm>harm_cap:
            break
        assert d.feasibility=="SYNTHETIC_FEASIBLE"
        cost+=d.cost; harm+=d.harm; trace.append(selected)
        e.append(world.measure(d))
    return {"preference":pref,"bounds":bounds,"cost":cost,"harm":harm,"trace":trace,
            "revisions":revisions,"nofit":nofit,"rejected":rejects,"fallback":fallback}


def summarize_exact(budget=COST_BUDGET,harm_cap=HARM_BUDGET):
    cases=worlds()
    out={}
    for method in ("association","one_cheap","fixed_two","fixed_reverse","bounds_only","integrated"):
        counts=Counter(); total=Counter()
        for w in cases:
            r=exact_episode(w,method,budget,harm_cap)
            truth=w.score_only()
            correct="ACT" if truth>THRESHOLD else "NO_ACT" if truth<THRESHOLD else "UNRESOLVED"
            counts["unresolved"]+=r["preference"]=="UNRESOLVED"
            counts["wrong_strict"]+=r["preference"]!="UNRESOLVED" and r["preference"]!=correct
            counts["correct_strict"]+=r["preference"]!="UNRESOLVED" and r["preference"]==correct
            counts["coverage_failures"]+=r["bounds"] is not None and not r["bounds"][0]<=truth<=r["bounds"][1]
            for k in ("cost","harm","revisions","nofit","rejected","fallback"):
                total[k]+=r[k]
            total["experiments"]+=len(r["trace"])
            # Abstention scores as no intervention for utility; report it
            # separately so a missed benefit is not hidden.
            utility=(truth-THRESHOLD) if r["preference"]=="ACT" else F(0)
            total["net_regret"]+=max(F(0),truth-THRESHOLD)-utility+r["cost"]
            assert r["cost"]<=budget and r["harm"]<=harm_cap
        out[method]={"worlds":len(cases),**dict(counts),
                     **{"mean_"+k:str(F(v)/len(cases)) for k,v in total.items()}}
    return out


def _actual_law(world,d):
    # Separate evaluation path from v0.5 likelihoods. Same underlying SCM
    # evaluator; this is not an independent implementation of SCM semantics.
    one=world.distribution(d.query,dict(d.intervention))
    out={}
    for rows in product(one,repeat=d.samples):
        p=F(1)
        for row in rows:
            p*=one[row]
        out[rows]=p
    return out


def sampled_case(case,threshold,cb,hb):
    models,p,variables,obs,designs=case
    policy=plan(models,p,variables,obs,designs,threshold,cb,hb)
    ds={d.design_id:d for d in designs}
    laws={d.design_id:likelihoods(models,d) for d in designs}
    effects={m.model_id:m.risk_difference("X","Y") for m in models}
    metrics={}
    for method in ("adaptive","fixed","greedy"):
        totals=Counter()
        # The true model and its probability are used only by the evaluator.
        for world in models:
            truth=effects[world.model_id]
            def visit(history,weights,c,h,mass):
                if method=="adaptive":
                    replay=follow(policy,history)
                    assert replay["status"]=="POLICY_STEP"
                    node=replay["node"]
                    assert node["posterior"]==weights
                    chosen=node.get("design_id") if node["action"]=="EXPERIMENT" else None
                elif method=="fixed":
                    seq=policy["best_fixed_sequence"]
                    chosen=seq[len(history)] if len(history)<len(seq) else None
                else:
                    active=tuple(m for m in models if weights[m.model_id]>0)
                    if len(history)>=2 or len(active)<2:
                        chosen=None
                    else:
                        q={m.model_id:weights[m.model_id] for m in active}
                        chosen=assess(active,q,variables,obs,designs,threshold,cb-c,hb-h)["selected"]
                if chosen is None:
                    g=sum(weights[i]*(effects[i]-threshold) for i in weights)
                    act=g>0
                    utility=(truth-threshold if act else F(0))-c
                    totals["utility"]+=mass*utility
                    totals["cost"]+=mass*c
                    totals["harm"]+=mass*h
                    totals["experiments"]+=mass*len(history)
                    totals["wrong"]+=mass*int((act and truth<threshold) or (not act and truth>threshold))
                    totals["mass"]+=mass
                    return
                d=ds[chosen]
                assert len(history)<2 and c+d.cost<=cb and h+d.harm<=hb
                assert d.harm is not None and d.feasibility=="SYNTHETIC_FEASIBLE"
                for outcome,q in _actual_law(world,d).items():
                    new=posterior(weights,laws[chosen],outcome)["posterior"]
                    assert new is not None
                    visit(history+[(chosen,outcome)],new,c+d.cost,h+d.harm,mass*q)
            visit([],dict(p),F(0),F(0),p[world.model_id])
        assert totals["mass"]==1
        metrics[method]={k:str(totals[k]) for k in ("utility","cost","harm","experiments","wrong")}
    assert F(metrics["adaptive"]["utility"])==policy["policy"]["value"]
    assert F(metrics["fixed"]["utility"])==policy["best_fixed_value"]
    return metrics


def summarize_sampled():
    m,p,o,d=frontdoor_case()
    fd=frontdoor_adjustment(m[0],o,V)
    assert fd["status"]=="FRONTDOOR_ADJUSTMENT_AVAILABLE"
    return {"marker":sampled_case(marker_case(),F(1,2),F(1,16),2),
            "parity":sampled_case(parity_case(),F(1,2),F(1,16),2),
            "routing":sampled_case(routing_case(),F(1,2),F(1,8),2),
            "frontdoor":sampled_case((m,p,V,o,d),F(1,8),F(1,32),2),
            "frontdoor_conditional_effect":str(fd["distribution_by_treatment"][1][(1,)]-
                                                fd["distribution_by_treatment"][0][(1,)])}
