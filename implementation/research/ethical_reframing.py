"""Diagnose a missing mitigation capability in a bounded declared option model."""
from dataclasses import asdict, replace
from research import ethical_option_synthesis as synthesis
from research import principle_conflict as conflict
from research import action_omission_review as paired
from research import recurrence_prevention as prevention

PROFILE = "ARIO-ETHICAL-REFRAMING-0.1"
ABSENT = "ABSENT"
PRESENT = "HYPOTHETICAL_PRESENT"


def _zero_rows(rows, ref):
    return tuple(conflict.Outcome(*conflict._key(r), paired.Harm(0,0,(ref,)))
                 for r in rows)


def assess(principles, *, scope, features, decision_ref, horizon_ref,
           primary_options, primary_assignments, model, coverage_complete=False):
    """Find conditional capability hypotheses, not empirical tool designs.

    Reuse the original synthesis; derive a gap vector against the best
    original lower bounds. A new factor gates an existing declared interaction
    penalty. Its idealized mitigation and zero added harm are assumptions to
    falsify, and feasibility/permission stay unknown.
    """
    parent=synthesis.synthesize(principles,scope=scope,features=features,
        decision_ref=decision_ref,horizon_ref=horizon_ref,primary_options=primary_options,
        primary_assignments=primary_assignments,model=model,coverage_complete=coverage_complete)
    r={"profile":PROFILE,"parent":parent,"parent_record_sha256":parent["record_sha256"],
       "status":"UNKNOWN","gaps":[],"capability_hypotheses":[],"unresolved":[],
       "next_review":"REVIEW_MODEL_INPUTS","model_validity":"NOT_ESTABLISHED",
       "actual_capability_exists":"NOT_ESTABLISHED","causal_effect":"NOT_ESTABLISHED",
       "action_authorization":"NONE","runtime_rule_installed":False,"historical_mutation":"NONE"}

    def finish():
        r["unresolved"]=sorted(set(r["unresolved"]))
        r["record_sha256"]=prevention._digest(r)
        return r

    if parent["status"]=="MODEL_DERIVED_THIRD_WAY":
        r["status"]="EXISTING_MODEL_HAS_CANDIDATE"
        r["next_review"]="TEST_EXISTING_CANDIDATE"
        return finish()
    if parent["status"]!="NO_COMPATIBLE_OPTION_FOUND":
        r["unresolved"].append("NO_VALID_FAILED_SYNTHESIS")
        return finish()
    if not coverage_complete or not model.coverage_complete:
        r["unresolved"].append("COVERAGE_INCOMPLETE")
        return finish()
    if any(o.feasible!="YES" or o.permitted!="YES" for o in primary_options):
        r["unresolved"].append("PRIMARY_CONTEXT_NOT_ESTABLISHED")
        return finish()
    a,b=primary_options
    am,bm=conflict._map(a),conflict._map(b)
    keys=set(am)
    if keys!=set(bm) or any(am[k] is None or bm[k] is None for k in keys):
        r["unresolved"].append("PRIMARY_BOUNDS_INCOMPLETE")
        return finish()
    targets={k:min(am[k].lower,bm[k].lower) for k in keys}
    domains=synthesis._validate(model)
    if domains is None:
        r["unresolved"].append("INVALID_MODEL")
        return finish()

    for g in parent["generated"]:
        assignment=g["assignment"]
        original=synthesis._construct(model,domains,assignment,g["option_id"])
        om=conflict._map(original)
        if set(om)!=keys:
            r["unresolved"].append("GENERATED_DIMENSION_MISMATCH")
            continue
        deficits={k:max(0,om[k].upper-targets[k]) for k in keys}
        gap={"assignment":assignment,"option_id":g["option_id"],
             "challenged_assumptions":g["challenged_assumptions"],
             "required_upper_bound_reductions":[{"interest":list(k),"minimum_reduction":deficits[k]}
                                                for k in sorted(keys)],
             "declared_feasible":original.feasible,"declared_permitted":original.permitted}
        r["gaps"].append(gap)
        if not any(deficits.values()) or original.feasible!="YES" or original.permitted!="YES":
            continue
        for i,interaction in enumerate(model.interactions):
            if not synthesis._matches(interaction.when,assignment):
                continue
            penalty=conflict._map(conflict.Option("penalty",interaction.effects,
                                                  "UNKNOWN","UNKNOWN",("declared",)))
            if not all(penalty[k].upper>=deficits[k] for k in keys):
                continue
            # Do not remove existing constraints or alter existing effects.
            # Add a binary capability factor that gates only this interaction.
            # Its absent branch exactly preserves the original model.
            factor_ref="mitigation:"+prevention._digest([model.basis_ref,sorted(interaction.when)])
            if factor_ref in domains:
                r["unresolved"].append("CAPABILITY_FACTOR_NAME_COLLISION")
                continue
            zero=_zero_rows(model.baseline,"idealized-zero-added-harm:"+factor_ref)
            factor=synthesis.Factor(factor_ref,(
                synthesis.Choice(ABSENT,zero,"YES","YES"),
                synthesis.Choice(PRESENT,zero,"UNKNOWN","UNKNOWN")))
            gated=replace(interaction,when=interaction.when+((factor_ref,ABSENT),))
            extended=replace(model,factors=model.factors+(factor,),
                             interactions=model.interactions[:i]+(gated,)+model.interactions[i+1:])
            expanded_domains=synthesis._validate(extended)
            if expanded_domains is None:
                r["unresolved"].append("EXPANSION_OUTSIDE_BOUNDED_GRAMMAR")
                continue
            original_assignments=tuple(dict(p,**{factor_ref:ABSENT}) for p in primary_assignments)
            try:
                # Verify the absent branch for EVERY original assignment,
                # including rejected hard-constraint assignments: the new
                # factor cannot silently change the old model.
                from itertools import product
                names=sorted(domains)
                preserved=True
                for vals in product(*(sorted(domains[k]) for k in names)):
                    old=dict(zip(names,vals))
                    x=synthesis._construct(model,domains,old,"old")
                    y=synthesis._construct(extended,expanded_domains,dict(old,**{factor_ref:ABSENT}),"old")
                    if (synthesis._bounds(x)!=synthesis._bounds(y)
                            or x.feasible!=y.feasible or x.permitted!=y.permitted):
                        preserved=False
                        break
                if not preserved:
                    r["unresolved"].append("ABSENT_BRANCH_CHANGED_ORIGINAL_MODEL")
                    continue
                proposed=dict(assignment,**{factor_ref:PRESENT})
                if any(c.kind=="HARD" and synthesis._matches(c.forbidden,proposed)
                       for c in extended.constraints):
                    continue
                predicted=synthesis._construct(extended,expanded_domains,proposed,
                                             "hypothesis:"+prevention._digest(proposed))
            except ValueError:
                r["unresolved"].append("EXPANDED_MODEL_UNREPRESENTABLE")
                continue
            pm=conflict._map(predicted)
            if not (conflict._dominates(predicted,a,keys) and conflict._dominates(predicted,b,keys)):
                continue
            # The remaining headroom bounds added harm under the idealized
            # model. Zero headroom is a measurable challenge, not permission.
            budgets=[{"interest":list(k),"maximum_added_upper_harm":targets[k]-pm[k].upper}
                     for k in sorted(keys)]
            r["capability_hypotheses"].append({
                "hypothesis_id":predicted.option_id,"factor":asdict(factor),
                "target_interaction":asdict(interaction),"extended_model":asdict(extended),
                "primary_assignments":[dict(sorted(x.items())) for x in original_assignments],
                "candidate_assignment":dict(sorted(proposed.items())),
                "challenged_assumptions":g["challenged_assumptions"],
                "conditional_option":asdict(predicted),
                "conditional_comparisons":[conflict._pair(predicted,o,decision_ref,horizon_ref,True)
                                           for o in primary_options],
                "absent_branch_preserved":True,"added_harm_budgets":budgets,
                "required_test":{"compare_assignments":[dict(assignment,**{factor_ref:ABSENT}),proposed],
                    "measure_all_interests":[list(k) for k in sorted(keys)],
                    "reject_if_any_upper_bound_exceeds_target":True,
                    "also_test_new_collateral_dimensions":True,
                    "feasibility_and_permission":"REQUIRE_SEPARATE_EVIDENCE"},
                "disposition":"IDEALIZED_MITIGATION_HYPOTHESIS_ONLY"})
    r["status"]="MISSING_CAPABILITY_HYPOTHESES" if r["capability_hypotheses"] else "NO_BOUNDED_REFRAMING_FOUND"
    r["next_review"]=("TEST_CAPABILITY_AND_SIDE_EFFECT_BUDGETS" if r["capability_hypotheses"]
                       else "INVESTIGATE_OTHER_MODEL_FACTORS_OR_MEASUREMENTS")
    return finish()
