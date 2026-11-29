"""Exact population sensitivity bounds; research only, no action authority."""
from fractions import Fraction as F
from itertools import product
from collections import defaultdict
from scm_extensions import _canonical_joint


def exact(value):
    if type(value) not in (int, F):
        raise TypeError("Expected exact int or Fraction")
    return F(value)


def unit(value):
    value = exact(value)
    if not 0 <= value <= 1:
        raise ValueError("Sensitivity budget must be in [0,1]")
    return value


def decision(lower, upper, threshold):
    lower, upper, threshold = map(exact, (lower, upper, threshold))
    if not -1 <= lower <= upper <= 1 or not -1 <= threshold <= 1:
        raise ValueError("Invalid risk difference or threshold")
    if lower > threshold:
        return "ROBUST_ABOVE_THRESHOLD_WITHIN_ASSUMPTIONS"
    if upper < threshold:
        return "ROBUST_BELOW_THRESHOLD_WITHIN_ASSUMPTIONS"
    return "THRESHOLD_NOT_ROBUST"


def _binary_law(observed):
    return _canonical_joint(observed, ("X", "Y"), {"X": (0, 1), "Y": (0, 1)})


def selection_bounds(observed, delta):
    """Sharp ATE bounds given consistency and |E[Y(t)|X=1]-E[Y(t)|X=0]| <= delta.

    The budget applies separately to t=0,1. No finite-sample claim.
    Endpoint witnesses are laws over (X,Y(0),Y(1)).
    """
    delta = unit(delta)
    d = _binary_law(observed)
    p = {x: sum((d.get((x,y), F(0)) for y in (0,1)), F(0)) for x in (0,1)}
    if not all(p.values()):
        return {"status": "POSITIVITY_VIOLATION"}
    r = {x:d.get((x,1),F(0))/p[x] for x in (0,1)}
    missing = {x:(max(F(0),r[1-x]-delta),min(F(1),r[1-x]+delta)) for x in (0,1)}
    def witness(low):
        out = {}
        for x,y0,y1 in product((0,1),repeat=3):
            factual, other = (y0,y1) if x==0 else (y1,y0)
            # Lower ATE uses smaller Y(1) among untreated and larger Y(0)
            # among treated. Couple missing and factual outcomes independently.
            q = missing[x][int(bool(x)==low)]
            w = d.get((x,factual),F(0)) * (q if other else 1-q)
            if w:
                out[x,y0,y1] = w
        return out
    def ate(w):
        return sum((p*(y1-y0) for (_,y0,y1),p in w.items()),F(0))
    lo,hi=witness(True),witness(False)
    return {"status":"SHARP_BOUNDS_UNDER_DECLARED_SELECTION_BUDGET",
            "delta":delta,"lower":ate(lo),"upper":ate(hi),
            "observed_risk_difference":r[1]-r[0],
            "lower_witness":lo,"upper_witness":hi,
            "assumptions_verified":False}


def selection_tipping_budget(observed, threshold):
    """First delta at which strict preference (above or below) is lost.

    Interpolate the exact piecewise-linear bound across all saturation knots.
    """
    threshold = exact(threshold)
    initial = selection_bounds(observed,0)
    if initial["status"]=="POSITIVITY_VIOLATION":
        return {"status":"POSITIVITY_VIOLATION"}
    preference=decision(initial["lower"],initial["upper"],threshold)
    if preference=="THRESHOLD_NOT_ROBUST":
        return {"status":"ALREADY_NOT_ROBUST","delta":F(0)}
    d=_binary_law(observed)
    r=[d.get((x,1),F(0))/sum((d.get((x,y),F(0)) for y in (0,1)),F(0)) for x in (0,1)]
    knots=sorted(set([F(0),F(1),r[1],1-r[0],1-r[1],r[0]]))
    key="lower" if preference.startswith("ROBUST_ABOVE") else "upper"
    for a,b in zip(knots,knots[1:]):
        va,vb=(selection_bounds(observed,t)[key] for t in (a,b))
        if min(va,vb)<=threshold<=max(va,vb):
            if va==vb:
                return {"status":"TIPPING_BUDGET_FOUND","delta":a}
            return {"status":"TIPPING_BUDGET_FOUND",
                    "delta":a+(b-a)*(threshold-va)/(vb-va)}
    return {"status":"NO_TIPPING_WITHIN_UNIT_BUDGET","delta":None}


def mixture_bounds(nominal, alternatives, observed, variables, epsilon,
                   treatment="X", outcome="Y"):
    """ATE envelope over declared observationally equivalent binary SCMs.

    Alternative total latent-class mixture weight is at most epsilon.
    No weight is estimated from observations or interpreted as confidence.
    """
    epsilon=unit(epsilon)
    variables=tuple(variables)
    alternatives=tuple(alternatives)
    models=(nominal,)+alternatives
    if not alternatives:
        raise ValueError("At least one alternative model required")
    if len({m.model_id for m in models})!=len(models):
        raise ValueError("Duplicate model IDs")
    if treatment==outcome or not {treatment,outcome}<=set(variables):
        raise ValueError("Distinct observed treatment/outcome required")
    for m in models:
        m.validate()
        for v in (treatment,outcome):
            if set(m.endogenous_domains.get(v,()))!={0,1}:
                raise ValueError("Binary treatment/outcome required")
        if any(m.endogenous_domains.get(v)!=nominal.endogenous_domains.get(v) for v in variables):
            raise ValueError("Incompatible observed domains")
    d=_canonical_joint(observed,variables,nominal.endogenous_domains)
    if any(m.distribution(variables)!=d for m in models):
        return {"status":"MODEL_OBSERVATION_MISMATCH","candidate_set_completeness":"UNVERIFIED"}
    e={m.model_id:m.risk_difference(treatment,outcome) for m in models}
    a=e[nominal.model_id]
    endpoints=[a]+[(1-epsilon)*a+epsilon*e[m.model_id] for m in alternatives]
    return {"status":"BOUNDS_WITHIN_DECLARED_MIXTURE_CLASS",
            "epsilon":epsilon,"lower":min(endpoints),"upper":max(endpoints),
            "effects_by_model":e,"candidate_set_completeness":"UNVERIFIED",
            "assumptions_verified":False}


def mixture_tipping_budget(nominal, alternatives, observed, variables, threshold):
    threshold=exact(threshold)
    alternatives=tuple(alternatives)
    a=mixture_bounds(nominal,alternatives,observed,variables,0)
    b=mixture_bounds(nominal,alternatives,observed,variables,1)
    if a["status"]=="MODEL_OBSERVATION_MISMATCH":
        return a
    preference=decision(a["lower"],a["upper"],threshold)
    if preference=="THRESHOLD_NOT_ROBUST":
        return {"status":"ALREADY_NOT_ROBUST","epsilon":F(0)}
    key="lower" if preference.startswith("ROBUST_ABOVE") else "upper"
    va,vb=a[key],b[key]
    if min(va,vb)<=threshold<=max(va,vb):
        return {"status":"TIPPING_BUDGET_FOUND","epsilon":(threshold-va)/(vb-va)}
    return {"status":"NO_TIPPING_WITHIN_UNIT_BUDGET","epsilon":None}
