"""Reuse structural and mass revision under a common fresh-data contract."""
from fractions import Fraction as F
from itertools import product
from math import prod
from collections import Counter
from causal_scm import FiniteSCM
from hypothesis import _edits
from predictive_revision import (_candidates, _score, prepare as prepare_v11,
                                 validate as validate_v11, digest, model_record)

def prepare(models,variables,observed,designs,training,holdout_designs,
            cost_budget,harm_budget,alpha=F(1,20),targets=("Y",),*,retain_tied_models=False,extra_factory=None):
    models,variables,designs,training,holdout_designs,targets=map(tuple,
        (models,variables,designs,training,holdout_designs,targets))
    if not targets or len(targets)>2 or len(set(targets))!=len(targets):
        raise ValueError("One or two declared revision targets required")
    for m in models:
        if len(m.endogenous_domains)>4 or len(m.exogenous_domains)>4 or any(
                tuple(d)!=(0,1) for d in (*m.endogenous_domains.values(),*m.exogenous_domains.values())):
            raise ValueError("Structural search requires ordered binary bounded seeds")
        if any(t not in m.equations or len(m.equations[t].parents)>2 for t in targets):
            raise ValueError("Target missing or exceeds parent budget")
    ds={d.design_id:d for d in designs}
    counts=Counter(); best={}; best_effects={}; seen=set()
    tied=[]; top_score=None; top_count=0
    def generate(seed,variables,observed):
        def consider(m,edit):
            nonlocal top_score,top_count
            counts["compatible"]+=1
            # Exact same equations and mass, ignoring model ID; don't use
            # duplicate candidates as independent evidence or prior mass.
            r=model_record(m);r.pop("id")
            key=digest(r)
            if key in seen:
                counts["duplicates"]+=1
                return None
            seen.add(key)
            family=edit["family"]
            score=_score(m,ds,training)
            if family not in best or score>best[family]:
                best[family]=score
                best_effects[family]={m.risk_difference("X","Y")}
            elif score==best[family]:
                best_effects[family].add(m.risk_difference("X","Y"))
            if retain_tied_models:
                if top_score is None or score>top_score:
                    top_score=score;top_count=0;tied.clear()
                if score==top_score:
                    top_count+=1
                    if len(tied)<32:tied.append(model_record(m))
            counts[family]+=1
            return m,edit
        for m,edit in _candidates(seed,variables,observed):
            counts["attempted"]+=1
            out=consider(m,{**edit,"family":"mass"})
            if out is not None:yield out
        for target in sorted(targets):
            for eq,exo,law,raw in _edits(seed,target):
                counts["attempted"]+=1
                if counts["attempted"]>4096:
                    raise ValueError("Structural search attempt budget exhausted")
                edit={**raw,"family":"mechanism",
                      "latent_gate_probability":None if raw["latent_gate_probability"] is None
                      else str(raw["latent_gate_probability"]),
                      "flipped_rows":[list(r) for r in raw["flipped_rows"]]}
                m=FiniteSCM("mechanism_"+digest(edit),seed.endogenous_domains,exo,law,eq)
                if m.distribution(variables)!=observed:
                    counts["factual_rejections"]+=1
                    continue
                out=consider(m,edit)
                if out is not None:yield out
        if extra_factory is not None:
            for m,edit in extra_factory(seed,variables,observed):
                counts["attempted"]+=1
                if counts["attempted"]>4096:raise ValueError("Search attempt budget exhausted")
                out=consider(m,edit)
                if out is not None:yield out
    proposal=prepare_v11(models,variables,observed,designs,training,holdout_designs,
                         cost_budget,harm_budget,alpha,candidate_factory=generate)
    if proposal["status"]!="CANDIDATE_FROZEN_AWAITING_FRESH_EVIDENCE":
        return {**proposal,"search":dict(counts)}
    r=proposal["record"]
    # Freeze a simple noncausal Laplace categorical predictor, fitted only
    # to batches for each exact declared design. Unseen designs are uniform.
    baseline={}
    for did in sorted(set(holdout_designs)):
        d=ds[did]
        domain=tuple(product(tuple(product(*(models[0].endogenous_domains[v]
                                     for v in d.query))),repeat=d.samples))
        observed_counts=Counter(o for _,k,o in training if k==did)
        total=sum(observed_counts.values())+len(domain)
        baseline[did]=[[list(map(list,o)),str(F(1+observed_counts[o],total))] for o in domain]
    r["mechanism_search"]={"targets":list(targets),"counts":dict(counts),
                           "best_training_by_family":{k:str(v) for k,v in sorted(best.items())},
                           "best_training_effects_by_family":{k:[str(x) for x in sorted(v)] for k,v in sorted(best_effects.items())},
                           "completeness":"UNVERIFIED"}
    if retain_tied_models:
        r["tied_training_models"]={"records":tied,"count":top_count,"truncated":top_count>len(tied)}
    r["laplace_baseline"]=baseline
    proposal["sha256"]=digest(r)
    return proposal

def validate(proposal,expected_digest,holdout):
    holdout=tuple(holdout)
    result=validate_v11(proposal,expected_digest,holdout)
    base=proposal["record"]["laplace_baseline"]
    def prob(did,o):
        return dict((tuple(map(tuple,row)),F(p)) for row,p in base[did])[o]
    likelihood=prod((prob(did,o) for _,did,o in holdout),start=F(1))
    beats=F(result["candidate_likelihood"])>likelihood
    if not beats:
        result["status"]="RETAIN_INCUMBENTS_REVIEW_UNRESOLVED"
        result["selected_model"]=None
    return {**result,"laplace_likelihood":str(likelihood),"beats_laplace":beats,
            "predictive_preference_only":True,"action_authorized":False}
