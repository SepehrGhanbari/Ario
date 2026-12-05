"""Bounded exact sequential experiment design; synthetic, advisory only."""
from fractions import Fraction as F
from itertools import product
from math import prod
from experiment_design import assess, likelihoods, exact, nonnegative


def plan(models, prior, observed_variables, observed, designs, threshold,
         cost_budget, harm_budget, horizon=2):
    """Optimize a finite policy tree with hard pathwise budgets.

    Experiments use fresh units, independent conditional on a fixed model.
    The terminal choice has utility max(0, E[ATE-threshold]). No execution.
    """
    models, designs = tuple(models), tuple(designs)
    observed_variables=tuple(observed_variables)
    if type(horizon) is not int or not 0<=horizon<=2:
        raise ValueError("Horizon must be 0, 1 or 2")
    if not 2<=len(models)<=8 or len(designs)>8:
        raise ValueError("Model/design count exceeds bounded research scope")
    for d in designs:
        if type(d.samples) is not int or not 1<=d.samples<=4 or not d.query:
            raise ValueError("Invalid design sample count or query")
        if any(v not in models[0].endogenous_domains for v in d.query):
            raise ValueError("Unknown query variable")
        if prod(len(models[0].endogenous_domains[v]) for v in d.query)**d.samples>8:
            raise ValueError("Adaptive outcome space exceeds eight states")
    initial=assess(models,prior,observed_variables,observed,designs,
                   threshold,cost_budget,harm_budget)
    if initial["status"]=="MODEL_OBSERVATION_MISMATCH":
        return {"status":"MODEL_SET_REVIEW_REQUIRED","policy":None,
                "action_authorized":False,"assumptions_verified":False,
                "candidate_set_completeness":"UNVERIFIED"}
    ids=tuple(m.model_id for m in models)
    p={i:exact(prior[i]) for i in ids}
    threshold=exact(threshold)
    cb,hb=map(nonnegative,(cost_budget,harm_budget))
    gains={m.model_id:m.risk_difference("X","Y")-threshold for m in models}
    allowed={r["id"] for r in initial["designs"] if r["eligible"]}
    candidates=sorted((d for d in designs if d.design_id in allowed),
                      key=lambda d:d.design_id)
    laws={d.design_id:likelihoods(models,d) for d in candidates}
    outcomes={d.design_id:tuple(sorted(set().union(*(set(l) for l in laws[d.design_id].values())),key=repr))
              for d in candidates}
    # Include impossible but well-formed outcomes, so a mismatch is not
    # confused with an invalid measurement schema.
    domains={d.design_id:tuple(product(tuple(product(*(models[0].endogenous_domains[v]
                           for v in d.query))),repeat=d.samples)) for d in candidates}

    def terminal(weights):
        g=sum((weights[i]*gains[i] for i in ids),F(0))
        return max(F(0),g),("PREFER_INTERVENTION_CONDITIONALLY" if g>0 else
                            "PREFER_NO_INTERVENTION_CONDITIONALLY" if g<0 else "TIED")

    def transitions(weights,d):
        for o in outcomes[d.design_id]:
            joint={i:weights[i]*laws[d.design_id][i].get(o,F(0)) for i in ids}
            prob=sum(joint.values(),F(0))
            if prob:
                yield o,prob,{i:joint[i]/prob for i in ids}

    def solve(weights,c,h,k):
        stop,choice=terminal(weights)
        best={"action":"STOP","terminal_preference":choice,"value":stop,
              "posterior":weights,"remaining_cost":c,"remaining_harm":h,
              "remaining_steps":k,"expected_experiments":F(0),"branches":[]}
        if not k:
            return best
        for d in candidates:
            if d.cost>c or d.harm>h:
                continue
            children=[{"outcome":o,"probability":q,
                       "next":solve(w,c-d.cost,h-d.harm,k-1)}
                      for o,q,w in transitions(weights,d)]
            value=sum((b["probability"]*b["next"]["value"] for b in children),F(0))-d.cost
            # Exact ties favor stopping; among experiments use sorted ID.
            if value>best["value"]:
                best={"action":"EXPERIMENT","design_id":d.design_id,"value":value,
                      "posterior":weights,"remaining_cost":c,"remaining_harm":h,
                      "remaining_steps":k,"branches":children,
                      "valid_outcomes":domains[d.design_id],
                      "expected_experiments":1+sum((b["probability"]*b["next"]["expected_experiments"]
                                                   for b in children),F(0))}
        return best

    def fixed_value(weights,sequence):
        if not sequence:
            return terminal(weights)[0]
        d=sequence[0]
        return sum((q*fixed_value(w,sequence[1:]) for _,q,w in transitions(weights,d)),F(0))-d.cost

    fixed=terminal(p)[0]
    fixed_ids=()
    for k in range(1,horizon+1):
        for seq in product(candidates,repeat=k):
            if sum(d.cost for d in seq)>cb or sum(d.harm for d in seq)>hb:
                continue
            v=fixed_value(p,seq)
            if v>fixed:
                fixed,fixed_ids=v,tuple(d.design_id for d in seq)
    policy=solve(p,cb,hb,horizon)
    return {"status":"BOUNDED_ADAPTIVE_POLICY_COMPUTED","policy":policy,
            "best_fixed_value":fixed,"best_fixed_sequence":fixed_ids,
            "adaptive_gain":policy["value"]-fixed,
            "excluded_designs":{r["id"]:r["reasons"] for r in initial["designs"] if not r["eligible"]},
            "action_authorized":False,"assumptions_verified":False,
            "candidate_set_completeness":"UNVERIFIED"}


def follow(result,history):
    """Replay observations against a freshly computed policy, not a live runner.

    A well-formed result outside positive posterior predictive support requires
    a model/measurement review. Never reset the prior or invent a new model.
    """
    if result["policy"] is None:
        return {"status":"MODEL_SET_REVIEW_REQUIRED","posterior":None,"action_authorized":False}
    node=result["policy"]
    for design_id,outcome in history:
        if node["action"]!="EXPERIMENT" or node["design_id"]!=design_id:
            raise ValueError("Observation does not match the selected policy step")
        if outcome not in node["valid_outcomes"]:
            raise ValueError("Observation outside declared measurement domain")
        matches=[b for b in node["branches"] if b["outcome"]==outcome]
        if not matches:
            return {"status":"MODEL_SET_REVIEW_REQUIRED","posterior":None,
                    "failed_design":design_id,"observed_outcome":outcome,
                    "reason":"ZERO_POSTERIOR_PREDICTIVE_MASS",
                    "next_task":"REVIEW_MEASUREMENT_AND_GENERATE_TESTABLE_RIVAL_HYPOTHESES",
                    "action_authorized":False}
        node=matches[0]["next"]
    return {"status":"POLICY_STEP","node":node,"action_authorized":False}
