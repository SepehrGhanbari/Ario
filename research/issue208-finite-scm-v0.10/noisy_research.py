"""Research-only extensions to existing finite SCM and adaptive planner."""
from fractions import Fraction as F
from itertools import product
from causal_scm import FiniteSCM, StructuralEquation
from experiment_design import exact, nonnegative, likelihoods
from adaptive_design import plan


def noisy_sensor(model, source, sensor, flip, missing):
    """Independent binary misclassification and erasure, declared not inferred.

    Missing is an explicit outcome, never dropped or treated as zero.
    Appending a leaf does not change the true causal estimand.
    """
    flip, missing=map(exact,(flip,missing))
    model.validate()
    if not 0<=flip<=1 or not 0<=missing<=1:
        raise ValueError("Invalid channel probability")
    if model.endogenous_domains.get(source)!=(0,1):
        raise ValueError("Binary sensor source required")
    noise=sensor+"_noise"
    names=set(model.endogenous_domains)|set(model.exogenous_domains)
    if not sensor or sensor in names or noise in names:
        raise ValueError("Sensor name collision")
    ed=dict(model.endogenous_domains)
    ed[sensor]=(0,1,"?")
    xd=dict(model.exogenous_domains)
    xd[noise]=("correct","flip","missing")
    weights={"correct":(1-missing)*(1-flip),"flip":(1-missing)*flip,"missing":missing}
    if len(model.exogenous_distribution)*3>4096:
        raise ValueError("Noise state budget exceeded")
    law={row+(n,):p*q for row,p in model.exogenous_distribution.items() for n,q in weights.items()}
    eq=dict(model.equations)
    eq[sensor]=StructuralEquation(sensor,(source,noise),{
        (v,n):"?" if n=="missing" else v^int(n=="flip")
        for v,n in product((0,1),weights)})
    return FiniteSCM(model.model_id,ed,xd,law,eq)


def choose_policy(models,prior,variables,observed,designs,threshold,cost_budget,
                  harm_budget,adaptive_overhead=F(0),horizon=2):
    """Select simple fixed plan unless adaptive expected net value strictly wins.

    Overhead is a declared utility debit, not a measured latency or experiment
    budget. Both policies use same terminal utility and pathwise experiment
    constraints. The choice is conditional on the supplied class and prior.
    """
    overhead=nonnegative(adaptive_overhead)
    r=plan(models,prior,variables,observed,designs,threshold,cost_budget,harm_budget,horizon)
    if r["policy"] is None:
        return {"status":"MODEL_SET_REVIEW_REQUIRED","selected":None,"action_authorized":False}
    adaptive=r["policy"]["value"]-overhead
    fixed=r["best_fixed_value"]
    return {"status":"METHOD_SELECTED_WITHIN_DECLARED_ASSUMPTIONS",
            "selected":"adaptive" if adaptive>fixed else "fixed",
            "adaptive_net":adaptive,"fixed_net":fixed,
            "advantage_after_overhead":adaptive-fixed,"declared_overhead":overhead,
            "fixed_sequence":r["best_fixed_sequence"],"plan":r,
            "candidate_set_completeness":"UNVERIFIED","action_authorized":False}


def monitor(models,designs,history,alpha=F(1,20),cost_budget=F(1),harm_budget=F(4)):
    """Anytime-valid model-class check for fixed finite null and fresh IID units.

    For each null model i, use a uniform predictive alternative over the full
    declared measurement domain at each chosen design. L_alt/L_i is a
    nonnegative supermartingale under i, including support-zero cases.
    Crossing 1/alpha excludes i. Reject the class only when every member
    has crossed (possibly at different times). Under any fixed member,
    false class rejection probability is <= alpha, including adaptive
    predictable design choice and early stopping. No multiplicity adjustment
    is necessary for the *class* rejection, not individual false exclusions.

    Not a test of real IID, sensor calibration, or causal truth. History must
    be unselected from the preregistered start; no reset or post-hoc tuning.
    """
    models,designs,history=tuple(models),tuple(designs),tuple(history)
    alpha=exact(alpha)
    cb,hb=map(nonnegative,(cost_budget,harm_budget))
    if not 0<alpha<1 or not 1<=len(models)<=8 or len(designs)>8 or len(history)>8:
        raise ValueError("Monitor scope exceeded")
    ids=[m.model_id for m in models]
    if len(set(ids))!=len(ids) or len({d.design_id for d in designs})!=len(designs):
        raise ValueError("Duplicate model/design")
    for m in models:
        m.validate()
    eligible={}
    for d in designs:
        laws=likelihoods(models,d)
        domain=tuple(product(tuple(product(*(models[0].endogenous_domains[v] for v in d.query))),repeat=d.samples))
        if d.feasibility=="SYNTHETIC_FEASIBLE" and d.harm is not None:
            eligible[d.design_id]=(d,laws,set(domain))
    null={i:F(1) for i in ids}; alt=F(1)
    excluded=set(); steps=[]
    for did,outcome in history:
        if did not in eligible:
            raise ValueError("Ineligible measurement")
        d,laws,domain=eligible[did]
        if outcome not in domain or d.cost>cb or d.harm>hb:
            raise ValueError("Invalid outcome or cumulative budget")
        cb-=d.cost;hb-=d.harm
        alt/=len(domain)
        for i in ids:
            null[i]*=laws[i].get(outcome,F(0))
            if null[i]==0 or alt*alpha>=null[i]:
                excluded.add(i)
        steps.append({"design":did,"outcome":outcome,"alternative_likelihood":alt,
                      "null_likelihoods":dict(null),"excluded":sorted(excluded)})
    return {"status":"MODEL_CLASS_REVIEW_REQUIRED" if len(excluded)==len(ids) else "CLASS_NOT_REJECTED",
            "remaining_models":[i for i in ids if i not in excluded],
            "excluded_models":sorted(excluded),"steps":steps,"remaining_cost":cb,"remaining_harm":hb,
            "alpha":alpha,"candidate_set_completeness":"UNVERIFIED",
            "assumptions_verified":False,"action_authorized":False}
