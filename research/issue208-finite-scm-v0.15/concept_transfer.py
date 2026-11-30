"""Induce portable symbolic experiment concepts and test them on fresh SCM tasks."""
from fractions import Fraction as F
from itertools import product
from experiment_design import tv,nonnegative
from predictive_revision import digest,model_record

SCHEMA="ARIO_208_CONCEPT_V1"

def _roles(roles):
    if not 1<=len(roles)<=4 or any(type(r) is not str or not r for r in roles) or len(set(roles))!=len(roles):
        raise ValueError("One to four unique abstract roles required")
    return tuple(sorted(roles))

def _mapping(roles,mapping,query):
    if set(mapping)!=set(roles) or len(set(mapping.values()))!=len(roles):
        raise ValueError("Bijective declared role binding required")
    if any(type(v) is not str or not v for v in mapping.values()) or type(query) is not str or not query or query in mapping.values():
        raise ValueError("Invalid concrete variable binding")

def _laws(models,mapping,query,roles,bits):
    if len(models)!=2 or models[0].model_id==models[1].model_id:
        raise ValueError("Two distinct rival models required")
    for m in models:
        m.validate()
        if len(m.exogenous_distribution)>64 or len(m.endogenous_domains)>8:
            raise ValueError("Model exceeds transfer scope")
        if any(m.endogenous_domains.get(v)!=(0,1) for v in (*mapping.values(),query)):
            raise ValueError("Binary variables required")
    iv={mapping[r]:1 for r,b in zip(roles,bits) if b}
    return tv(*(m.distribution((query,),iv) for m in models))

def observe_task(task_id,models,mapping,query):
    """Training labels computed from exact SCMs, not handwritten concept labels."""
    models=tuple(models);roles=_roles(tuple(mapping));_mapping(roles,mapping,query)
    if type(task_id) is not str or not task_id:raise ValueError("Task identity required")
    rows=[]
    for bits in product((0,1),repeat=len(roles)):
        dist=_laws(models,mapping,query,roles,bits)
        rows.append({"bits":list(bits),"tv":str(dist),"discriminates":dist>0})
    return {"task_id":task_id,"roles":list(roles),"binding":dict(mapping),"query":query,
            "model_digests":[digest(model_record(m)) for m in models],"rows":rows}

def _matches(term,bits):
    return all(v is None or v==b for v,b in zip(term,bits))

def induce(tasks):
    """Find the smallest exact conjunction of positive/negative role literals.
    No hypothesis is selected if tied minimal rules or contradictions remain.
    This learns a decision boundary over intervention inclusion, not a universal
    causal mechanism. Role semantics are supplied rather than discovered.
    """
    tasks=tuple(tasks)
    if not 2<=len(tasks)<=16 or len({t["task_id"] for t in tasks})!=len(tasks):
        raise ValueError("Two to sixteen unique training tasks required")
    roles=_roles(tasks[0]["roles"]);examples=[]
    for t in tasks:
        if tuple(t["roles"])!=roles or not t["rows"]:
            raise ValueError("Incompatible training role space")
        _mapping(roles,t["binding"],t["query"])
        seen=set()
        for row in t["rows"]:
            bits=tuple(row["bits"]);p=F(row["tv"])
            if len(bits)!=len(roles) or any(type(b) is not int or b not in (0,1) for b in bits) or bits in seen:
                raise ValueError("Invalid/duplicate training intervention")
            if not 0<=p<=1 or type(row["discriminates"]) is not bool or row["discriminates"]!=(p>0):
                raise ValueError("Inconsistent training contrast")
            seen.add(bits);examples.append((bits,p>0))
    n=len(examples)
    if {y for _,y in examples}!={False,True}:
        return {"status":"INSUFFICIENT_POSITIVE_NEGATIVE_EVIDENCE","concept":None,"action_authorized":False}
    terms=[]
    for term in product((None,0,1),repeat=len(roles)):
        if all(_matches(term,b)==y for b,y in examples):
            terms.append(term)
    if not terms:
        return {"status":"NO_SHARED_CONJUNCTION","concept":None,"action_authorized":False}
    k=min(sum(v is not None for v in t) for t in terms)
    winners=[t for t in terms if sum(v is not None for v in t)==k]
    if len(winners)!=1:
        return {"status":"AMBIGUOUS_ABSTRACTION","concept":None,
                "minimal_rules":[list(t) for t in winners],"action_authorized":False}
    rule=winners[0]
    r={"schema":SCHEMA,"roles":list(roles),"rule":list(rule),
       "required_present":[r for r,v in zip(roles,rule) if v==1],
       "required_absent":[r for r,v in zip(roles,rule) if v==0],
       "irrelevant_in_training":[r for r,v in zip(roles,rule) if v is None],
       "training_task_ids":sorted(t["task_id"] for t in tasks),
       "training_digests":sorted(digest(t) for t in tasks),"training_rows":n,
       "grammar_terms_examined":3**len(roles),
       "scope":"DECLARED_ROLE_ALIGNMENT_BINARY_DO1_VS_NATURAL",
       "generalization":"UNVERIFIED","action_authorized":False}
    return {"status":"CONCEPT_INDUCED","concept":r,"sha256":digest(r),"action_authorized":False}

def propose(concept,expected_digest,task_id,mapping,query,charges,*,cost_budget,harm_budget,
            measurement_charge=(0,0)):
    """No SCMs or target response laws enter this function. Freeze predictions."""
    r=concept["concept"]
    if r["schema"]!=SCHEMA or digest(r)!=expected_digest or concept["sha256"]!=expected_digest:
        raise ValueError("Concept digest mismatch")
    roles=tuple(r["roles"]);_mapping(roles,mapping,query)
    if not isinstance(task_id,str) or not task_id or task_id in r["training_task_ids"]:
        raise ValueError("Fresh declared task ID required")
    if not set(charges)<=set(roles):raise ValueError("Unknown intervention permission")
    cb,hb=map(nonnegative,(cost_budget,harm_budget));mc,mh=map(nonnegative,measurement_charge)
    charges={k:tuple(map(nonnegative,v)) for k,v in charges.items()}
    def rank(row):return F(row["cost"]),F(row["harm"]),sum(row["bits"]),tuple(row["bits"])
    rows=[]
    for bits in product((0,1),repeat=len(roles)):
        active=[role for role,b in zip(roles,bits) if b]
        if any(role not in charges for role in active):continue
        c=mc+sum((charges[role][0] for role in active),F(0))
        h=mh+sum((charges[role][1] for role in active),F(0))
        if c>cb or h>hb:continue
        rows.append({"bits":list(bits),"query":query,
                     "intervention":[[mapping[role],1] for role in active],
                     "cost":str(c),"harm":str(h),"predicted_discrimination":_matches(r["rule"],bits)})
    selected=min((x for x in rows if x["predicted_discrimination"]),key=rank,default=None)
    baseline=min((x for x in rows if sum(x["bits"])==1),key=rank,default=None)
    record={"schema":"ARIO_208_CONCEPT_TRANSFER_V1","concept_sha256":expected_digest,
            "task_id":task_id,"roles":list(roles),"binding":dict(mapping),"query":query,
            "rows":rows,"selected":selected,"single_intervention_baseline":baseline,
            "action_authorized":False}
    return {"status":"TRANSFER_PROPOSED" if selected else "NO_AFFORDABLE_CONCEPT_INSTANCE",
            "record":record,"sha256":digest(record),"action_authorized":False}

def evaluate(proposal,expected_digest,models):
    """After proposal freeze, exact synthetic exhaustive readback. Never refit."""
    r=proposal["record"]
    if r["schema"]!="ARIO_208_CONCEPT_TRANSFER_V1" or digest(r)!=expected_digest or proposal["sha256"]!=expected_digest:
        raise ValueError("Transfer digest mismatch")
    models=tuple(models);roles=tuple(r["roles"])
    rows=[];counts={"tp":0,"tn":0,"fp":0,"fn":0}
    for row in r["rows"]:
        dist=_laws(models,r["binding"],r["query"],roles,row["bits"])
        actual=dist>0;pred=row["predicted_discrimination"]
        counts[("t" if actual==pred else "f")+("p" if pred else "n")]+=1
        rows.append({**row,"tv":str(dist),"actual_discrimination":actual})
    def lookup(row):
        return next((x for x in rows if x["bits"]==row["bits"]),None) if row is not None else None
    selected=lookup(r["selected"]);baseline=lookup(r["single_intervention_baseline"])
    oracle=min((x for x in rows if x["actual_discrimination"]),
               key=lambda x:(F(x["cost"]),F(x["harm"]),sum(x["bits"]),tuple(x["bits"])),default=None)
    status=("TRANSFER_CONFIRMED_WITHIN_TASK" if selected and selected["actual_discrimination"] and not counts["fp"] and not counts["fn"]
            else "TRANSFER_COUNTEREXAMPLE" if counts["fp"] or counts["fn"]
            else "NO_DISCRIMINATING_INSTANCE")
    return {"status":status,"task_id":r["task_id"],"proposal_sha256":expected_digest,
            "counts":counts,"selected":selected,"baseline":baseline,"oracle":oracle,"rows":rows,
            "target_law_evaluations_before_freeze":0,"exhaustive_readback_designs":len(rows),
            "causal_truth":"NOT_ESTABLISHED","independence":"DECLARED_NOT_AUTHENTICATED","action_authorized":False}
