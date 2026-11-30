"""Bounded expansion of causal hypothesis and measurement spaces, research only."""
from fractions import Fraction as F
from itertools import combinations,product
from causal_scm import FiniteSCM,StructuralEquation as Eq
from predictive_revision import digest,model_record
from mechanism_revision import prepare as prepare_v12,validate
from experiment_synthesis import synthesize

def shared_gate(seed,targets,context,active,q,mode):
    """New shared exogenous bit, switches two equations jointly.
    Gate independent of original exogenous state; no claim it is real.
    Context must not be a target or its descendant; SCM validates cycles.
    """
    h="__NEW_SHARED_FACTOR__"
    if h in seed.endogenous_domains or h in seed.exogenous_domains:
        raise ValueError("Factor name collision")
    if len(targets)!=2 or len(set(targets))!=2 or context in targets:
        raise ValueError("Invalid shared gate")
    if context is not None and seed.endogenous_domains.get(context)!=(0,1):
        raise ValueError("Unknown binary context")
    if q not in (F(1,4),F(1,2),F(3,4)) or mode not in (0,1):
        raise ValueError("Unsupported gate")
    xd={**seed.exogenous_domains,h:(0,1)}
    law={s+(b,):F(p)*(q if b else 1-q) for s,p in seed.exogenous_distribution.items() for b in (0,1)}
    eq=dict(seed.equations)
    for t in targets:
        e=eq[t];ps=e.parents
        if context is not None and context not in ps:ps=ps+(context,)
        base=tuple(product(*(seed._domain(v) for v in ps)))
        table={}
        for row,b in product(base,(0,1)):
            on=b and (context is None or row[ps.index(context)]==active)
            table[row+(b,)]=mode if on else e.table[row[:len(e.parents)]]
        eq[t]=Eq(t,ps+(h,),table)
    edit={"family":"shared_latent","seed":seed.model_id,"targets":list(targets),
          "context":context,"active":active,"gate_probability":str(q),"gate_output":mode,
          "new_factor":h}
    return FiniteSCM("latent_"+digest(edit),seed.endogenous_domains,xd,law,eq),edit

def prepare(models,variables,observed,designs,training,holdout_designs,
            cost_budget,harm_budget,alpha=F(1,20),targets=("A","B")):
    """Compare expanded candidates and existing simpler families before any holdout."""
    models=tuple(models);targets=tuple(targets)
    if len(targets)!=2 or len(set(targets))!=2:raise ValueError("Two target equations required")
    attempts={"generated":0,"cyclic":0,"factual_rejections":0}
    def extra(seed,variables,observed):
        contexts=[(None,None)]+[(v,x) for v in sorted(seed.endogenous_domains)
                                 if v not in targets for x in (0,1)]
        for (context,active),q,mode in product(contexts,(F(1,4),F(1,2),F(3,4)),(0,1)):
            attempts["generated"]+=1
            if attempts["generated"]>256:raise ValueError("Latent search budget exhausted")
            try:m,edit=shared_gate(seed,targets,context,active,q,mode)
            except ValueError as e:
                if "acyclic" not in str(e):raise
                attempts["cyclic"]+=1;continue
            if m.distribution(variables)!=observed:
                attempts["factual_rejections"]+=1;continue
            yield m,edit
    p=prepare_v12(models,variables,observed,designs,training,holdout_designs,
                  cost_budget,harm_budget,alpha,targets,extra_factory=extra,retain_tied_models=True)
    if "record" in p:
        p["record"]["expansion_search"]=attempts
        p["sha256"]=digest(p["record"])
    return p

def _proxy(m,source,flip):
    """Hypothetical binary readout of exogenous or endogenous source."""
    sensor="__PROPOSED_READOUT__";noise=sensor+"_NOISE"
    names=set(m.endogenous_domains)|set(m.exogenous_domains)
    if sensor in names or noise in names:raise ValueError("Probe name collision")
    if m._domain(source)!=(0,1) or len(m.exogenous_distribution)*2>4096:
        raise ValueError("Probe scope exceeded")
    ed={**m.endogenous_domains,sensor:(0,1)}
    xd={**m.exogenous_domains,noise:(0,1)}
    law={s+(b,):p*(flip if b else 1-flip) for s,p in m.exogenous_distribution.items() for b in (0,1)}
    eq={**m.equations,sensor:Eq(sensor,(source,noise),{(a,b):a^b for a,b in product((0,1),repeat=2)})}
    return FiniteSCM(m.model_id,ed,xd,law,eq)

def propose_measurement(models,measure,intervene,covered,*,cost_budget,harm_budget,
                        hypothetical_charge,flip=F(1,4)):
    """Only expand after current grammar fails to separate all effect pairs.
    Probe matching names are hypotheses about common semantics, not proof.
    No new permission is granted; cost/harm and calibration are scenarios.
    """
    models=tuple(models)
    if type(flip) not in (int,F) or not 0<=flip<=F(1,2):raise ValueError("Invalid assumed flip rate")
    if len(models)<2 or len(models[0].endogenous_domains)>3:raise ValueError("Probe scope exceeded")
    current=synthesize(models,measure,intervene,covered,cost_budget=cost_budget,
                       harm_budget=harm_budget,max_steps=1)
    if current["status"] in ("ALL_EFFECT_PAIRS_DISTINGUISHABLE","NO_EFFECT_DISAGREEMENT_WITHIN_SET","SEARCH_BUDGET_EXHAUSTED"):
        return {"status":"NO_MEASUREMENT_EXPANSION_JUSTIFIED","current":current["status"],"action_authorized":False}
    common_exo=set.intersection(*(set(m.exogenous_domains) for m in models))
    hidden_endo=set(models[0].endogenous_domains)-set(measure)
    proposals=[]
    for source in sorted(common_exo|hidden_endo):
        if any(m._domain(source)!=(0,1) for m in models):continue
        extended=tuple(_proxy(m,source,flip) for m in models)
        r=synthesize(extended,{**measure,"__PROPOSED_READOUT__":hypothetical_charge},
                     intervene,covered,cost_budget=cost_budget,harm_budget=harm_budget,max_steps=1)
        if r["selected"] is None:continue
        d=r["selected"]
        if not any("__PROPOSED_READOUT__" in x["query"] for x in d["designs"]):continue
        old=F(current["selected"]["worst_tv"]) if current["selected"] else F(0)
        if F(d["worst_tv"])<=old:continue
        proposals.append({"source":source,"kind":"LATENT_PROXY" if source in common_exo else "NEW_ENDOGENOUS_MEASUREMENT",
                          "assumed_flip":str(flip),"worst_tv":d["worst_tv"],"counterfactual_design":r,
                          "required_evidence":["operational_definition","cross_model_semantic_alignment",
                                               "measurement_calibration","independent_cost_harm_feasibility"],
                          "feasibility":"UNKNOWN","action_authorized":False})
    proposals.sort(key=lambda r:(-F(r["worst_tv"]),F(r["counterfactual_design"]["selected"]["cost"]),r["source"]))
    return {"status":"MEASUREMENT_RESEARCH_PROPOSAL" if proposals else "NO_SUPPORTED_EXPANSION_IN_GRAMMAR",
            "current":current["status"],"proposals":proposals,
            "causal_truth":"NOT_ESTABLISHED","action_authorized":False}
