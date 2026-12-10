"""Research-only bridge from existing finite SCM to inspectable evidence records.

Caller supplies the locally trusted SCM module, never a path or executable from
model output. No ledger append, action execution or evidence admission.
"""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path

PROFILE = "ARIO-SCM-RESEARCH-RECORD-0.1"
LAB_COMMIT = "4f9a10deac4ef101ad51408df3fa7cc98bd6ed36"
ENGINE_SHA256 = "43d33557a4aaad328514f5106e8b8fe7975a110c96295fee9f19de1ba1f5a5aa"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _text(value):
    if type(value) is not str or not value.strip() or len(value) > 512:
        raise ValueError("Invalid declared identifier or assumption")
    return value


def _exact(value):
    if type(value) not in (int, Fraction):
        raise ValueError("Expected exact integer or Fraction")
    if abs(Fraction(value).numerator).bit_length() > 256 or Fraction(value).denominator.bit_length() > 256:
        raise ValueError("Exact value exceeds research bound")
    return str(Fraction(value))


def _binary(value):
    if type(value) is not int or value not in (0, 1):
        raise ValueError("Bridge supports binary integer domains only")
    return value


def _row(values):
    if type(values) is not tuple or len(values) > 8:
        raise ValueError("Invalid binary assignment")
    return [_binary(x) for x in values]


def _engine_check(engine):
    source = Path(engine.__file__).read_text(encoding="utf-8")
    if sha256(source.encode("utf-8")).hexdigest() != ENGINE_SHA256:
        raise ValueError("Pinned SCM engine source mismatch")


def _model_spec(model):
    _text(model.model_id)
    if not 1 <= len(model.endogenous_domains) <= 8 or len(model.exogenous_domains) > 8:
        raise ValueError("Model exceeds bridge bounds")
    domains = []
    for group in (model.endogenous_domains, model.exogenous_domains):
        out = []
        for name, domain in group.items():
            _text(name)
            if type(domain) is not tuple or len(domain) != 2 or sorted(_row(domain)) != [0, 1]:
                raise ValueError("Bridge supports binary domains only")
            out.append([name, [0, 1]])
        domains.append(out)
    if len(model.exogenous_distribution) > 256 or len(model.equations) > 8:
        raise ValueError("Model exceeds table bounds")
    equations = []
    for variable, eq in sorted(model.equations.items()):
        if len(eq.parents) > 8 or len(eq.table) > 256:
            raise ValueError("Equation exceeds table bound")
        if eq.variable != variable:
            raise ValueError("Equation key mismatch")
        equations.append({"variable": _text(variable), "parents": [_text(p) for p in eq.parents],
                          "table": [[_row(k), _binary(y)] for k,y in sorted(eq.table.items())]})
    return {"id": model.model_id, "endogenous": sorted(domains[0]), "exogenous": domains[1],
            "noise": [[_row(k), _exact(p)] for k,p in sorted(model.exogenous_distribution.items())],
            "equations": equations}


def _rebuild(engine, spec):
    # Copy the bounded declared model into a fresh validated engine object.
    return engine.FiniteSCM(spec["id"], {n:tuple(d) for n,d in spec["endogenous"]},
        {n:tuple(d) for n,d in spec["exogenous"]},
        {tuple(k):Fraction(p) for k,p in spec["noise"]},
        {e["variable"]:engine.StructuralEquation(e["variable"],tuple(e["parents"]),
          {tuple(k):v for k,v in e["table"]}) for e in spec["equations"]})


def assess(engine, models, observed_variables, observed_law, treatment, outcome,
           *, assumptions, evidence_refs):
    """Compute exact binary risk difference for a declared candidate set.

    Neither the hash nor the model result authenticates the assumptions.
    """
    _engine_check(engine)
    if type(models) not in (tuple,list) or not 1 <= len(models) <= 8:
        raise ValueError("Expected 1-8 declared candidate models")
    if any(type(m) is not engine.FiniteSCM for m in models):
        raise ValueError("Expected trusted engine model objects")
    for field in (assumptions, evidence_refs):
        if type(field) not in (tuple,list) or not 1 <= len(field) <= 32:
            raise ValueError("Explicit assumptions and evidence references required")
        for x in field:
            _text(x)
    if type(observed_variables) not in (tuple,list) or not 1 <= len(observed_variables) <= 8:
        raise ValueError("Invalid observed variables")
    for x in observed_variables:
        _text(x)
    _text(treatment)
    _text(outcome)
    if treatment == outcome:
        raise ValueError("Distinct treatment/outcome required")
    if type(observed_law) is not dict or not 1 <= len(observed_law) <= 256:
        raise ValueError("Invalid observed law")
    law = {}
    for k,p in observed_law.items():
        if len(_row(k)) != len(observed_variables):
            raise ValueError("Observed row arity mismatch")
        value = Fraction(_exact(p))
        if value < 0:
            raise ValueError("Negative probability")
        if value:
            law[k] = value
    if sum(law.values()) != 1:
        raise ValueError("Observed law must sum to one")
    specs = sorted((_model_spec(m) for m in models), key=lambda s:s["id"])
    rebuilt = tuple(_rebuild(engine,s) for s in specs)
    if len({m.model_id for m in rebuilt}) != len(rebuilt):
        raise ValueError("Duplicate candidate model identity")
    if any(treatment not in m.endogenous_domains or outcome not in m.endogenous_domains for m in rebuilt):
        raise ValueError("Query not supported by every declared model")
    result = engine.assess_effect_identifiability(rebuilt, tuple(observed_variables), law,
                 treatment, outcome, treatment_values=(0,1), outcome_value=1).as_dict()
    record = {
        "profile": PROFILE, "lab_commit": LAB_COMMIT, "engine_version": "0.1",
        "normalized_engine_sha256": ENGINE_SHA256,
        "kind": "SYNTHETIC_CAUSAL_RESEARCH", "authority": "NONE",
        "query": {"estimand":"BINARY_RISK_DIFFERENCE", "treatment":treatment,
                  "outcome":outcome, "treatment_values":[0,1], "outcome_value":1,
                  "observed_variables":list(observed_variables)},
        "assumptions": sorted(set(assumptions)), "evidence_refs":sorted(set(evidence_refs)),
        "candidate_models": specs,
        "observed_population_law":[[list(k),str(p)] for k,p in sorted(law.items())],
        "result":result, "real_world_causal_truth":"NOT_ESTABLISHED",
        "candidate_set_completeness":"UNVERIFIED", "evidence_admission":"NOT_EVALUATED",
        "action_authorization":"NONE", "inference_type":"MODEL_CONDITIONAL_DEDUCTION",
    }
    return dict(record, record_sha256=sha256(canonical(record)).hexdigest())


def replay(engine, record):
    """Recompute from the retained declarations; compare the entire record."""
    if type(record) is not dict or record.get("profile") != PROFILE:
        raise ValueError("Unsupported research record")
    _engine_check(engine)
    q = record["query"]
    computed = assess(engine, [_rebuild(engine,s) for s in record["candidate_models"]],
        q["observed_variables"], {tuple(k):Fraction(p) for k,p in record["observed_population_law"]},
        q["treatment"], q["outcome"], assumptions=record["assumptions"],
        evidence_refs=record["evidence_refs"])
    if canonical(computed) != canonical(record):
        raise ValueError("Research record replay mismatch")
    return computed
