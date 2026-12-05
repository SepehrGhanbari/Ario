"""Multi-question executable probes over a replayed representation inquiry.

Infer candidate change relationships in a finite sample-count grammar.
A shared mathematical representation is not an identified common cause.
"""
from dataclasses import asdict
from research import ethical_representation_inquiry as inquiry
from research import ethical_reciprocal_trace_critique as critique
from research import ethical_joint_representation as joint
from research import recurrence_prevention as prevention

PROFILE = "ARIO-QUESTION-KINSHIP-PROBE-0.1"
READOUTS = ("UNION_HIGH", "EXCLUSIVE_HIGH", "LATE_OVERLAP")
SLOPES = (-2, -1, 0, 1, 2)


def _seal(r):
    return dict(r, record_sha256=prevention._digest(r))


def _trace_signature(states):
    return critique._signature(tuple(tuple(s) for s in states))


def _signatures(rows, contrasts):
    return {_trace_signature(t.states) for t in rows} | {
        _trace_signature(x[k]) for x in contrasts for k in ("original","perturbed")}


def _readouts(t):
    a,b=inquiry._high_sets(t)
    overlap=a&b
    return {"OVERLAP":len(overlap), "UNION_HIGH":len(a|b),
            "EXCLUSIVE_HIGH":len(a^b),
            "LATE_OVERLAP":sum(i>=len(t.states)//2 for i in overlap)}


def _measure(rows):
    # Reuse the exact matched intervention generator and its sham controls.
    contrasts,controls=inquiry._experiment(rows)
    by={t.case_id:t for t in rows}
    results=[]
    for x in contrasts:
        t=by[x["case_id"]]
        u=inquiry._perturb(t,*x["swap"])
        before,after=_readouts(t),_readouts(u)
        direction=1 if joint._relation(u,"COINCIDENT_PEAK") else -1
        delta={k:direction*(after[k]-before[k]) for k in before}
        if delta["OVERLAP"]!=x["alignment_effect_samples"]:
            raise ValueError("PARENT_READOUT_DISAGREES")
        results.append({"case_id":t.case_id,"swap":x["swap"],
                        "before":before,"after":after,"delta":delta,
                        "old_representation_preserved":x["old_representation_preserved"],
                        "orientation":"ALIGNED_MINUS_UNALIGNED"})
    return results,contrasts,controls


def _prior(args,kw,question_plan,prior_holdout,expected):
    r=inquiry.replicate(*args,question_plan,prior_holdout,
                        expected_question_sha256=question_plan["record_sha256"],**kw)
    if r["record_sha256"]!=expected or r["status"]!="CONDITIONAL_DISTINCTION_REPRODUCED":
        raise ValueError("PARENT_INQUIRY_REPLAY_NOT_ESTABLISHED")
    return r


def _fresh(args,prior_holdout,rows,extra=()):
    parent_args,_,proposal,parent_holdout,examples,_,joint_holdout,discovery=args
    return inquiry._read(rows,parent_args,proposal,parent_holdout,examples,joint_holdout,
                         tuple(discovery)+tuple(prior_holdout)+tuple(extra))


def _blocked(args,question_plan,prior_holdout,report):
    parent_args,_,proposal,parent_holdout,examples,_,joint_holdout,discovery=args
    old=tuple(parent_args[-2])+tuple(parent_holdout)+tuple(e.trace for e in examples+joint_holdout)
    return (set(proposal["reserved_source_signatures"])|_signatures(old,[])|
            _signatures(discovery,question_plan["contrasts"])|
            _signatures(prior_holdout,report["contrasts"]))


def discover(args,kw,question_plan,prior_holdout,rows,*,expected_parent_sha256):
    r={"profile":PROFILE,"status":"UNKNOWN","parent_sha256":expected_parent_sha256,
       "questions":[],"measurements":[],"candidates":[],"unresolved":[],
       "root_cause":"NOT_IDENTIFIED","action_authorization":"NONE",
       "runtime_rule_installed":False}
    try:
        prior=_prior(args,kw,question_plan,prior_holdout,expected_parent_sha256)
        fresh=_fresh(args,prior_holdout,rows)
        measurements,contrasts,controls=_measure(fresh)
        if _signatures(fresh,contrasts)&_blocked(args,question_plan,prior_holdout,prior):
            raise ValueError("PRIOR_TRACE_OR_TRANSFORMATION_REUSED")
    except (ValueError,TypeError,KeyError,AttributeError,IndexError) as e:
        r["unresolved"].append(str(e) or "INVALID_INPUT")
        return _seal(r)
    r["discovery"]=[asdict(t) for t in fresh]
    r["measurements"],r["contrasts"],r["sham_controls"]=measurements,contrasts,controls
    if (not all(c["sham_unchanged"] for c in controls)
            or not any(x["delta"]["OVERLAP"] for x in measurements)
            or len({x["case_id"] for x in measurements})<2):
        r["status"]="INSUFFICIENT_INFORMATIVE_CONTRAST"
        return _seal(r)
    for name in READOUTS:
        question={"readout":name,"question":"How does peak alignment change "+name.lower()+"?",
                  "shared_probe":"MATCHED_INTERIOR_SWAP",
                  "rivals":["SHARED_FIXED_MULTIPLIER","NO_EFFECT","UNMODELED_RELATION"]}
        r["questions"].append(question)
        matches=[m for m in SLOPES if all(
            x["delta"][name]==m*x["delta"]["OVERLAP"] for x in measurements)]
        for m in matches:
            spec={"readout":name,"predictor":"OVERLAP","multiplier":m,
                  "kind":"NULL_RIVAL" if m==0 else "SHARED_CHANGE_LAW_HYPOTHESIS",
                  "discovery_case_ids":sorted({x["case_id"] for x in measurements}),
                  "parent_sha256":expected_parent_sha256}
            spec["candidate_id"]=prevention._digest(spec)
            r["candidates"].append(spec)
    r["status"]="SHARED_PROBE_HYPOTHESES" if r["candidates"] else "NO_LAW_IN_GRAMMAR"
    return _seal(r)


def evaluate(args,kw,question_plan,prior_holdout,discovery,design,holdout,*,
             expected_parent_sha256,expected_design_sha256):
    r={"profile":PROFILE,"status":"UNKNOWN","design_sha256":expected_design_sha256,
       "results":[],"supported_links":[],"unresolved":[],
       "root_cause":"NOT_IDENTIFIED","cross_domain_transfer":"NOT_TESTED",
       "action_authorization":"NONE","runtime_rule_installed":False}
    replay=discover(args,kw,question_plan,prior_holdout,discovery,
                     expected_parent_sha256=expected_parent_sha256)
    if (replay!=design or replay["record_sha256"]!=expected_design_sha256
            or replay["status"]!="SHARED_PROBE_HYPOTHESES"):
        r["unresolved"].append("DESIGN_REPLAY_NOT_ESTABLISHED")
        return _seal(r)
    try:
        prior=_prior(args,kw,question_plan,prior_holdout,expected_parent_sha256)
        fresh=_fresh(args,prior_holdout,holdout,discovery)
        measurements,contrasts,controls=_measure(fresh)
        blocked=_blocked(args,question_plan,prior_holdout,prior)|_signatures(discovery,replay["contrasts"])
        if _signatures(fresh,contrasts)&blocked:
            raise ValueError("REUSED_TRACE_OR_TRANSFORMATION")
    except (ValueError,TypeError,AttributeError,KeyError,IndexError) as e:
        r["unresolved"].append(str(e) or "INVALID_INPUT")
        return _seal(r)
    r["holdout"]=[asdict(t) for t in fresh]
    r["measurements"],r["contrasts"],r["sham_controls"]=measurements,contrasts,controls
    informative=(any(x["delta"]["OVERLAP"] for x in measurements)
                 and any(not x["delta"]["OVERLAP"] for x in measurements)
                 and len({x["case_id"] for x in measurements})>=2
                 and all(c["sham_unchanged"] for c in controls))
    for spec in replay["candidates"]:
        predictions=[{"case_id":x["case_id"],"swap":x["swap"],
                      "predicted":spec["multiplier"]*x["delta"]["OVERLAP"],
                      "observed":x["delta"][spec["readout"]]} for x in measurements]
        wrong=[x for x in predictions if x["predicted"]!=x["observed"]]
        status=("REFUTED" if wrong else "SUPPORTED_WITHIN_DECLARED_CONTRASTS"
                if informative else "INSUFFICIENT_CONTROL_COVERAGE")
        r["results"].append({"candidate_id":spec["candidate_id"],"readout":spec["readout"],
            "multiplier":spec["multiplier"],"status":status,"predictions":predictions,
            "counterexamples":wrong})
        if status=="SUPPORTED_WITHIN_DECLARED_CONTRASTS" and spec["multiplier"]!=0:
            r["supported_links"].append(spec["candidate_id"])
    # This is an operation count for an explicitly defined naive comparator,
    # not a timing, budget or resource saving measured in a real experiment.
    n=len(measurements)
    r["probe_accounting"]={"accepted_matched_pairs":n,
         "shared_transformations":n,"separate_per_question_transformations":n*(1+len(READOUTS)),
         "readouts_per_pair":1+len(READOUTS),
         "semantics":"IDEALIZED_ACCEPTED_PAIR_REUSE_EXCLUDES_SEARCH_AND_READOUT_COST"}
    r["status"]="SHARED_PROBE_LINKS_SUPPORTED" if len(r["supported_links"])>=2 else "NO_MULTIQUESTION_LINK_ESTABLISHED"
    return _seal(r)


# Meta-research continuation: diagnose a failure before expanding a method.
META_PROFILE = "ARIO-KINSHIP-RESEARCH-DIAGNOSIS-0.1"


def _temporal_features(measurements, contrasts):
    by={(x["case_id"],tuple(x["swap"])):x for x in contrasts}
    rows=[]
    for m in measurements:
        c=by[m["case_id"],tuple(m["swap"])]
        a=critique.Trace(m["case_id"],"derived",tuple(tuple(s) for s in c["original"]))
        b=critique.Trace(m["case_id"],"derived",tuple(tuple(s) for s in c["perturbed"]))
        aligned=a if joint._relation(a,"COINCIDENT_PEAK") else b
        peaks=joint._peaks(aligned)
        single=c["aligned"]["high_sample_counts"]==[1,1]
        late=None
        if single and len(peaks[0])==len(peaks[1])==1 and peaks[0]==peaks[1]:
            late=peaks[0][0]>=len(aligned.states)//2
        rows.append({"case_id":m["case_id"],"swap":m["swap"],
            "old_predictor":m["delta"]["OVERLAP"],
            "marginal_counts":c["aligned"]["high_sample_counts"],
            "aligned_peak_late":late,
            "late_change":m["delta"]["LATE_OVERLAP"]})
    return rows


def _collisions(rows):
    # Collision in the *tested predictor*, not the entire earlier trace
    # representation. Multiple contrasts of a single case cannot establish
    # a cross-case collision on their own.
    cells={}
    for x in rows:
        key=(x["old_predictor"],tuple(x["marginal_counts"]))
        cells.setdefault(key,[]).append(x)
    return [{"predictor":key[0],"marginal_counts":list(key[1]),
             "witnesses":group}
        for key,group in sorted(cells.items())
        if any(a["case_id"]!=b["case_id"] and a["late_change"]!=b["late_change"]
               for a in group for b in group)]


def _predict_late(row):
    # This deliberately limited representation does NOT look at the
    # late-overlap outcome. Broader peaks and ties remain unresolved.
    if row["aligned_peak_late"] is None:
        return None
    return row["old_predictor"] if row["aligned_peak_late"] else 0


def diagnose(args,kw,question_plan,prior_holdout,discovery,design,holdout,*,
             expected_parent_sha256,expected_design_sha256,expected_evaluation_sha256):
    """Reuse kinship evidence; freeze an additive research-method candidate."""
    r={"profile":META_PROFILE,"status":"UNKNOWN","parent_sha256":expected_evaluation_sha256,
       "diagnoses":[],"collisions":[],"revision":None,"unresolved":[],
       "root_cause":"NOT_IDENTIFIED","action_authorization":"NONE",
       "runtime_rule_installed":False}
    e=evaluate(args,kw,question_plan,prior_holdout,discovery,design,holdout,
               expected_parent_sha256=expected_parent_sha256,
               expected_design_sha256=expected_design_sha256)
    if e["record_sha256"]!=expected_evaluation_sha256 or e["status"]=="UNKNOWN":
        r["unresolved"].append("KINSHIP_EVALUATION_REPLAY_NOT_ESTABLISHED")
        return _seal(r)
    # These identities follow algebraically from fixed marginal counts.
    # Do not count two dependent readouts as two independent discoveries.
    for name,m in (("UNION_HIGH",-1),("EXCLUSIVE_HIGH",-2)):
        x=next((x for x in e["results"] if x["readout"]==name and x["multiplier"]==m),None)
        if x is not None and x["status"]=="SUPPORTED_WITHIN_DECLARED_CONTRASTS":
            r["diagnoses"].append({"readout":name,"kind":"STRUCTURAL_IDENTITY",
                "route":"DERIVE_AND_AUDIT_SHARED_MEASUREMENT",
                "basis":"FIXED_MARGINAL_CARDINALITIES","independent_discovery":False})
        elif x is not None and x["status"]=="REFUTED":
            r["diagnoses"].append({"readout":name,"kind":"IDENTITY_CONTRADICTION",
                 "route":"AUDIT_MEASUREMENT_OR_INVARIANT"})
        else:
            r["diagnoses"].append({"readout":name,"kind":"INSUFFICIENT_EVIDENCE",
                 "route":"COMPLETE_MATCHED_CONTROLS"})
    rows=_temporal_features(design["measurements"],design["contrasts"])+_temporal_features(
        e["measurements"],e["contrasts"])
    r["collisions"]=_collisions(rows)
    late=next((x for x in e["results"] if x["readout"]=="LATE_OVERLAP"),None)
    if late is None or late["status"]!="REFUTED":
        r["diagnoses"].append({"readout":"LATE_OVERLAP","kind":"NO_TESTED_REFUTATION",
                              "route":"RETAIN_OR_COLLECT_MORE_EVIDENCE"})
    elif not r["collisions"]:
        r["diagnoses"].append({"readout":"LATE_OVERLAP","kind":"RULE_REFUTED_WITHOUT_COLLISION",
                              "route":"COMPARE_ALTERNATIVE_RULES"})
    else:
        r["diagnoses"].append({"readout":"LATE_OVERLAP","kind":"PREDICTOR_COLLISION",
                              "route":"REFINE_REPRESENTATION",
                              "scope":"OVERLAP_CHANGE_AND_MARGINAL_COUNTS_ONLY"})
        usable=[x for x in rows if _predict_late(x) is not None]
        if (len({x["case_id"] for x in usable})>=2 and
                {x["aligned_peak_late"] for x in usable}=={False,True} and
                all(_predict_late(x)==x["late_change"] for x in usable)):
            spec={"operation":"ADD_ALIGNED_PEAK_POSITION_KEEP_ORIGINAL_READOUTS",
                  "scope":"ONE_HIGH_SAMPLE_PER_COORDINATE",
                  "question":"Does the aligned peak fall in the late sample window?",
                  "condition":"INDEX_AT_LEAST_FLOOR_LENGTH_OVER_TWO",
                  "uncovered":"ABSTAIN","training_cases":sorted({x["case_id"] for x in usable}),
                  "parent_sha256":expected_evaluation_sha256}
            spec["revision_id"]=prevention._digest(spec)
            r["revision"]=spec
    r["status"]="RESEARCH_REVISION_CANDIDATE" if r["revision"] else "DIAGNOSIS_WITHOUT_REVISION"
    return _seal(r)


def validate_diagnosis(args,kw,question_plan,prior_holdout,discovery,design,holdout,
                       diagnosis,fresh_rows,*,expected_parent_sha256,expected_design_sha256,
                       expected_evaluation_sha256,expected_diagnosis_sha256):
    """Evaluate the frozen new representation on a third disjoint roster."""
    r={"profile":META_PROFILE,"status":"UNKNOWN","diagnosis_sha256":expected_diagnosis_sha256,
       "predictions":[],"unresolved":[],"action_authorization":"NONE",
       "runtime_rule_installed":False,"generalization":"UNVERIFIED"}
    call=dict(expected_parent_sha256=expected_parent_sha256,
              expected_design_sha256=expected_design_sha256)
    replay=diagnose(args,kw,question_plan,prior_holdout,discovery,design,holdout,
                    expected_evaluation_sha256=expected_evaluation_sha256,**call)
    if replay!=diagnosis or replay["record_sha256"]!=expected_diagnosis_sha256 or replay["revision"] is None:
        r["unresolved"].append("DIAGNOSIS_REPLAY_NOT_ESTABLISHED")
        return _seal(r)
    try:
        prior=_prior(args,kw,question_plan,prior_holdout,expected_parent_sha256)
        e=evaluate(args,kw,question_plan,prior_holdout,discovery,design,holdout,**call)
        rows=_fresh(args,prior_holdout,fresh_rows,tuple(discovery)+tuple(holdout))
        measurements,contrasts,controls=_measure(rows)
        blocked=(_blocked(args,question_plan,prior_holdout,prior)|
                 _signatures(discovery,design["contrasts"])|_signatures(holdout,e["contrasts"]))
        if _signatures(rows,contrasts)&blocked:
            raise ValueError("REUSED_TRACE_OR_TRANSFORMATION")
    except (ValueError,TypeError,KeyError,AttributeError,IndexError) as exc:
        r["unresolved"].append(str(exc))
        return _seal(r)
    features=_temporal_features(measurements,contrasts)
    for x in features:
        r["predictions"].append({**x,"prediction":_predict_late(x),
                                 "baseline_prediction":0})
    answered=[x for x in r["predictions"] if x["prediction"] is not None]
    errors=[x for x in answered if x["prediction"]!=x["late_change"]]
    regression=[x for x in errors if x["baseline_prediction"]==x["late_change"]]
    wins=[x for x in answered if x["prediction"]==x["late_change"] and
          x["baseline_prediction"]!=x["late_change"]]
    r["score"]={"answered":len(answered),"abstained":len(features)-len(answered),
                "wrong":len(errors),"baseline_wrong_on_answered":sum(x["late_change"]!=0 for x in answered),
                "regressions":len(regression),"improvements":len(wins)}
    complete=({x["aligned_peak_late"] for x in answered}=={False,True} and
              len({x["case_id"] for x in answered})>=2 and
              any(x["prediction"] is None for x in r["predictions"]) and
              all(x["sham_unchanged"] for x in controls))
    r["status"]=("REVISION_REFUTED" if errors else
                 "BOUNDED_REPRESENTATION_REVISION_SUPPORTED" if complete and wins
                 else "INSUFFICIENT_VALIDATION_COVERAGE")
    return _seal(r)


# Scope audit: retain a restricted rule; use a different exact calculation
# outside its coverage, rather than silently generalize a learned shortcut.
SCOPE_PROFILE = "ARIO-KINSHIP-LAW-SCOPE-0.1"


def _local_late_swap_delta(trace, i, j):
    """Exact before-oriented change for one interior transposition.

    The high threshold uses the first value and maximum, both invariant
    under this operation. Only two positions in the second set can change.
    Compute the prediction without reading the perturbed late count.
    """
    if (type(i) is not int or type(j) is not int or i==j or
            not 0<i<len(trace.states)-1 or not 0<j<len(trace.states)-1):
        raise ValueError("OUTSIDE_INTERIOR_SWAP_SCOPE")
    a,b=inquiry._high_sets(trace)
    mid=len(trace.states)//2
    return (int(i in a and i>=mid)*(int(j in b)-int(i in b))+
            int(j in a and j>=mid)*(int(i in b)-int(j in b)))


def _scope_predictions(rows,measurements,contrasts):
    by={t.case_id:t for t in rows}
    features=_temporal_features(measurements,contrasts)
    out=[]
    for m,x in zip(measurements,features):
        t=by[m["case_id"]]
        i,j=m["swap"]
        u=inquiry._perturb(t,i,j)
        aligned=u if joint._relation(u,"COINCIDENT_PEAK") else t
        sign=1 if aligned is u else -1
        peaks=joint._peaks(aligned)
        # Deliberate negative control: drop only the singleton-high guard.
        forced=None
        if len(peaks[0])==len(peaks[1])==1 and peaks[0]==peaks[1]:
            forced=x["old_predictor"] if peaks[0][0]>=len(t.states)//2 else 0
        original=_predict_late(x)
        local=sign*_local_late_swap_delta(t,i,j)
        selected=original if original is not None else local
        out.append({**x,"observed":x["late_change"],"restricted_rule":original,
                    "unsafe_scope_extension":forced,"local_set_delta":local,
                    "selected_prediction":selected,
                    "selected_method":"RETAIN_RESTRICTED_RULE" if original is not None
                                      else "LOCAL_SET_DELTA",
                    "scope":"SINGLETON_HIGH" if original is not None else "OUTSIDE_RESTRICTED_RULE",
                    "before_states":t.states,"perturbed_states":u.states})
    return out


def audit_law_scope(args,kw,question_plan,prior_holdout,discovery,design,holdout,
                    diagnosis,validated_rows,scope_rows,*,expected_parent_sha256,
                    expected_design_sha256,expected_evaluation_sha256,
                    expected_diagnosis_sha256,expected_validation_sha256):
    """Audit the existing validated shortcut on a fourth disjoint roster.

    The fallback is an authored algebraic derivation, not a learned universal
    law. It is limited to the actual two-index transformation contract.
    """
    r={"profile":SCOPE_PROFILE,"status":"UNKNOWN","validation_sha256":expected_validation_sha256,
       "predictions":[],"counterexamples":[],"unresolved":[],
       "action_authorization":"NONE","runtime_rule_installed":False,
       "root_cause":"NOT_IDENTIFIED","physical_causality":"NOT_ESTABLISHED"}
    call=dict(expected_parent_sha256=expected_parent_sha256,
              expected_design_sha256=expected_design_sha256)
    v=validate_diagnosis(args,kw,question_plan,prior_holdout,discovery,design,holdout,
                        diagnosis,validated_rows,expected_evaluation_sha256=expected_evaluation_sha256,
                        expected_diagnosis_sha256=expected_diagnosis_sha256,**call)
    if (v["record_sha256"]!=expected_validation_sha256 or
            v["status"]!="BOUNDED_REPRESENTATION_REVISION_SUPPORTED"):
        r["unresolved"].append("RESTRICTED_METHOD_REPLAY_NOT_ESTABLISHED")
        return _seal(r)
    try:
        prior=_prior(args,kw,question_plan,prior_holdout,expected_parent_sha256)
        e=evaluate(args,kw,question_plan,prior_holdout,discovery,design,holdout,**call)
        rows=_fresh(args,prior_holdout,scope_rows,tuple(discovery)+tuple(holdout)+tuple(validated_rows))
        measurements,contrasts,controls=_measure(rows)
        _,validated_contrasts,_=_measure(validated_rows)
        blocked=(_blocked(args,question_plan,prior_holdout,prior)|
                 _signatures(discovery,design["contrasts"])|
                 _signatures(holdout,e["contrasts"])|
                 _signatures(validated_rows,validated_contrasts))
        if _signatures(rows,contrasts)&blocked:
            raise ValueError("REUSED_TRACE_OR_TRANSFORMATION")
        predictions=_scope_predictions(rows,measurements,contrasts)
    except (ValueError,TypeError,KeyError,AttributeError,IndexError) as exc:
        r["unresolved"].append(str(exc))
        return _seal(r)
    r["scope_roster"]=[asdict(t) for t in rows]
    r["predictions"]=predictions
    r["sham_controls"]=controls
    inside=[x for x in predictions if x["scope"]=="SINGLETON_HIGH"]
    outside=[x for x in predictions if x["scope"]=="OUTSIDE_RESTRICTED_RULE"]
    failures=[x for x in predictions if x["local_set_delta"]!=x["observed"]
              or x["selected_prediction"]!=x["observed"]]
    r["counterexamples"]=[x for x in outside if x["unsafe_scope_extension"] is not None
                           and x["unsafe_scope_extension"]!=x["observed"]]
    r["scope_counts"]={"inside":len(inside),"outside":len(outside),
                       "restricted_abstentions":len(outside),
                       "selected_errors":len(failures),
                       "unsafe_extension_counterexamples":len(r["counterexamples"])}
    r["method_contract"]={"restricted":"ONE_HIGH_SAMPLE_PER_COORDINATE",
       "fallback":"LOCAL_SET_DELTA","requires":["EXACT_SINGLE_INTERIOR_SWAP",
           "INVARIANT_BASELINE_AND_MAXIMUM","FIXED_HIGH_THRESHOLD","FIXED_SAMPLE_WINDOW"],
       "other_transformations":"UNKNOWN_NOT_EVALUATED","policy":"RESEARCH_ONLY"}
    complete=bool(inside and outside and r["counterexamples"] and
                   all(c["sham_unchanged"] for c in controls))
    r["status"]=("METHOD_REFUTED" if failures else
                 "SCOPE_BOUNDARY_AND_ALTERNATIVE_SUPPORTED" if complete else
                 "INSUFFICIENT_SCOPE_WITNESSES")
    return _seal(r)
