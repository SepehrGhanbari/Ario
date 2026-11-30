"""Synthesize bounded synthetic experiments from primitive permissions, not a design menu."""
from fractions import Fraction as F
from itertools import combinations,combinations_with_replacement,product
from math import prod
from causal_scm import FiniteSCM,StructuralEquation
from experiment_design import Design,likelihoods,tv,nonnegative
from predictive_revision import digest,model_record

def restore_model(r):
    return FiniteSCM(r["id"],{k:tuple(v) for k,v in r["endogenous"]},
        {k:tuple(v) for k,v in r["exogenous"]},
        {tuple(row):F(p) for row,p in r["mass"]},
        {k:StructuralEquation(k,tuple(ps),{tuple(row):value for row,value in table})
         for k,ps,table in r["equations"]})

def from_revision(proposal,expected_digest):
    r=proposal["record"]
    if proposal["sha256"]!=expected_digest or digest(r)!=expected_digest:
        raise ValueError("Revision digest mismatch")
    tied=r["tied_training_models"]
    if tied["truncated"] or tied["count"]!=len(tied["records"]):
        raise ValueError("Incomplete tied roster")
    return tuple(restore_model(m) for m in tied["records"])

def synthesize(models,measure,intervene,covered,*,cost_budget,harm_budget,
               max_query=2,max_interventions=2,max_samples=1,max_steps=2,
               max_designs=128,max_plans=4096):
    """measure[var]=(cost, harm), intervene[var][value]=(cost, harm).
    Only declared primitives used; additive synthetic costs/harm per unit.
    Joint feasibility is a declared compositional assumption, not empirical.
    covered = exact population-law coverage (query, intervention) pairs;
    marginal subsets excluded, but not fresh sample experiments.
    Objective: maximize worst pair TV for pairs with different ATEs, then
    mean TV, then minimize harm/cost/steps. Fixed portfolios of <=2
    independent fresh batches; not adaptive or a real-world executor.
    """
    models=tuple(sorted(models,key=lambda m:m.model_id))
    cb,hb=map(nonnegative,(cost_budget,harm_budget))
    if not 2<=len(models)<=32 or len({m.model_id for m in models})!=len(models):
        raise ValueError("Distinct model roster size outside scope")
    if any(type(x) is not int or not 1<=x<=lim for x,lim in
           ((max_query,2),(max_interventions,2),(max_samples,2),(max_steps,2),
            (max_designs,128),(max_plans,4096))):
        raise ValueError("Search limits outside grammar")
    domains=models[0].endogenous_domains
    for m in models:
        m.validate()
        if m.endogenous_domains!=domains or len(domains)>4:
            raise ValueError("Incompatible bounded domains")
    if not measure or not set(measure)|set(intervene)<=set(domains):
        raise ValueError("Unknown primitive variable")
    def charge(c):
        if not isinstance(c,(tuple,list)) or len(c)!=2:raise ValueError("Invalid primitive charge")
        return tuple(map(nonnegative,c))
    measure={v:charge(c) for v,c in measure.items()}
    intervene={v:{x:charge(c) for x,c in values.items()} for v,values in intervene.items()}
    if any(not vals or any(x not in domains[v] for x in vals) for v,vals in intervene.items()):
        raise ValueError("Unknown intervention value")
    covered=tuple((tuple(sorted(q)),tuple(sorted(i))) for q,i in covered)
    effects={m.model_id:m.risk_difference("X","Y") for m in models}
    pairs=tuple((a,b) for a,b in combinations(effects,2) if effects[a]!=effects[b])
    counts={"generated":0,"covered":0,"budget":0,"outcome_space":0,"eligible":0,"portfolios":0}
    def stop(status,**extra):
        return {"status":status,"selected":None,"counts":dict(counts),
                "effects":{i:str(v) for i,v in effects.items()},
                "action_authorized":False,"candidate_set_completeness":"UNVERIFIED",**extra}
    if not pairs:return stop("NO_EFFECT_DISAGREEMENT_WITHIN_SET")
    assignments=[()]
    for n in range(1,min(max_interventions,len(intervene))+1):
        for vs in combinations(sorted(intervene),n):
            assignments.extend(tuple(zip(vs,vals)) for vals in product(*(sorted(intervene[v],key=repr) for v in vs)))
    designs=[]; laws={}; sizes={}
    for iv in assignments:
        for n in range(1,min(max_query,len(measure))+1):
            for q in combinations(sorted(measure),n):
                for samples in range(1,max_samples+1):
                    counts["generated"]+=1
                    if counts["generated"]>max_designs:return stop("SEARCH_BUDGET_EXHAUSTED")
                    if any(set(q)<=set(cq) and iv==ci for cq,ci in covered):
                        counts["covered"]+=1;continue
                    charges=[measure[v] for v in q]+[intervene[v][x] for v,x in iv]
                    cost=samples*sum((c for c,h in charges),F(0))
                    harm=samples*sum((h for c,h in charges),F(0))
                    if cost>cb or harm>hb:counts["budget"]+=1;continue
                    size=prod(len(domains[v]) for v in q)**samples
                    if size>64:counts["outcome_space"]+=1;continue
                    body={"query":list(q),"intervention":[list(x) for x in iv],"samples":samples}
                    d=Design("generated_"+digest(body),q,iv,samples,cost,harm,"SYNTHETIC_FEASIBLE")
                    laws[d.design_id]=likelihoods(models,d);sizes[d.design_id]=size;designs.append(d)
    counts["eligible"]=len(designs)
    best=None; best_single=None; unseparated=set(pairs)
    def score(seq):
        joint={}
        for m in models:
            i=m.model_id
            joint[i]={():F(1)}
            for d in seq:
                joint[i]={a+(b,):p*q for a,p in joint[i].items() for b,q in laws[d.design_id][i].items()}
        distances={pair:tv(joint[pair[0]],joint[pair[1]]) for pair in pairs}
        c=sum((d.cost for d in seq),F(0));h=sum((d.harm for d in seq),F(0))
        key=(min(distances.values()),sum(distances.values(),F(0))/len(pairs),-h,-c,-len(seq))
        return key,joint,distances,c,h,seq
    for n in range(1,max_steps+1):
        for seq in combinations_with_replacement(designs,n):
            if sum(d.cost for d in seq)>cb or sum(d.harm for d in seq)>hb:continue
            if prod(sizes[d.design_id] for d in seq)>256:
                counts["outcome_space"]+=1;continue
            counts["portfolios"]+=1
            if counts["portfolios"]>max_plans:return stop("SEARCH_BUDGET_EXHAUSTED")
            row=score(seq)
            unseparated.difference_update(pair for pair,v in row[2].items() if v>0)
            if row[0][1]<=0:continue
            if best is None or row[0]>best[0]:best=row
            if n==1 and (best_single is None or row[0]>best_single[0]):best_single=row
    if best is None:return stop("NO_DISCRIMINATING_ELIGIBLE_TEST",unseparated_pairs=[list(p) for p in sorted(unseparated)])
    key,joint,distances,c,h,seq=best
    record={"schema":"ARIO_208_GENERATED_EXPERIMENT_V1",
            "models":[model_record(m) for m in models],"effects":{i:str(v) for i,v in effects.items()},
            "designs":[{"id":d.design_id,"query":list(d.query),"intervention":[list(x) for x in d.intervention],
                        "samples":d.samples,"cost":str(d.cost),"harm":str(d.harm)} for d in seq],
            "predictions":{i:[[o,str(p)] for o,p in sorted(law.items(),key=lambda x:repr(x[0]))] for i,law in joint.items()},
            "pair_tv":[[list(p),str(v)] for p,v in distances.items()],
            "worst_tv":str(key[0]),"mean_tv":str(key[1]),"cost":str(c),"harm":str(h),
            "best_single_worst_tv":str(best_single[0][0]) if best_single else None,
            "unseparated_pairs":[list(p) for p in sorted(unseparated)],
            "counts":counts,"action_authorized":False,"candidate_set_completeness":"UNVERIFIED"}
    return {"status":"ALL_EFFECT_PAIRS_DISTINGUISHABLE" if key[0]>0 else "PARTIAL_DISTINGUISHABILITY",
            "selected":record,"sha256":digest(record),"counts":counts,"action_authorized":False}

def compare_observation(proposal,expected_digest,outcome):
    """Compare frozen predictions; exact zero support is not a noisy p-value."""
    r=proposal["selected"]
    if proposal["sha256"]!=expected_digest or digest(r)!=expected_digest:
        raise ValueError("Frozen design digest mismatch")
    def freeze(x):return tuple(map(freeze,x)) if isinstance(x,(tuple,list)) else x
    o=freeze(outcome)
    domains=dict(r["models"][0]["endogenous"])
    if len(o)!=len(r["designs"]):raise ValueError("Portfolio outcome mismatch")
    for batch,d in zip(o,r["designs"]):
        if len(batch)!=d["samples"] or any(len(row)!=len(d["query"]) or any(
               type(v) not in (int,str) or v not in domains[k] for k,v in zip(d["query"],row)) for row in batch):
            raise ValueError("Malformed generated measurement")
    weights={i:dict((freeze(x),F(p)) for x,p in rows).get(o,F(0)) for i,rows in r["predictions"].items()}
    survivors=[i for i,p in weights.items() if p>0]
    return {"status":"CLASS_REVIEW_REQUIRED" if not survivors else "PREDICTION_SUPPORT_COMPARED",
            "likelihoods":{i:str(p) for i,p in weights.items()},"zero_support_models":[i for i in weights if i not in survivors],
            "remaining_effects":sorted({r["effects"][i] for i in survivors},key=F),
            "causal_truth":"NOT_ESTABLISHED","action_authorized":False}
