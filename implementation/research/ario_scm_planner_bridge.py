"""Deterministic SCM task selection for Ario's existing Planner CLI.

A local retained research record is replayed before choosing a task. No physical
experiment, arbitrary commands, external model calls, or execution-ledger writes.
"""
import hashlib
import importlib.util
import json
from math import prod
from pathlib import Path
import sys

from ario_agent import AgentRequestError
from bounded_json import loads_bounded, MAX_JSON_FILE_BYTES
from research import ario_scm_adaptive_record as adaptive
from research import ario_scm_advanced_record as advanced
from research import ario_scm_research_record as base

ROOT = Path(__file__).resolve().parents[2]
MODULES = (
    ("causal_scm","0.1",base.ENGINE_SHA256),
    ("scm_extensions","0.2",advanced.PINS["scm_extensions"]),
    ("experiment_design","0.5",advanced.PINS["experiment_design"]),
    ("adaptive_design","0.6",adaptive.ADAPTIVE_PIN),
)


def _load_lab(*, revision=False, statistical=False):
    # Only fixed code shipped with this checkout. Never use request paths or
    # sys.path lookup to select a lab implementation. Check before executing.
    loaded = {}
    selected = MODULES + (("hypothesis","0.7",advanced.PINS["hypothesis"]),) if revision else MODULES
    if statistical:
        selected += (("noisy_research","0.10","ffde85133ec39403fa5338f25f5d0f8114dc144b"),
                     ("predictive_revision","0.11","4b948fc0fd99ec5227c9e1add56d9dd6be54a422"))
    for name,version,pin in selected:
        path=ROOT/"research"/("issue208-finite-scm-v"+version)/(name+".py")
        source=path.read_text(encoding="utf-8")
        data=source.encode("utf-8")
        digest=(hashlib.sha256(data).hexdigest() if name=="causal_scm" else
                hashlib.sha1(("blob %d\0"%len(data)).encode("ascii")+data).hexdigest())
        if digest!=pin:
            raise AgentRequestError("SCM source pin mismatch: "+name)
        existing=sys.modules.get(name)
        if existing is not None:
            if Path(getattr(existing,"__file__","")).resolve()!=path.resolve():
                raise AgentRequestError("Conflicting loaded SCM module: "+name)
            loaded[name]=existing
            continue
        spec=importlib.util.spec_from_file_location(name,path)
        module=importlib.util.module_from_spec(spec)
        sys.modules[name]=module
        try:
            exec(compile(source,str(path),"exec"),module.__dict__)
        except BaseException:
            sys.modules.pop(name,None)
            raise
        loaded[name]=module
    return loaded["causal_scm"],loaded


def _unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:
            raise ValueError("Duplicate JSON member")
        result[k]=v
    return result


def read_request(path):
    try:
        with Path(path).open("rb") as handle:
            raw=handle.read(MAX_JSON_FILE_BYTES+1)
        if len(raw)>MAX_JSON_FILE_BYTES:
            raise ValueError("SCM request exceeds byte limit")
        return loads_bounded(raw.decode("utf-8-sig"),object_pairs_hook=_unique)
    except (OSError,ValueError) as exc:
        raise AgentRequestError("Invalid SCM request: "+str(exc)) from exc


def _seq(value,maximum,minimum=0):
    if type(value) is not list or not minimum<=len(value)<=maximum:
        raise ValueError("SCM declaration exceeds sequence bounds")
    return value


def _rational(value):
    # Avoid large rational parsing before the existing bridge checks exactness.
    if type(value) is not str or len(value)>160:
        raise ValueError("Invalid bounded exact rational")


def preflight_model(model):
    if type(model) is not dict or set(model)!={"id","endogenous","exogenous","noise","equations"}:
        raise ValueError("Invalid SCM model declaration")
    domains={}
    for group in ("endogenous","exogenous"):
        for name,values in _seq(model[group],8):
            if name in domains:
                raise ValueError("Duplicate variable")
            domains[name]=len(_seq(values,8,1))
    if prod(domains[n] for n,_ in model["exogenous"])>256:
        raise ValueError("SCM exogenous product exceeds bound")
    for row,weight in _seq(model["noise"],256):
        _seq(row,8)
        _rational(weight)
    for equation in _seq(model["equations"],8,1):
        parents=_seq(equation["parents"],8)
        if prod(domains[n] for n in parents)>256:
            raise ValueError("SCM parent product exceeds bound")
        for row,_ in _seq(equation["table"],256):
            _seq(row,8)


def _preflight(record):
    # Limit Cartesian products BEFORE FiniteSCM.validate builds their sets.
    if type(record) is not dict or record.get("profile")!=adaptive.PROFILE:
        raise ValueError("Expected an adaptive SCM record")
    inputs=record["inputs"]
    for model in _seq(inputs["models"],8,2):
        preflight_model(model)
    prior=inputs["prior"]
    if type(prior) is not dict or len(prior)>8:
        raise ValueError("Invalid prior")
    for weight in prior.values():
        _rational(weight)
    for row,weight in _seq(inputs["observed"],256,1):
        _seq(row,8)
        _rational(weight)
    for design in _seq(inputs["designs"],8):
        _seq(design["query"],8,1)
        _seq(design["intervention"],8)
        _rational(design["cost"])
        if design["harm"] is not None:
            _rational(design["harm"])
    for key in ("threshold","cost_budget","harm_budget"):
        _rational(inputs[key])
    _seq(record["history"],2)
    _seq(record["assumptions"],32,1)
    _seq(record["evidence_refs"],32,1)


def select_task(request):
    """Planner route selection, not an assertion of causal truth or permission."""
    try:
        if type(request) is not dict or "record" not in request or set(request)-{"record","observation","revision_history"}:
            raise ValueError("SCM request requires record and optional observation or revision history")
        parent=request["record"]
        _preflight(parent)
        engine,modules=_load_lab()
        continuation="revision_history" in request
        if continuation:
            history=_seq(request["revision_history"],2)
            record=adaptive.replay(engine,modules,parent)
            if record["next_task"]["kind"]!="REVIEW_MODEL_SET":
                raise ValueError("Revision history requires a replayed adaptive mismatch")
        elif "observation" in request:
            observation=request["observation"]
            if type(observation) is not dict or set(observation)!={"design_id","outcome","evidence_ref"}:
                raise ValueError("Invalid observation envelope")
            for row in _seq(observation["outcome"],4,1):
                _seq(row,8)
            record=adaptive.observe(engine,modules,parent,observation["design_id"],
                                    observation["outcome"],evidence_ref=observation["evidence_ref"])
        else:
            record=adaptive.replay(engine,modules,parent)
        revision_result=None
        decision=record["next_task"]
        kind=decision["kind"]
        if kind=="PROPOSE_EXPERIMENT":
            design=next(d for d in record["inputs"]["designs"] if d["id"]==decision["design_id"])
            task={"kind":kind,"design":design}
        elif kind=="REVIEW_MODEL_SET":
            from research.ario_scm_planner_revision import revise_route
            engine,modules=_load_lab(revision=True)
            revision_result,task=revise_route(engine,modules,record)
            if continuation:
                from research.ario_scm_planner_revision import continue_route
                revision_result,task=continue_route(engine,modules,record,revision_result,
                    history+([request["observation"]] if "observation" in request else []))
        elif kind=="STOP_RESEARCH":
            task={"kind":kind,"terminal_preference":decision["terminal_preference"]}
        else:
            raise ValueError("Unsupported SCM decision")
        return {"status":"SCM_NEXT_TASK_SELECTED","task":task,"record":record,
                "record_sha256":record["record_sha256"],"execution_requested":False,
                "execution_started":False,"workflow":None,
                "action_authorization":"NONE","observation_authentication":"NOT_ESTABLISHED",
                **({"revision":revision_result} if revision_result is not None else {}),
                **({"revision_history":history+([request["observation"]] if "observation" in request else [])}
                   if continuation else {})}
    except (KeyError,IndexError,TypeError,ValueError,ArithmeticError,StopIteration,OSError) as exc:
        raise AgentRequestError("SCM planning rejected: "+str(exc)) from exc
