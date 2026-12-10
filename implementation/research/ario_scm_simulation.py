"""Bounded deterministic computation through the native agent/workflow.

A declared synthetic world and exact quantiles are simulation inputs, not
authenticated measurements. The existing finite SCM engine does all inference.
"""
from fractions import Fraction as F
from hashlib import sha256
from research import ario_scm_adaptive_record as adaptive
from research import ario_scm_advanced_record as advanced
from research import ario_scm_research_record as base
from research import ario_scm_planner_bridge as bridge

MAX_DECLARATION = 32 * 1024
TOOL = "scm_simulate"


def digest(value):
    return sha256(base.canonical(value)).hexdigest()


def validate_declaration(value):
    if type(value) is not dict or set(value)!={"world","design","quantiles"}:
        raise ValueError("Expected synthetic world, design and exact quantiles")
    if len(base.canonical(value))>MAX_DECLARATION:
        raise ValueError("SCM simulation declaration exceeds byte budget")
    bridge.preflight_model(value["world"])
    design=value["design"]
    if type(design) is not dict or set(design)!={"id","query","intervention","samples","cost","harm","feasibility"}:
        raise ValueError("Invalid simulation design")
    bridge._seq(design["query"],8,1)
    bridge._seq(design["intervention"],8)
    for pair in design["intervention"]:
        if type(pair) is not list or len(pair)!=2:
            raise ValueError("Invalid intervention pair")
    if type(design["samples"]) is not int or not 1<=design["samples"]<=4:
        raise ValueError("Invalid number of fresh synthetic units")
    bridge._rational(design["cost"])
    bridge._rational(design["harm"])
    if design["feasibility"]!="SYNTHETIC_FEASIBLE" or F(design["cost"])<0 or F(design["harm"])<0:
        raise ValueError("Only declared feasible nonnegative-cost synthetic experiments")
    qs=bridge._seq(value["quantiles"],4,1)
    if len(qs)!=design["samples"]:
        raise ValueError("One predeclared quantile required per synthetic unit")
    for q in qs:
        bridge._rational(q)
        if str(F(q))!=q or not 0<=F(q)<1:
            raise ValueError("Noncanonical or out-of-range quantile")
    return value


def execute(value):
    validate_declaration(value)
    engine,modules=bridge._load_lab()
    world=base._rebuild(engine,value["world"])
    if adaptive._model(engine,world)!=value["world"]:
        raise ValueError("Noncanonical synthetic world declaration")
    d=advanced._read_design(modules["experiment_design"],value["design"])
    if adaptive._design(modules["experiment_design"],d)!=value["design"]:
        raise ValueError("Noncanonical design declaration")
    if len(dict(d.intervention))!=len(d.intervention) or len(set(d.query))!=len(d.query):
        raise ValueError("Duplicate query or intervention variable")
    if any(v not in world.endogenous_domains for v in d.query) or any(
            v not in world.endogenous_domains or x not in world.endogenous_domains[v]
            for v,x in d.intervention):
        raise ValueError("Simulation design outside declared world")
    law=world.distribution(d.query,dict(d.intervention))
    if not law or sum(law.values())!=1 or len(law)>256 or any(p<0 for p in law.values()):
        raise ValueError("Invalid synthetic distribution")
    rows=sorted(law,key=lambda row:base.canonical(list(row)))
    outcomes=[]
    for quantile in value["quantiles"]:
        total=F(0)
        for row in rows:
            total+=law[row]
            if F(quantile)<total:
                outcomes.append(list(row))
                break
        else:
            raise ValueError("Unresolved synthetic quantile")
    result={"ok":True,"target":"SCM:"+d.design_id,"design_id":d.design_id,"outcome":outcomes,
            "world_sha256":digest(value["world"]),"design_sha256":digest(value["design"]),
            "declaration_sha256":digest(value),"quantiles":list(value["quantiles"]),
            "calculation":"EXACT_FINITE_SCM_QUANTILE","observation_kind":"SYNTHETIC_COMPUTATIONAL_SAMPLE",
            "observation_authentication":"NOT_ESTABLISHED","claim_truth":"UNKNOWN","authority":"NONE"}
    return dict(result,receipt_sha256=digest(result))
