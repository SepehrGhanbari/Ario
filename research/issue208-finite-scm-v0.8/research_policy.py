"""Public-information policy for exact population interventions."""
from fractions import Fraction as F
from hypothesis import Evidence, revise, rank_tests, validate_holdout
from scm_extensions import binary_ate_bounds
from sensitivity import selection_bounds, decision
from causal_scm import assess_effect_identifiability
from experiment_design import Design

THRESHOLD=F(3,8)
COST_BUDGET=F(3,32)
HARM_BUDGET=2
MENU=(Design("x0",("Y",),(("X",0),),cost=F(1,32),harm=F(1),feasibility="SYNTHETIC_FEASIBLE"),
      Design("x1",("Y",),(("X",1),),cost=F(1,16),harm=F(1),feasibility="SYNTHETIC_FEASIBLE"),
      Design("blocked",("Y",),(("X",0),),harm=F(3),feasibility="SYNTHETIC_FEASIBLE"),
      Design("unknown",("Y",),(("X",1),),feasibility="UNKNOWN"))
BY_ID={d.design_id:d for d in MENU}


def interval(evidence):
    """Consistency-only outer interval, not an envelope of generated models."""
    base=binary_ate_bounds(evidence[0].population,("X","Y"))
    stress=selection_bounds(evidence[0].population,F(1))
    assert (stress["lower"],stress["upper"])==(base["lower"],base["upper"])
    means=[base["mean_y0_bounds"],base["mean_y1_bounds"]]
    seen={}
    for e in evidence[1:]:
        if e.query!=("Y",) or e.intervention not in ((("X",0),),(("X",1),)):
            raise ValueError("Unsupported population query")
        x=e.intervention[0][1]
        p=e.population.get((1,),F(0))
        if not means[x][0]<=p<=means[x][1] or (x in seen and seen[x]!=p):
            raise ValueError("Inconsistent population evidence")
        seen[x]=p
        means[x]=(p,p)
    return means[1][0]-means[0][1],means[1][1]-means[0][0]


def preference(bounds):
    s=decision(*bounds,THRESHOLD)
    return {"ROBUST_ABOVE_THRESHOLD_WITHIN_ASSUMPTIONS":"ACT",
            "ROBUST_BELOW_THRESHOLD_WITHIN_ASSUMPTIONS":"NO_ACT",
            "THRESHOLD_NOT_ROBUST":"UNRESOLVED"}[s]


def public_step(seeds,evidence,cost_left,harm_left,previous=None):
    """No world, truth index, seed of world generator or oracle passed here."""
    evidence=tuple(evidence)
    bounds=interval(evidence)
    fit=revise(seeds,evidence)
    holdout_rejected=0
    if previous is not None and previous["survivors"]:
        holdout_rejected=sum(bool(v) for v in validate_holdout(previous,evidence[-1:]).values())
    candidates=[r["model"] for r in fit["survivors"]]
    effects=sorted({m.risk_difference("X","Y") for m in candidates})
    # Explicitly never use agreement within a restricted model class to
    # override the consistency-only decision envelope.
    pref=preference(bounds)
    used={e.intervention for e in evidence[1:]}
    available=[d for d in MENU if d.intervention not in used and
               d.feasibility=="SYNTHETIC_FEASIBLE" and d.harm is not None and
               d.harm<=harm_left and d.cost<=cost_left]
    rank=rank_tests(fit,available,evidence,cost_left,harm_left)
    selected=None
    source="STOP"
    if pref=="UNRESOLVED" and available and bounds[0]!=bounds[1]:
        if rank["selected"] is not None:
            selected=rank["selected"]
            source="RIVAL_DISCRIMINATION"
        else:
            # Even agreement or failure of the restricted grammar is not
            # enough to stop when an affordable direct estimand query exists.
            selected=min(available,key=lambda d:(d.cost,d.harm,d.design_id)).design_id
            source="DIRECT_ESTIMAND_FALLBACK"
    return {"bounds":bounds,"preference":pref,"selected":selected,"selection_source":source,
            "fit":fit,"candidate_effects":effects,"holdout_rejected":holdout_rejected,
            "action_authorized":False}


def initial_check(seeds,evidence):
    return assess_effect_identifiability(seeds,("X","Y"),evidence.population,"X","Y").status
