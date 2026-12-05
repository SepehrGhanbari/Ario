"""Generate a research question and execute matched temporal perturbations.

The experiment changes a simulated trace, not the world. The old
representation and both marginal value distributions must remain fixed.
"""
from dataclasses import asdict, replace
from itertools import combinations
from research import ethical_joint_representation as joint
from research import ethical_reciprocal_trace_critique as critique
from research import recurrence_prevention as prevention

PROFILE = "ARIO-REPRESENTATION_ENABLED_INQUIRY-0.1"
MAX_CONTRASTS = 4096


def _seal(r):
    return dict(r, record_sha256=prevention._digest(r))


def _high_sets(t):
    # Predeclared, exact rational threshold: at least 3/4 of the
    # positive excursion from baseline to maximum. No cross-unit sum.
    result = []
    for col in zip(*t.states):
        base, peak = col[0], max(col)
        result.append({i for i,v in enumerate(col)
                       if peak>base and 4*(v-base)>=3*(peak-base)})
    return result


def _readout(t):
    a,b = _high_sets(t)
    return {"high_sample_counts":[len(a),len(b)],
            "simultaneous_high_samples":len(a&b),
            "coincident_peak":joint._relation(t,"COINCIDENT_PEAK")}


def _perturb(t,a,b):
    states=[list(s) for s in t.states]
    states[a][1],states[b][1]=states[b][1],states[a][1]
    return replace(t,states=tuple(tuple(s) for s in states))


def _experiment(rows):
    contrasts=[]
    controls=[]
    for t in rows:
        initial=_readout(t)
        controls.append({"case_id":t.case_id,"sham_unchanged":_readout(_perturb(t,1,1))==initial})
        for a,b in combinations(range(1,len(t.states)-1),2):
            changed=_perturb(t,a,b)
            if joint._old(changed)!=joint._old(t):
                continue
            after=_readout(changed)
            if initial["high_sample_counts"]!=after["high_sample_counts"]:
                raise ValueError("MARGINAL_CONTROL_FAILED")
            if initial["coincident_peak"]==after["coincident_peak"]:
                continue
            aligned,unaligned=(initial,after) if initial["coincident_peak"] else (after,initial)
            effect=aligned["simultaneous_high_samples"]-unaligned["simultaneous_high_samples"]
            contrasts.append({"case_id":t.case_id,"swap":[a,b],
                 "original":list(t.states),"perturbed":list(changed.states),
                 "old_representation_preserved":True,
                 "aligned":aligned,"unaligned":unaligned,
                 "alignment_effect_samples":effect,
                 "unique_high_sample_each":aligned["high_sample_counts"]==[1,1]})
            if len(contrasts)>MAX_CONTRASTS:
                raise ValueError("CONTRAST_LIMIT")
    return contrasts,controls


def _predictions(rows):
    # Rival laws are fixed before holdout; a law can be contradicted,
    # but finite support never establishes a universal rule.
    results={}
    for law in ("ALWAYS_INCREASES","NO_EFFECT","UNIQUE_HIGH_IMPLIES_INCREASE"):
        applicable=[x for x in rows if law!="UNIQUE_HIGH_IMPLIES_INCREASE"
                    or x["unique_high_sample_each"]]
        contradicted=[{"case_id":x["case_id"],"swap":x["swap"]} for x in applicable
            if not (x["alignment_effect_samples"]==0 if law=="NO_EFFECT"
                    else x["alignment_effect_samples"]>0)]
        results[law]={"applicable":len(applicable),
                      "counterexamples":contradicted,
                      "status":"REFUTED_ON_DECLARED_CONTRASTS" if contradicted else
                       "NOT_REFUTED_ON_DECLARED_CONTRASTS" if applicable else "UNKNOWN"}
    return results


def _read(rows,parent_args,proposal,parent_holdout,examples,joint_holdout,extra=()):
    prior=tuple(parent_args[-2])+tuple(parent_holdout)+tuple(e.trace for e in examples+joint_holdout)+tuple(extra)
    refs=list(proposal["reserved_source_refs"])+[c.reason_ref for c in parent_args[-1]]
    refs.extend(e.reference_ref for e in examples+joint_holdout)
    return critique._read(rows,2,blocked_ids=[t.case_id for t in prior],
        blocked_refs=refs+[t.source_ref for t in prior],
        blocked_signatures=list(proposal["reserved_source_signatures"])+
        [critique._signature(t.states) for t in prior])


def discover(parent_args,parent_kw,proposal,parent_holdout,examples,design,joint_holdout,
             discovery,*,expected_parent_sha256,expected_joint_sha256):
    r={"profile":PROFILE,"status":"UNKNOWN","parent_sha256":expected_joint_sha256,
       "question":None,"discovery":[],"contrasts":[],"sham_controls":[],"unresolved":[],
       "causal_status":"SIMULATED_TRANSFORMATION_ONLY","action_authorization":"NONE",
       "runtime_rule_installed":False}
    try:
        previous=joint.evaluate(parent_args,parent_kw,proposal,parent_holdout,examples,design,joint_holdout,
                  expected_parent_sha256=expected_parent_sha256,
                  expected_design_sha256=design["record_sha256"])
        supported={x["candidate_id"] for x in previous["results"] if x["status"]=="BOUNDED_REPRESENTATION_GAIN"}
        if (previous["record_sha256"]!=expected_joint_sha256
                or previous["status"]!="SHARED_REPRESENTATION_SUPPORTED"
                or not any(x["candidate_id"] in supported and x["relation"]=="COINCIDENT_PEAK"
                           and not x["invert"] for x in design["candidates"])):
            raise ValueError("COINCIDENCE_REPRESENTATION_NOT_ESTABLISHED")
        rows=_read(discovery,parent_args,proposal,parent_holdout,examples,joint_holdout)
        contrasts,controls=_experiment(rows)
    except (ValueError,TypeError,AttributeError,KeyError,IndexError) as e:
        r["unresolved"].append(str(e))
        return _seal(r)
    r["discovery"]=[asdict(t) for t in rows]
    r["contrasts"],r["sham_controls"]=contrasts,controls
    if not contrasts:
        r["status"]="NO_MATCHED_TEMPORAL_PERTURBATION"
        return _seal(r)
    q={"question":"When does aligning peaks change the number of simultaneous high-exposure samples?",
       "representation":"COINCIDENT_PEAK",
       "readout":"COUNT_INTERSECTION_OF_HIGH_SAMPLE_SETS",
       "threshold_fraction":[3,4],"intervention":"SWAP_TWO_INTERIOR_SAMPLES_OF_SECOND_COORDINATE",
       "controls":["IDENTITY_SHAM","EXACT_OLD_SIGNATURE","UNCHANGED_MARGINAL_HIGH_COUNTS"],
       "rivals":list(_predictions(contrasts)),
       "scope":"DECLARED_SIMULATED_SAMPLE_INDEX_NOT_PHYSICAL_DURATION"}
    q["question_id"]=prevention._digest(q)
    r["question"]=q
    r["discovery_rivals"]=_predictions(contrasts)
    r["status"]="REPRESENTATION_ENABLED_QUESTION_PROPOSED"
    return _seal(r)


def replicate(parent_args,parent_kw,proposal,parent_holdout,examples,design,joint_holdout,
              discovery,question_plan,holdout,*,expected_parent_sha256,expected_joint_sha256,
              expected_question_sha256):
    r={"profile":PROFILE,"status":"UNKNOWN","question_sha256":expected_question_sha256,
       "contrasts":[],"sham_controls":[],"unresolved":[],
       "causal_status":"SIMULATED_TRANSFORMATION_ONLY","action_authorization":"NONE",
       "runtime_rule_installed":False}
    replay=discover(parent_args,parent_kw,proposal,parent_holdout,examples,design,joint_holdout,
                    discovery,expected_parent_sha256=expected_parent_sha256,
                    expected_joint_sha256=expected_joint_sha256)
    if (replay!=question_plan or replay["record_sha256"]!=expected_question_sha256
            or replay["status"]!="REPRESENTATION_ENABLED_QUESTION_PROPOSED"):
        r["unresolved"].append("QUESTION_REPLAY_NOT_ESTABLISHED")
        return _seal(r)
    try:
        rows=_read(holdout,parent_args,proposal,parent_holdout,examples,joint_holdout,discovery)
        contrasts,controls=_experiment(rows)
        # Prevent cross-split reuse of transformed traces, not only originals.
        old={critique._signature(t.states) for t in discovery}
        old.update(critique._signature(tuple(tuple(s) for s in x["perturbed"]))
                   for x in replay["contrasts"])
        new={critique._signature(t.states) for t in rows}
        new.update(critique._signature(tuple(tuple(s) for s in x["perturbed"]))
                   for x in contrasts)
        if old&new:
            raise ValueError("REUSED_COUNTERFACTUAL_TRACE")
    except (ValueError,TypeError,AttributeError,KeyError) as e:
        r["unresolved"].append(str(e))
        return _seal(r)
    r["holdout"]=[asdict(t) for t in rows]
    r["contrasts"],r["sham_controls"]=contrasts,controls
    r["rivals"]=_predictions(contrasts)
    positive={x["case_id"] for x in contrasts if x["alignment_effect_samples"]>0}
    zero={x["case_id"] for x in contrasts if x["alignment_effect_samples"]==0}
    r["positive_case_ids"],r["zero_effect_case_ids"]=sorted(positive),sorted(zero)
    r["status"]=("CONDITIONAL_DISTINCTION_REPRODUCED" if
         any(a!=b for a in positive for b in zero) and all(x["sham_unchanged"] for x in controls)
         else "NO_REPLICATED_CONDITIONAL_DISTINCTION")
    return _seal(r)
