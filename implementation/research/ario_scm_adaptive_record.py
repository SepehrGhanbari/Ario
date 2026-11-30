"""v0.6 adaptive SCM plan and observation records; no live experiment runner."""
from fractions import Fraction as F
from hashlib import sha1, sha256
from pathlib import Path

from research import ario_scm_advanced_record as advanced
from research import ario_scm_research_record as base

PROFILE = "ARIO-SCM-ADAPTIVE-RECORD-0.1"
ADAPTIVE_PIN = "d3f4f3898bf0d5c38e1eb34b6bc28319b2f3854c"


def _value(v):
    if type(v) is int and v in (0,1):
        return v
    if type(v) is str:
        return base._text(v)
    raise ValueError("Only binary integers and declared string labels supported")


def _row(row):
    return [_value(v) for v in advanced._bounded(row,8)]


def _ordered_rows(mapping, convert):
    if len(mapping)>256:
        raise ValueError("Table exceeds bridge bound")
    rows=[[_row(k),convert(v)] for k,v in mapping.items()]
    return sorted(rows,key=lambda x:base.canonical(x[0]))


def _model(engine,m):
    if type(m) is not engine.FiniteSCM:
        raise ValueError("Expected trusted engine model")
    domains=[]
    for group in (m.endogenous_domains,m.exogenous_domains):
        if len(group)>8:
            raise ValueError("Too many variables")
        domains.append([[base._text(k),[_value(v) for v in advanced._bounded(d,8,1)]]
                        for k,d in group.items()])
    # Preserve exogenous axis ordering and original domain ordering.
    for name in ("X","Y"):
        if set(m.endogenous_domains.get(name,()))!={0,1}:
            raise ValueError("Binary treatment and outcome required")
    equations=[]
    if len(m.equations)>8:
        raise ValueError("Too many equations")
    for k,e in sorted(m.equations.items()):
        if e.variable!=k:
            raise ValueError("Equation key mismatch")
        equations.append({"variable":base._text(k),
                          "parents":[base._text(p) for p in advanced._bounded(e.parents,8)],
                          "table":_ordered_rows(e.table,_value)})
    return {"id":base._text(m.model_id),"endogenous":sorted(domains[0]),
            "exogenous":domains[1],"noise":_ordered_rows(m.exogenous_distribution,base._exact),
            "equations":equations}


def _design(module,d):
    if type(d) is not module.Design:
        raise ValueError("Expected Design")
    if type(d.samples) is not int or not 1<=d.samples<=4:
        raise ValueError("Invalid sample count")
    return {"id":base._text(d.design_id),"query":advanced._names(d.query),
            "intervention":[[base._text(k),_value(v)] for k,v in advanced._bounded(d.intervention,8)],
            "samples":d.samples,"cost":base._exact(d.cost),
            "harm":None if d.harm is None else base._exact(d.harm),
            "feasibility":base._text(d.feasibility)}


def _sources(engine,modules):
    pins=advanced._sources(engine,modules,"fixed_design")
    data=Path(modules["adaptive_design"].__file__).read_text(encoding="utf-8").encode("utf-8")
    blob=sha1(("blob %d\0"%len(data)).encode("ascii")+data).hexdigest()
    if blob!=ADAPTIVE_PIN:
        raise ValueError("Pinned adaptive module mismatch")
    pins["adaptive_design"]={"git_blob":blob,"normalized_sha256":sha256(data).hexdigest()}
    return pins


def _refs(values):
    return sorted(set(base._text(x) for x in advanced._bounded(values,32,1)))


def _inputs(engine,modules,models,prior,variables,observed,designs,threshold,
            cost_budget,harm_budget,horizon):
    if type(horizon) is not int or not 0<=horizon<=2:
        raise ValueError("Horizon must be 0, 1 or 2")
    specs=[_model(engine,m) for m in advanced._bounded(models,8,2)]
    if len({m["id"] for m in specs})!=len(specs):
        raise ValueError("Duplicate model identity")
    if type(prior) is not dict or len(prior)>8:
        raise ValueError("Invalid prior")
    if type(observed) is not dict or not observed:
        raise ValueError("Invalid population law")
    return {"models":specs,"prior":{base._text(k):base._exact(v) for k,v in prior.items()},
            "variables":advanced._names(variables),"observed":_ordered_rows(observed,base._exact),
            "designs":[_design(modules["experiment_design"],d) for d in advanced._bounded(designs,8)],
            "threshold":base._exact(threshold),"cost_budget":base._exact(cost_budget),
            "harm_budget":base._exact(harm_budget),"horizon":horizon}


def _history_step(design_id,outcome,evidence_ref):
    return {"design_id":base._text(design_id),
            "outcome":[_row(r) for r in advanced._bounded(outcome,4,1)],
            "evidence_ref":base._text(evidence_ref)}


def _digest(record):
    return sha256(base.canonical(record)).hexdigest()


def _compute(engine,modules,inputs,assumptions,evidence_refs,history):
    sources=_sources(engine,modules)
    a,d=modules["adaptive_design"],modules["experiment_design"]
    models=[base._rebuild(engine,s) for s in inputs["models"]]
    designs=[advanced._read_design(d,s) for s in inputs["designs"]]
    prior={k:F(v) for k,v in inputs["prior"].items()}
    observed=advanced._read_law(inputs["observed"])
    params=[F(inputs[k]) for k in ("threshold","cost_budget","harm_budget")]
    # Re-serialize to enforce the same bounded declaration on replay.
    normalized=_inputs(engine,modules,models,prior,inputs["variables"],observed,
                       designs,*params,inputs["horizon"])
    if base.canonical(normalized)!=base.canonical(inputs):
        raise ValueError("Noncanonical plan inputs")
    assumptions,evidence_refs=_refs(assumptions),_refs(evidence_refs)
    policy=a.plan(models,prior,tuple(inputs["variables"]),observed,designs,*params,
                  horizon=inputs["horizon"])
    steps=advanced._bounded(history,inputs["horizon"])
    parent=None
    path=[]
    seen=set(evidence_refs)
    def issue(prefix,state,previous):
        if state["status"]=="MODEL_SET_REVIEW_REQUIRED":
            task={"kind":"REVIEW_MODEL_SET","reason":state.get("reason","MODEL_OBSERVATION_MISMATCH")}
        elif state["node"]["action"]=="STOP":
            task={"kind":"STOP_RESEARCH","terminal_preference":state["node"]["terminal_preference"]}
        else:
            task={"kind":"PROPOSE_EXPERIMENT","design_id":state["node"]["design_id"]}
        record={"profile":PROFILE,"lab_commit":base.LAB_COMMIT,"engine_version":"0.6",
                "sources":sources,"kind":"SYNTHETIC_CAUSAL_RESEARCH","inputs":inputs,
                "assumptions":assumptions,"evidence_refs":evidence_refs,"history":list(prefix),
                "parent_record_sha256":previous,"policy":advanced._result(engine,policy),
                "state":advanced._result(engine,state),"next_task":task,
                "candidate_set_completeness":"UNVERIFIED","real_world_causal_truth":"NOT_ESTABLISHED",
                "observation_authentication":"NOT_ESTABLISHED","action_authorization":"NONE",
                "authority":"NONE"}
        return dict(record,record_sha256=_digest(record))
    state=a.follow(policy,())
    record=issue([],state,None)
    for step in steps:
        if state["status"]!="POLICY_STEP" or state["node"]["action"]!="EXPERIMENT":
            raise ValueError("Cannot continue after stop or model review")
        normalized=_history_step(step["design_id"],step["outcome"],step["evidence_ref"])
        if normalized!=step or step["evidence_ref"] in seen:
            raise ValueError("Invalid or reused observation reference")
        seen.add(step["evidence_ref"])
        parent=record["record_sha256"]
        path.append((step["design_id"],tuple(tuple(row) for row in step["outcome"])))
        state=a.follow(policy,path)
        record=issue(history[:len(path)],state,parent)
    return record


def plan(engine,modules,models,prior,variables,observed,designs,threshold,cost_budget,
         harm_budget,*,horizon=2,assumptions,evidence_refs):
    """Return initial policy record; model priors and budgets are declarations."""
    inputs=_inputs(engine,modules,models,prior,variables,observed,designs,threshold,
                   cost_budget,harm_budget,horizon)
    return _compute(engine,modules,inputs,assumptions,evidence_refs,[])


def replay(engine,modules,record):
    """Recompute locally retained records, including every parent digest."""
    if type(record) is not dict or record.get("profile")!=PROFILE:
        raise ValueError("Unsupported adaptive record")
    if len(base.canonical(record))>32_000_000:
        raise ValueError("Record exceeds replay bound")
    rebuilt=_compute(engine,modules,record["inputs"],record["assumptions"],
                     record["evidence_refs"],record["history"])
    if base.canonical(rebuilt)!=base.canonical(record):
        raise ValueError("Adaptive record replay mismatch")
    return rebuilt


def observe(engine,modules,previous,design_id,outcome,*,evidence_ref):
    """Validate parent, append one supplied observation and return a new record."""
    replay(engine,modules,previous)
    step=_history_step(design_id,outcome,evidence_ref)
    return _compute(engine,modules,previous["inputs"],previous["assumptions"],
                    previous["evidence_refs"],previous["history"]+[step])
