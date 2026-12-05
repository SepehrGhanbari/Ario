"""v0.18: generate an unobserved predictive-state hypothesis from regime sequences.

The only observed alphabet is the retained v0.16 concept roster. Report clamps
are interventions on an observed report, never on an invented latent entity.
Exact finite laws and declared report semantics; not physical identification.
"""
from fractions import Fraction as F
from itertools import product, combinations
from concept_revision_v16 import SCHEMA as REGISTRY_SCHEMA
from predictive_revision import digest, model_record
from experiment_design import tv, nonnegative

SCHEMA="ARIO_208_LATENT_REGIME_V1"

def _law(rows,n):
    result={}
    for row in rows:
        b=tuple(row["bits"])
        if len(b)!=n or any(type(x) is not int or x not in (0,1) for x in b) or b in result:
            raise ValueError("Invalid sequence")
        if isinstance(row["mass"],float):raise ValueError("Exact mass required")
        p=F(row["mass"])
        if p<=0 or p>1:raise ValueError("Positive sparse mass required")
        result[b]=p
    if sum(result.values())!=1:raise ValueError("Law must sum to one")
    return result

def _rows(law):
    return [{"bits":list(b),"mass":str(p)} for b,p in sorted(law.items()) if p]

def _alphabet(registry,h):
    r=registry["record"]
    if r["schema"]!=REGISTRY_SCHEMA or digest(r)!=h or registry["sha256"]!=h:
        raise ValueError("Registry mismatch")
    concepts=sorted(r["concepts"],key=lambda c:tuple(c["labels"]))
    if len(concepts)!=2 or concepts[0]["labels"]==concepts[1]["labels"]:
        raise ValueError("Two distinct retained profiles required")
    return [c["id"] for c in concepts]

def _public(reports,context):
    reports=tuple(reports)
    if not 2<=len(reports)<=4 or len(set(reports))!=len(reports):
        raise ValueError("Two to four ordered public reports required")
    if not 1<=len(context)<=4 or set(reports)&set(context):
        raise ValueError("Distinct known context required")
    if any(type(x) is not str or not x for x in (*reports,*context)) or any(type(x) is not int or x not in (0,1) for x in context.values()):
        raise ValueError("Invalid public variables")
    return reports

def measure(task_id,model,reports,context,alphabet,clamp=None):
    """Synthetic exact-law oracle; no model is passed to hypothesis generation."""
    reports=_public(reports,context)
    if type(task_id) is not str or not task_id or len(alphabet)!=2 or len(set(alphabet))!=2:
        raise ValueError("Invalid task or alphabet")
    model.validate()
    if len(model.endogenous_domains)>16 or len(model.exogenous_distribution)>256:
        raise ValueError("Model outside finite scope")
    if any(model.endogenous_domains.get(v)!=(0,1) for v in (*reports,*context)):
        raise ValueError("Binary endogenous reports and context required")
    if clamp is not None:
        i,b=clamp
        if type(i) is not int or not 0<=i<len(reports)-1 or type(b) is not int or b not in (0,1):
            raise ValueError("Invalid clamp")
        iv={reports[i]:b}
    else:iv={}
    if model.distribution(tuple(context),iv)!={tuple(context.values()):F(1)}:
        raise ValueError("Known context not stable")
    law=model.distribution(reports,iv)
    return {"task_id":task_id,"reports":list(reports),"context":dict(context),"alphabet":list(alphabet),
            "clamp":list(clamp) if clamp is not None else None,"law":_rows(law),
            "model_sha256":digest(model_record(model))}

def invent(registry,expected_registry_digest,evidence):
    """Fit the smallest binary predictive state in the declared grammar.

    A repeated known context with differing profiles refutes a deterministic
    context-only selector. Serial dependence additionally refutes IID in this
    exact stationary two-step model. Neither implies a physical latent cause.
    """
    alphabet=_alphabet(registry,expected_registry_digest)
    reports=_public(evidence["reports"],evidence["context"])
    if len(reports)!=2 or evidence["clamp"] is not None or evidence["alphabet"]!=alphabet:
        raise ValueError("Natural two-step regime law required")
    if type(evidence["task_id"]) is not str or not evidence["task_id"]:
        raise ValueError("Training task ID required")
    law=_law(evidence["law"],2)
    p=[sum(m for b,m in law.items() if b[0]==i) for i in (0,1)]
    q=[sum(m for b,m in law.items() if b[1]==i) for i in (0,1)]
    if p!=q:
        return {"status":"NONSTATIONARY_OUTSIDE_GRAMMAR","theory":None,"action_authorized":False}
    if 0 in p:
        return {"status":"NO_CONFLICT_AT_FIXED_CONTEXT","theory":None,"action_authorized":False}
    trans=[[law.get((i,j),F(0))/p[i] for j in (0,1)] for i in (0,1)]
    if all(row==p for row in trans):
        return {"status":"IID_SUFFICIENT_NO_LATENT_NECESSITY","theory":None,"action_authorized":False}
    # No hidden variable name is supplied. Invent a symbolic binary state with
    # emission mapping to the already learned profiles and fitted transitions.
    entity={"id":"unobserved_regime_state_1","cardinality":2,
            "emission_concept_ids":alphabet,"initial":[str(x) for x in p],
            "transition":[[str(x) for x in row] for row in trans],
            "physical_existence":"UNESTABLISHED"}
    candidates=["LATENT_MARKOV_STATE","OBSERVED_REPORT_FEEDBACK","CORRELATED_OPEN_LOOP_SCHEDULE"]
    record={"schema":SCHEMA,"registry_sha256":expected_registry_digest,
            "evidence":evidence,"entity":entity,"candidates":candidates,
            "rejected":["DETERMINISTIC_FIXED_CONTEXT","IID_STATIONARY_REPORTS"],
            "completeness":"UNVERIFIED","action_authorized":False}
    return {"status":"LATENT_HYPOTHESIS_WITH_RIVALS","theory":record,"sha256":digest(record),"action_authorized":False}

def _predict(entity,family,n,clamp):
    p=list(map(F,entity["initial"]))
    t=[list(map(F,row)) for row in entity["transition"]]
    if family not in ("LATENT_MARKOV_STATE","OBSERVED_REPORT_FEEDBACK","CORRELATED_OPEN_LOOP_SCHEDULE"):
        raise ValueError("Unknown family")
    out={}
    for seq in product((0,1),repeat=n):
        if family=="OBSERVED_REPORT_FEEDBACK":
            if clamp is not None and seq[clamp[0]]!=clamp[1]:continue
            mass=F(1)
            for i,x in enumerate(seq):
                if clamp is not None and i==clamp[0]:continue
                mass*=p[x] if i==0 else t[seq[i-1]][x]
            obs=seq
        else:
            # A pre-generated correlated tape and an evolving hidden state
            # make exactly the same allowed report-clamp predictions.
            mass=p[seq[0]]
            for i in range(1,n):mass*=t[seq[i-1]][seq[i]]
            obs=list(seq)
            if clamp is not None:obs[clamp[0]]=clamp[1]
            obs=tuple(obs)
        if mass:out[obs]=out.get(obs,F(0))+mass
    return out

def propose(theory,expected_digest,task_id,reports,context,*,permissions,charges,cost_budget,harm_budget):
    """Generate report-clamp experiments; no target laws or hidden bindings."""
    r=theory["theory"]
    if r["schema"]!=SCHEMA or digest(r)!=expected_digest or theory["sha256"]!=expected_digest:
        raise ValueError("Theory digest mismatch")
    reports=_public(reports,context)
    if len(reports)<3 or context!=r["evidence"]["context"] or type(task_id) is not str or not task_id or task_id==r["evidence"]["task_id"]:
        raise ValueError("Fresh longer task at same known context required")
    if not set(permissions)<=set(reports[:-1]) or set(charges)!=set(permissions):
        raise ValueError("Invalid public clamp permissions/charges")
    cb,hb=map(nonnegative,(cost_budget,harm_budget))
    charges={k:tuple(map(nonnegative,v)) for k,v in charges.items()}
    if any(len(v)!=2 for v in charges.values()):raise ValueError("Cost/harm pair required")
    families=r["candidates"]
    def design(clamp,c,h):
        laws={k:_predict(r["entity"],k,len(reports),clamp) for k in families}
        distances=[tv(laws[a],laws[b]) for a,b in combinations(families,2)]
        return {"clamp":list(clamp) if clamp is not None else None,"cost":str(c),"harm":str(h),
                "predictions":{k:_rows(v) for k,v in laws.items()},
                "pairwise_tv_sum":str(sum(distances,F(0))),"worst_pair_tv":str(min(distances)),
                "distinct_prediction_laws":len({digest(_rows(v)) for v in laws.values()})}
    baseline=design(None,F(0),F(0))
    options=[]
    for i,v in enumerate(reports[:-1]):
        if v not in charges:continue
        c,h=charges[v]
        if c>cb or h>hb:continue
        for b in (0,1):options.append(design((i,b),c,h))
    selected=min((d for d in options if F(d["pairwise_tv_sum"])>0),
                 key=lambda d:(-F(d["pairwise_tv_sum"]),F(d["cost"]),F(d["harm"]),d["clamp"]),default=None)
    record={"theory_sha256":expected_digest,"training_model_sha256":r["evidence"]["model_sha256"],
            "task_id":task_id,"reports":list(reports),"context":dict(context),"alphabet":r["entity"]["emission_concept_ids"],
            "permissions":sorted(permissions),"cost_budget":str(cb),"harm_budget":str(hb),
            "baseline":baseline,"options":options,"selected":selected,"action_authorized":False}
    return {"status":"REPORT_CLAMP_PROPOSED" if selected else "NO_FEASIBLE_DISCRIMINATING_PROBE",
            "record":record,"sha256":digest(record),"action_authorized":False}

def evaluate(proposal,expected_digest,model):
    """Read back fresh exact passive and interventional laws without refitting."""
    r=proposal["record"]
    if digest(r)!=expected_digest or proposal["sha256"]!=expected_digest:
        raise ValueError("Proposal digest mismatch")
    if digest(model_record(model))==r["training_model_sha256"]:
        raise ValueError("Repeated training model")
    selected=r["selected"]
    if selected is None:return {"status":"NO_PROBE","action_authorized":False}
    natural=measure(r["task_id"],model,r["reports"],r["context"],r["alphabet"])
    clamped=measure(r["task_id"],model,r["reports"],r["context"],r["alphabet"],selected["clamp"])
    def survivors(design,actual):
        return [k for k,v in design["predictions"].items() if v==actual["law"]]
    passive=survivors(r["baseline"],natural)
    controlled=survivors(selected,clamped)
    both=[k for k in passive if k in controlled]
    return {"status":"RETAINED_EXPLANATIONS" if both else "ALL_EXPLANATIONS_FALSIFIED",
            "proposal_sha256":expected_digest,"passive_matches":passive,"controlled_matches":controlled,
            "remaining":both,"natural":natural,"controlled":clamped,
            "physical_existence":"UNESTABLISHED","completeness":"UNVERIFIED",
            "action_authorized":False}
