"""Bounded likelihood-trained SCM rivals, with a frozen fresh-data comparison."""
import hashlib,json
from fractions import Fraction as F
from itertools import permutations,product
from math import prod
from causal_scm import FiniteSCM
from experiment_design import exact,nonnegative,likelihoods
from noisy_research import monitor

SCHEMA="ARIO_208_PREDICTIVE_REVISION_V1"

def digest(record):
    return hashlib.sha256(json.dumps(record,sort_keys=True,separators=(",",":"),
                                     ensure_ascii=True,allow_nan=False).encode("ascii")).hexdigest()

def model_record(m):
    # Limited domains: exact binary integers or categorical strings.
    for domain in (*m.endogenous_domains.values(),*m.exogenous_domains.values()):
        if any(type(v) not in (int,str) for v in domain):
            raise ValueError("Unsupported domain value")
    return {"id":m.model_id,"endogenous":list(m.endogenous_domains.items()),
            "exogenous":list(m.exogenous_domains.items()),
            "mass":[[list(row),str(F(p))] for row,p in sorted(m.exogenous_distribution.items(),key=lambda x:repr(x[0]))],
            "equations":[[name,list(eq.parents),[[list(row),v] for row,v in sorted(eq.table.items(),key=lambda x:repr(x[0]))]]
                         for name,eq in sorted(m.equations.items())]}

def _validate_events(events):
    if any(type(e) is not tuple or len(e)!=3 or type(e[0]) is not str or not e[0]
           or type(e[1]) is not str or type(e[2]) is not tuple for e in events):
        raise ValueError("Expected (unique sample-batch ID, design ID, tuple outcome)")
    if len({e[0] for e in events})!=len(events):
        raise ValueError("Repeated observation ID")

def _law(m,d):
    return likelihoods((m,),d)[m.model_id]

def _score(m,ds,events):
    return prod((_law(m,ds[did]).get(o,F(0)) for _,did,o in events),start=F(1))

def _candidates(seed,variables,observed):
    """One bounded probability-mass transfer inside a factual stratum.

    Preserves equations and exact observed law, can change counterfactuals.
    Zero-weight receiving states are allowed; no claim of exhaustive search.
    """
    rows=tuple(sorted(seed.exogenous_distribution,key=repr))
    strata={}
    for row in rows:
        point=FiniteSCM(seed.model_id,seed.endogenous_domains,seed.exogenous_domains,
                        {r:F(r==row) for r in rows},seed.equations)
        strata[row]=next(iter(point.distribution(variables)))
    for a,b in permutations(rows,2):
        if strata[a]!=strata[b] or not seed.exogenous_distribution[a]:
            continue
        for share in (F(1,4),F(1,2),F(3,4),F(1)):
            law=dict(seed.exogenous_distribution)
            delta=law[a]*share
            law[a]-=delta;law[b]+=delta
            edit={"seed":seed.model_id,"donor":list(a),"receiver":list(b),"share":str(share)}
            m=FiniteSCM("rival_"+digest(edit),seed.endogenous_domains,
                        seed.exogenous_domains,law,seed.equations)
            if m.distribution(variables)!=observed:
                raise AssertionError("Factual preservation failed")
            yield m,edit

def prepare(models,variables,observed,designs,training,holdout_designs,
            cost_budget,harm_budget,alpha=F(1,20),*,candidate_factory=None):
    """Freeze ONE candidate and validation schedule before holdout outcomes.

    Model class, training start and monitor alpha must have been declared in
    advance. Training is permitted to choose candidate and holdout schedule.
    The holdout must consist of genuinely fresh independent units.
    """
    models,variables,designs,training,holdout_designs=map(tuple,(models,variables,designs,training,holdout_designs))
    alpha=exact(alpha);cb,hb=map(nonnegative,(cost_budget,harm_budget))
    if not 0<alpha<1 or not 1<=len(models)<=4 or not 1<=len(training)<=8 or not 1<=len(holdout_designs)<=8:
        raise ValueError("Revision scope exceeded")
    if not variables or len(set(variables))!=len(variables) or len(designs)>8:
        raise ValueError("Invalid observed variables/design scope")
    _validate_events(training)
    ds={d.design_id:d for d in designs}
    if len(ds)!=len(designs) or len({m.model_id for m in models})!=len(models):
        raise ValueError("Duplicate model/design")
    observed={tuple(r):exact(p) for r,p in observed.items() if p}
    if sum(observed.values())!=1 or min(observed.values())<0:
        raise ValueError("Invalid factual law")
    for m in models:
        m.validate();model_record(m)
        if len(m.exogenous_distribution)>16 or m.distribution(variables)!=observed:
            raise ValueError("Model scope/factual mismatch")
    report=monitor(models,designs,[(did,o) for _,did,o in training],alpha,cb,hb)
    if report["status"]!="MODEL_CLASS_REVIEW_REQUIRED":
        return {"status":"RETAIN_INCUMBENTS_NO_STATISTICAL_TRIGGER","action_authorized":False}
    c,h=report["remaining_cost"],report["remaining_harm"]
    for did in holdout_designs:
        if did not in ds:raise ValueError("Unknown validation design")
        d=ds[did]
        if d.feasibility!="SYNTHETIC_FEASIBLE" or d.harm is None or d.cost>c or d.harm>h:
            raise ValueError("Validation budget/feasibility failure")
        c-=d.cost;h-=d.harm
    old_scores={m.model_id:_score(m,ds,training) for m in models}
    best=None;n=0
    for seed in sorted(models,key=lambda m:m.model_id):
        for m,edit in (candidate_factory or _candidates)(seed,variables,observed):
            n+=1
            if n>4096:raise ValueError("Search budget exhausted")
            m.validate()
            if m.endogenous_domains!=seed.endogenous_domains or m.distribution(variables)!=observed:
                raise ValueError("Candidate changed factual law or domains")
            score=_score(m,ds,training)
            family_rank={"mass":0,"mechanism":1,"shared_latent":2}
            simpler=(candidate_factory is not None and best is not None and score==best[0]
                     and family_rank.get(edit.get("family"),3)<family_rank.get(best[2].get("family"),3))
            if score>max(old_scores.values()) and (best is None or score>best[0] or simpler):
                best=(score,m,edit)
    if best is None:
        return {"status":"NO_TRAINING_IMPROVEMENT_RETAIN_INCUMBENTS",
                "candidates_examined":n,"action_authorized":False}
    train_score,candidate,edit=best
    def forecast(m):
        return {did:[[list(map(list,o)),str(p)] for o,p in sorted(_law(m,ds[did]).items(),key=lambda x:repr(x[0]))]
                for did in sorted(set(holdout_designs))}
    domains={did:prod(len(models[0].endogenous_domains[v]) for v in ds[did].query)**ds[did].samples
             for did in set(holdout_designs)}
    record={"schema":SCHEMA,"candidate":model_record(candidate),"incumbents":[model_record(m) for m in models],
            "edit":edit,"training":[[sid,did,list(map(list,o))] for sid,did,o in training],
            "training_scores":{**{i:str(p) for i,p in old_scores.items()},"candidate":str(train_score)},
            "holdout_designs":list(holdout_designs),"alpha":str(alpha),
            "candidate_forecast":forecast(candidate),
            "incumbent_forecasts":{m.model_id:forecast(m) for m in models},
            "outcome_domain_sizes":domains,
            "design_contracts":{did:{"query":list(ds[did].query),"intervention":list(map(list,ds[did].intervention)),
                                      "samples":ds[did].samples,"cost":str(ds[did].cost),"harm":str(ds[did].harm)}
                                for did in sorted(set(holdout_designs)|{d for _,d,_ in training})},
            "remaining_cost_after_validation":str(c),"remaining_harm_after_validation":str(h),
            "candidate_effect":str(candidate.risk_difference("X","Y")),
            "incumbent_effects":{m.model_id:str(m.risk_difference("X","Y")) for m in models},
            "candidates_examined":n,"action_authorized":False}
    # JSON round-trip prevents tuple/list ambiguity in persisted records.
    record=json.loads(json.dumps(record))
    return {"status":"CANDIDATE_FROZEN_AWAITING_FRESH_EVIDENCE","record":record,
            "sha256":digest(record),"action_authorized":False}

def validate(proposal,expected_digest,holdout):
    """Never trains. Fixed schedule and one evaluation of the frozen candidate.

    Likelihood ratio vs each incumbent >=1/alpha is a conditional level-alpha
    rejection of the fixed old class, assuming fresh independent holdout.
    Additional uniform-baseline superiority and candidate adequacy gates
    cannot increase false promotion probability. No claim of causal truth.
    """
    r=proposal["record"]
    if r["schema"]!=SCHEMA or proposal["sha256"]!=expected_digest or digest(r)!=expected_digest:
        raise ValueError("Proposal does not match frozen digest")
    holdout=tuple(holdout);_validate_events(holdout)
    if tuple(did for _,did,_ in holdout)!=tuple(r["holdout_designs"]):
        raise ValueError("Validation schedule mismatch")
    if {sid for sid,_,_ in holdout}&{e[0] for e in r["training"]}:
        raise ValueError("Training sample ID reused")
    alpha=F(r["alpha"])
    def prob(forecast,did,o):
        return dict((tuple(map(tuple,row)),F(p)) for row,p in forecast[did]).get(o,F(0))
    candidate=F(1);old={i:F(1) for i in r["incumbent_forecasts"]};uniform=F(1)
    rejected=False
    # Validate outcomes against declared domain, including possible zero-law rows.
    domains=dict(r["candidate"]["endogenous"])
    for _,did,o in holdout:
        d=r["design_contracts"][did]
        if len(o)!=d["samples"] or any(len(row)!=len(d["query"]) or
            any(type(v) not in (int,str) or v not in domains[name] for name,v in zip(d["query"],row)) for row in o):
            raise ValueError("Malformed holdout observation")
        candidate*=prob(r["candidate_forecast"],did,o)
        uniform/=r["outcome_domain_sizes"][did]
        for i,f in r["incumbent_forecasts"].items():
            old[i]*=prob(f,did,o)
        if candidate==0 or uniform*alpha>=candidate:
            rejected=True
    improved=candidate>max(old.values())
    strong=candidate>0 and all(candidate*alpha>=p for p in old.values())
    accepted=improved and strong and candidate>uniform and not rejected
    return {"status":"PREDICTIVE_REPLACEMENT_SUPPORTED" if accepted else "RETAIN_INCUMBENTS_REVIEW_UNRESOLVED",
            "selected_model":r["candidate"]["id"] if accepted else None,
            "proposal_sha256":expected_digest,"candidate_likelihood":str(candidate),
            "incumbent_likelihoods":{i:str(p) for i,p in old.items()},
            "uniform_likelihood":str(uniform),"strict_improvement":improved,
            "class_rejection_threshold_met":strong,"candidate_rejected":rejected,
            "validation_ids":[sid for sid,_,_ in holdout],
            "causal_truth":"NOT_ESTABLISHED","independence":"DECLARED_NOT_AUTHENTICATED",
            "action_authorized":False}
