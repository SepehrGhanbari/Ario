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
