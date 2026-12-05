"""Replayable records for the existing SCM sensitivity, design and revision APIs.

Local trusted Python modules only. No dynamic dispatch from arbitrary module
names, no experiment execution, no empirical authentication or ledger mutation.
"""
from fractions import Fraction as F
from hashlib import sha1, sha256
from pathlib import Path

from research import ario_scm_research_record as base

PROFILE = "ARIO-SCM-ADVANCED-RECORD-0.1"
PINS = {
    "scm_extensions": "e71f56ab897b03be6d63ba575340e82674bc84d1",
    "sensitivity": "fd03833e5da50021495f7363f8594306c297cdbc",
    "experiment_design": "3506f457c5773d613e4aecacf107a14b23358c15",
    "hypothesis": "642da2443b576058a0fe79974b281c90b39ef28f",
}
REQUIRED = {
    "selection_sensitivity": ("scm_extensions", "sensitivity"),
    "mixture_sensitivity": ("scm_extensions", "sensitivity"),
    "fixed_design": ("scm_extensions", "experiment_design"),
    "revision": ("scm_extensions", "experiment_design", "hypothesis"),
}
VERSIONS = {"selection_sensitivity":"0.4", "mixture_sensitivity":"0.4",
            "fixed_design":"0.5", "revision":"0.7"}


def _sources(engine, modules, operation):
    base._engine_check(engine)
    result = {"causal_scm": {"normalized_sha256":base.ENGINE_SHA256}}
    for name in REQUIRED[operation]:
        mod = modules[name]
        data = Path(mod.__file__).read_text(encoding="utf-8").encode("utf-8")
        blob = sha1(("blob %d\0" % len(data)).encode("ascii") + data).hexdigest()
        if blob != PINS[name]:
            raise ValueError("Pinned module mismatch: " + name)
        result[name] = {"git_blob":blob,"normalized_sha256":sha256(data).hexdigest()}
    return result


def _bounded(values, maximum, minimum=0):
    if type(values) not in (list,tuple) or not minimum <= len(values) <= maximum:
        raise ValueError("Declared sequence outside bridge bounds")
    return values


def _names(values):
    return [base._text(x) for x in _bounded(values,8,1)]


def _assignments(values):
    return [[base._text(n),base._binary(v)] for n,v in _bounded(values,8)]


def _law(law):
    if type(law) is not dict or not 1 <= len(law) <= 256:
        raise ValueError("Invalid declared law")
    return [[base._row(k),base._exact(p)] for k,p in sorted(law.items())]


def _read_law(rows):
    return {tuple(k):F(p) for k,p in rows}


def _models(engine, models):
    specs = []
    for m in _bounded(models,8,1):
        if type(m) is not engine.FiniteSCM:
            raise ValueError("Expected trusted engine model")
        specs.append(base._model_spec(m))
    if len({s["id"] for s in specs}) != len(specs):
        raise ValueError("Duplicate candidate identity")
    return specs


def _design(module, d):
    if type(d) is not module.Design:
        raise ValueError("Expected declared Design")
    if type(d.samples) is not int or not 1 <= d.samples <= 4:
        raise ValueError("Invalid sample count")
    return {"id":base._text(d.design_id),"query":_names(d.query),
            "intervention":_assignments(d.intervention),"samples":d.samples,
            "cost":base._exact(d.cost),"harm":None if d.harm is None else base._exact(d.harm),
            "feasibility":base._text(d.feasibility)}


def _read_design(module, d):
    return module.Design(d["id"],tuple(d["query"]),tuple(map(tuple,d["intervention"])),
        d["samples"],F(d["cost"]),None if d["harm"] is None else F(d["harm"]),d["feasibility"])


def _evidence(module, e):
    if type(e) is not module.Evidence:
        raise ValueError("Expected declared Evidence")
    return {"id":base._text(e.evidence_id),"query":_names(e.query),
            "intervention":_assignments(e.intervention),
            "population":None if e.population is None else _law(e.population),
            "event":None if e.event is None else base._row(e.event)}


def _read_evidence(module, e):
    return module.Evidence(e["id"],tuple(e["query"]),tuple(map(tuple,e["intervention"])),
        None if e["population"] is None else _read_law(e["population"]),
        None if e["event"] is None else tuple(e["event"]))


def _result(engine, value):
    """JSON-safe exact output; tuple-key laws use explicit row/value pairs."""
    if type(value) is engine.FiniteSCM:
        return base._model_spec(value)
    if type(value) is F:
        return str(value)
    if value is None or type(value) in (str,int,bool):
        return value
    if type(value) in (tuple,list):
        return [_result(engine,x) for x in value]
    if type(value) is dict:
        if all(type(k) is str for k in value):
            return {k:_result(engine,v) for k,v in value.items()}
        if all(type(k) is tuple for k in value):
            return {"tuple_key_entries":[[_result(engine,k),_result(engine,v)]
                                         for k,v in sorted(value.items())]}
    raise ValueError("Unsupported result type")


def _record(engine, modules, operation, inputs, assumptions, evidence_refs):
    sources = _sources(engine,modules,operation)
    for field in (assumptions,evidence_refs):
        for x in _bounded(field,32,1):
            base._text(x)
    if operation == "selection_sensitivity":
        s=modules["sensitivity"]
        law=_read_law(inputs["observed"])
        bounds=s.selection_bounds(law,F(inputs["delta"]))
        tipping=s.selection_tipping_budget(law,F(inputs["threshold"]))
        result={"bounds":bounds,"tipping":tipping}
        if "lower" in bounds:
            result["decision"]=s.decision(bounds["lower"],bounds["upper"],F(inputs["threshold"]))
    elif operation == "mixture_sensitivity":
        s=modules["sensitivity"]
        nominal,*alts=[base._rebuild(engine,m) for m in inputs["models"]]
        law=_read_law(inputs["observed"])
        variables=tuple(inputs["variables"])
        bounds=s.mixture_bounds(nominal,alts,law,variables,F(inputs["epsilon"]))
        tipping=s.mixture_tipping_budget(nominal,alts,law,variables,F(inputs["threshold"]))
        result={"bounds":bounds,"tipping":tipping}
        if "lower" in bounds:
            result["decision"]=s.decision(bounds["lower"],bounds["upper"],F(inputs["threshold"]))
    elif operation == "fixed_design":
        d=modules["experiment_design"]
        result=d.assess([base._rebuild(engine,m) for m in inputs["models"]],
            {k:F(v) for k,v in inputs["prior"].items()},tuple(inputs["variables"]),
            _read_law(inputs["observed"]),[_read_design(d,x) for x in inputs["designs"]],
            F(inputs["threshold"]),F(inputs["cost_budget"]),F(inputs["harm_budget"]))
    elif operation == "revision":
        h,d=modules["hypothesis"],modules["experiment_design"]
        training=[_read_evidence(h,e) for e in inputs["training"]]
        revised=h.revise([base._rebuild(engine,m) for m in inputs["models"]],training,"Y")
        result={"revision":revised,
                "ranking":h.rank_tests(revised,[_read_design(d,x) for x in inputs["designs"]],
                                       training,F(inputs["cost_budget"]),F(inputs["harm_budget"])),
                "holdout":None}
        if inputs["holdout"]:
            result["holdout"]=h.validate_holdout(revised,[_read_evidence(h,e) for e in inputs["holdout"]])
        result["survivor_effects"]={r["model"].model_id:r["model"].risk_difference("X","Y")
                                    for r in revised["survivors"]}
    else:
        raise ValueError("Unsupported operation")
    record={"profile":PROFILE,"lab_commit":base.LAB_COMMIT,"engine_version":VERSIONS[operation],
            "sources":sources,"kind":"SYNTHETIC_CAUSAL_RESEARCH","operation":operation,
            "estimand":"P(Y=1|do(X=1))-P(Y=1|do(X=0))",
            "assumptions":sorted(set(assumptions)),"evidence_refs":sorted(set(evidence_refs)),
            "inputs":inputs,"result":_result(engine,result),
            "candidate_set_completeness":"UNVERIFIED","real_world_causal_truth":"NOT_ESTABLISHED",
            "evidence_admission":"NOT_EVALUATED","action_authorization":"NONE","authority":"NONE"}
    return dict(record,record_sha256=sha256(base.canonical(record)).hexdigest())


def selection(engine, modules, observed, delta, threshold, *, assumptions, evidence_refs):
    return _record(engine,modules,"selection_sensitivity",
        {"observed":_law(observed),"delta":base._exact(delta),"threshold":base._exact(threshold)},
        assumptions,evidence_refs)


def mixture(engine, modules, nominal, alternatives, observed, variables, epsilon, threshold,
            *, assumptions, evidence_refs):
    return _record(engine,modules,"mixture_sensitivity",
        {"models":_models(engine,[nominal,*_bounded(alternatives,7,1)]),
         "observed":_law(observed),"variables":_names(variables),
         "epsilon":base._exact(epsilon),"threshold":base._exact(threshold)},assumptions,evidence_refs)


def fixed_design(engine, modules, models, prior, observed, variables, designs, threshold,
                 cost_budget, harm_budget, *, assumptions, evidence_refs):
    if type(prior) is not dict or len(prior)>8:
        raise ValueError("Invalid declared prior")
    return _record(engine,modules,"fixed_design",
        {"models":_models(engine,models),"prior":{base._text(k):base._exact(v) for k,v in prior.items()},
         "observed":_law(observed),"variables":_names(variables),
         "designs":[_design(modules["experiment_design"],d) for d in _bounded(designs,8)],
         "threshold":base._exact(threshold),"cost_budget":base._exact(cost_budget),
         "harm_budget":base._exact(harm_budget)},assumptions,evidence_refs)


def revision(engine, modules, seeds, training, designs, cost_budget, harm_budget,
             *, holdout=(), assumptions, evidence_refs):
    return _record(engine,modules,"revision",
        {"models":_models(engine,_bounded(seeds,4,1)),
         "training":[_evidence(modules["hypothesis"],e) for e in _bounded(training,16,1)],
         "holdout":[_evidence(modules["hypothesis"],e) for e in _bounded(holdout,16)],
         "designs":[_design(modules["experiment_design"],d) for d in _bounded(designs,8)],
         "cost_budget":base._exact(cost_budget),"harm_budget":base._exact(harm_budget)},
         assumptions,evidence_refs)


def replay(engine, modules, record):
    """Replay a locally retained bounded record; not an untrusted JSON parser."""
    if record.get("profile") != PROFILE or record.get("operation") not in REQUIRED:
        raise ValueError("Unsupported research record")
    if len(base.canonical(record)) > 32_000_000:
        raise ValueError("Record exceeds replay size bound")
    computed=_record(engine,modules,record["operation"],record["inputs"],
                     record["assumptions"],record["evidence_refs"])
    if base.canonical(computed) != base.canonical(record):
        raise ValueError("Research record replay mismatch")
    return computed
