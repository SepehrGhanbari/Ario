"""Exact, bounded experimental-design reference. No execution authority."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations, product
from math import prod
from scm_extensions import _canonical_joint


def exact(x):
    if type(x) not in (int,F):
        raise TypeError("Exact int or Fraction required")
    return F(x)


def nonnegative(x):
    x=exact(x)
    if x<0:
        raise ValueError("Negative budget or cost")
    return x


@dataclass(frozen=True)
class Design:
    design_id: str
    query: tuple
    intervention: tuple = ()
    samples: int = 1
    cost: F = F(0)
    harm: F | None = None
    feasibility: str = "UNKNOWN"


def _prior(models, prior):
    ids=tuple(m.model_id for m in models)
    if len(ids)<2 or len(set(ids))!=len(ids):
        raise ValueError("Two or more unique models required")
    if set(prior)!=set(ids):
        raise ValueError("Prior must cover exactly the declared models")
    p={i:exact(prior[i]) for i in ids}
    if min(p.values())<=0 or sum(p.values())!=1:
        raise ValueError("Strictly positive normalized prior required")
    return p


def _validate_design(d,models):
    if not d.design_id or not d.query or len(set(d.query))!=len(d.query):
        raise ValueError("Invalid design ID or query")
    if type(d.samples) is not int or not 1<=d.samples<=4:
        raise ValueError("Only 1-4 independent synthetic samples supported")
    if len(dict(d.intervention))!=len(d.intervention):
        raise ValueError("Duplicate intervention target")
    nonnegative(d.cost)
    if d.harm is not None:
        nonnegative(d.harm)
    if d.feasibility not in ("SYNTHETIC_FEASIBLE","UNKNOWN","NOT_FEASIBLE"):
        raise ValueError("Unknown feasibility label")
    for m in models:
        if not set(d.query)<=set(m.endogenous_domains):
            raise ValueError("Unknown query variable")
        if any(m.endogenous_domains[v]!=models[0].endogenous_domains[v] for v in d.query):
            raise ValueError("Incompatible measurement domains")
        for v,x in d.intervention:
            if v not in m.endogenous_domains or x not in m.endogenous_domains[v]:
                raise ValueError("Invalid intervention")
    if prod(len(models[0].endogenous_domains[v]) for v in d.query)**d.samples>4096:
        raise ValueError("Outcome-space budget exceeded")


def likelihoods(models,d):
    """Exact IID likelihood for a fixed design, not a claim of real IID data."""
    models=tuple(models)
    if not models or len({m.model_id for m in models})!=len(models):
        raise ValueError("Unique models required")
    _validate_design(d,models)
    result={}
    for m in models:
        one=m.distribution(d.query,dict(d.intervention))
        result[m.model_id]={rows:prod(one[row] for row in rows)
                            for rows in product(one,repeat=d.samples)}
    return result


def tv(a,b):
    return sum((abs(a.get(k,0)-b.get(k,0)) for k in set(a)|set(b)),F(0))/2


def posterior(prior, laws, observed):
    if set(prior)!=set(laws):
        raise ValueError("Prior/likelihood mismatch")
    p={i:nonnegative(w) for i,w in prior.items()}
    if sum(p.values())!=1:
        raise ValueError("Prior not normalized")
    normalized={i:{row:nonnegative(w) for row,w in laws[i].items()} for i in p}
    if any(sum(law.values())!=1 for law in normalized.values()):
        raise ValueError("Likelihood law not normalized")
    joint={i:p[i]*normalized[i].get(observed,F(0)) for i in p}
    mass=sum(joint.values())
    if not mass:
        return {"status":"OUTSIDE_POSITIVE_PRIOR_PREDICTIVE_SUPPORT","posterior":None}
    return {"status":"POSTERIOR_WITHIN_DECLARED_MODELS",
            "posterior":{i:w/mass for i,w in joint.items()}}


def assess(models, prior, observed_variables, observed, designs, threshold,
           cost_budget, harm_budget):
    """Rank by net EVSI for binary terminal choice; expose TV and Pareto set.

    Harm and feasibility are hard gates, not terms traded for information.
    Cost is in the same normalized utility units as ATE minus threshold.
    All inputs are declared assumptions. Nothing here authorizes an action.
    """
    models=tuple(models)
    p=_prior(models,prior)
    variables=tuple(observed_variables)
    threshold=exact(threshold)
    if not -1<=threshold<=1 or not {"X","Y"}<=set(variables):
        raise ValueError("Invalid threshold or observed variables")
    cost_budget,harm_budget=map(nonnegative,(cost_budget,harm_budget))
    for m in models:
        m.validate()
        if any(set(m.endogenous_domains.get(v,()))!={0,1} for v in ("X","Y")):
            raise ValueError("Binary X and Y required")
        if any(m.endogenous_domains.get(v)!=models[0].endogenous_domains.get(v) for v in variables):
            raise ValueError("Incompatible observed domains")
    data=_canonical_joint(observed,variables,models[0].endogenous_domains)
    if any(m.distribution(variables)!=data for m in models):
        return {"status":"MODEL_OBSERVATION_MISMATCH","selected":None}
    designs=tuple(designs)
    if len({d.design_id for d in designs})!=len(designs):
        raise ValueError("Duplicate design IDs")
    effects={m.model_id:m.risk_difference("X","Y") for m in models}
    gains={i:e-threshold for i,e in effects.items()}
    baseline=max(F(0),sum(p[i]*gains[i] for i in p))
    baseline_accuracy=max(p.values())
    pairs=list(combinations(p,2))
    relevant=[(i,j) for i,j in pairs if (gains[i]>0)!=(gains[j]>0)]
    results=[]
    for d in designs:
        laws=likelihoods(models,d)
        support=set().union(*(set(law) for law in laws.values()))
        after=F(0)
        accuracy=F(0)
        for row in support:
            joint={i:p[i]*laws[i].get(row,F(0)) for i in p}
            after+=max(F(0),sum(joint[i]*gains[i] for i in p))
            accuracy+=max(joint.values())
        evsi=after-baseline
        pair_tv={(i,j):tv(laws[i],laws[j]) for i,j in pairs}
        reasons=[]
        if d.feasibility!="SYNTHETIC_FEASIBLE":
            reasons.append("FEASIBILITY_NOT_ESTABLISHED")
        if d.harm is None:
            reasons.append("HARM_UNKNOWN")
        elif d.harm>harm_budget:
            reasons.append("HARM_BUDGET_EXCEEDED")
        if d.cost>cost_budget:
            reasons.append("COST_BUDGET_EXCEEDED")
        results.append({"id":d.design_id,"evsi":evsi,"net_evsi":evsi-d.cost,
                        "accuracy_gain":accuracy-baseline_accuracy,
                        "min_pair_tv":min(pair_tv.values()),
                        "min_decision_pair_tv":min((pair_tv[k] for k in relevant),default=None),
                        "cost":d.cost,"harm":d.harm,"eligible":not reasons,"reasons":reasons})
    eligible=[r for r in results if r["eligible"]]
    profitable=[r for r in eligible if r["net_evsi"]>0]
    # Deterministic rule: net decision value first, then worst cross-decision
    # separation, then smaller harm/cost, then stable ID.
    selected=min(profitable,key=lambda r:(-r["net_evsi"],-(r["min_decision_pair_tv"] or 0),
                                          r["harm"],r["cost"],r["id"]),default=None)
    def dominates(a,b):
        av=(a["evsi"],a["min_pair_tv"],-a["cost"],-a["harm"])
        bv=(b["evsi"],b["min_pair_tv"],-b["cost"],-b["harm"])
        return all(x>=y for x,y in zip(av,bv)) and any(x>y for x,y in zip(av,bv))
    pareto=sorted(r["id"] for r in eligible if not any(dominates(q,r) for q in eligible))
    return {"status":"DESIGN_SELECTED_WITHIN_DECLARED_ASSUMPTIONS" if selected else "NO_POSITIVE_NET_DECISION_VALUE",
            "selected":selected["id"] if selected else None,"designs":results,"pareto":pareto,
            "baseline_value":baseline,"candidate_set_completeness":"UNVERIFIED",
            "assumptions_verified":False,"action_authorized":False}
