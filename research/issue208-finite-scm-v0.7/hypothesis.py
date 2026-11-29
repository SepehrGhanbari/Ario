"""Bounded constructive SCM revision; no empirical inference or execution authority."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations, product
from causal_scm import FiniteSCM, StructuralEquation as Eq
from experiment_design import Design, likelihoods, tv, nonnegative


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    query: tuple
    intervention: tuple
    # Exactly one of population law or positive-support event.
    population: dict | None = None
    event: tuple | None = None


def validate_evidence(e, model):
    if not e.evidence_id or not e.query or len(set(e.query)) != len(e.query):
        raise ValueError("Invalid evidence identity or query")
    if (e.population is None) == (e.event is None):
        raise ValueError("Declare exactly one evidence type")
    if not set(e.query) <= set(model.endogenous_domains):
        raise ValueError("Unknown evidence variable")
    if len(dict(e.intervention)) != len(e.intervention):
        raise ValueError("Duplicate intervention")
    for v,x in e.intervention:
        if v not in model.endogenous_domains or x not in model.endogenous_domains[v]:
            raise ValueError("Invalid intervention")
    def row_ok(row):
        return (type(row) is tuple and len(row)==len(e.query) and
                all(x in model.endogenous_domains[v] for v,x in zip(e.query,row)))
    if e.population is not None:
        if any(not row_ok(r) or type(p) not in (int,F) or p<0
               for r,p in e.population.items()) or sum(e.population.values())!=1:
            raise ValueError("Invalid exact population law")
    elif not row_ok(e.event):
        raise ValueError("Invalid support event")


def mismatches(model, evidence):
    failed=[]
    for e in evidence:
        validate_evidence(e,model)
        law=model.distribution(e.query,dict(e.intervention))
        if e.population is not None:
            ok=law=={r:F(p) for r,p in e.population.items() if p}
        else:
            ok=law.get(e.event,F(0))>0
        if not ok:
            failed.append(e.evidence_id)
    return failed


def _edits(seed,target):
    eq=seed.equations[target]
    choices=[None]+sorted(set(seed.endogenous_domains)|set(seed.exogenous_domains))
    h="__REVISION_NOISE__"
    while h in seed.endogenous_domains or h in seed.exogenous_domains:
        h+="_"
    for parent in choices:
        if parent is not None and (parent==target or parent in eq.parents):
            continue
        parents=eq.parents+((parent,) if parent is not None else ())
        # A parent descended from target would create a cycle.
        if parent in seed.endogenous_domains:
            seen={target}
            while True:
                nxt=seen|{v for v,e in seed.equations.items() if set(e.parents)&seen}
                if nxt==seen:
                    break
                seen=nxt
            if parent in seen:
                continue
        rows=tuple(product(*[seed._domain(v) for v in parents]))
        base={r:eq.table[r[:len(eq.parents)]] for r in rows}
        for k in (1,2):
            for changed in combinations(rows,k):
                changed=set(changed)
                for q in (None,F(1,4),F(1,2),F(3,4)):
                    if q is None:
                        table={r:int(v)^int(r in changed) for r,v in base.items()}
                        ps=parents
                        exo=dict(seed.exogenous_domains)
                        law=dict(seed.exogenous_distribution)
                    else:
                        ps=parents+(h,)
                        table={r+(b,):int(v)^int(b==1 and r in changed)
                               for r,v in base.items() for b in (0,1)}
                        exo={**seed.exogenous_domains,h:(0,1)}
                        law={s+(b,):F(p)*(q if b else 1-q)
                             for s,p in seed.exogenous_distribution.items() for b in (0,1)}
                    # Reject syntactically added parents with no functional effect.
                    if parent is not None:
                        j=len(eq.parents)
                        if not any(table[r]!=table[r[:j]+(1-r[j],)+r[j+1:]] for r in table):
                            continue
                    new_eq={**seed.equations,target:Eq(target,ps,table)}
                    provenance={"seed":seed.model_id,"target":target,
                                "added_parent":parent,"flipped_rows":tuple(sorted(changed)),
                                "latent_gate_probability":q}
                    yield new_eq,exo,law,provenance


def _coverage(evidence):
    return tuple(sorted((tuple(sorted(e.query)),tuple(sorted(e.intervention)))
                        for e in evidence if e.population is not None))


def _covered(query,intervention,coverage):
    return any(set(query)<=set(q) and tuple(sorted(intervention))==i
               for q,i in coverage)


def revise(seeds,evidence,target="Y"):
    """Search the entire declared one-equation edit grammar when all seeds fail."""
    seeds,evidence=tuple(seeds),tuple(evidence)
    if not 1<=len(seeds)<=4 or not 1<=len(evidence)<=16:
        raise ValueError("Seed/evidence count outside bounded grammar")
    if len({s.model_id for s in seeds})!=len(seeds) or len({e.evidence_id for e in evidence})!=len(evidence):
        raise ValueError("Duplicate seed or evidence identity")
    reference=seeds[0].endogenous_domains
    for s in seeds:
        s.validate()
        if s.endogenous_domains!=reference or target not in reference:
            raise ValueError("Incompatible seed domains or target")
        if not 1<=len(reference)<=4 or len(s.exogenous_domains)>4 or len(s.equations[target].parents)>2:
            raise ValueError("Seed exceeds bounded grammar")
        if any(tuple(d)!=(0,1) for d in (*reference.values(),*s.exogenous_domains.values())):
            raise ValueError("Only ordered binary domains are supported")
    for e in evidence:
        validate_evidence(e,seeds[0])
    metadata={"training_ids":tuple(sorted(e.evidence_id for e in evidence)),
              "training_coverage":_coverage(evidence)}
    failures={s.model_id:mismatches(s,evidence) for s in seeds}
    surviving=[{"model":s,"edit":None} for s in seeds if not failures[s.model_id]]
    tested=0
    if surviving:
        status="EXISTING_MODELS_COMPATIBLE"
    else:
        used={s.model_id for s in seeds}
        for s in sorted(seeds,key=lambda m:m.model_id):
            for eq,exo,law,edit in _edits(s,target):
                tested+=1
                if tested>4096:
                    # No partial claim of exhaustive grammar coverage.
                    return {"status":"SEARCH_BUDGET_EXHAUSTED","survivors":[],
                            "tested":tested-1,"seed_failures":failures,**metadata,
                            "candidate_set_completeness":"UNVERIFIED","action_authorized":False}
                name=f"revision-{tested}"
                while name in used:
                    name+="_"
                used.add(name)
                m=FiniteSCM(name,reference,exo,law,eq)
                if not mismatches(m,evidence):
                    surviving.append({"model":m,"edit":edit})
        status="NEW_HYPOTHESES_COMPATIBLE" if surviving else "NO_COMPATIBLE_HYPOTHESIS_IN_GRAMMAR"
    return {"status":status,"survivors":surviving,"tested":tested,
            "seed_failures":failures,**metadata,"candidate_set_completeness":"UNVERIFIED",
            "action_authorized":False}


def validate_holdout(result, holdout):
    """Evaluate frozen candidates against fresh evidence; never refit."""
    holdout=tuple(holdout)
    if not holdout:
        raise ValueError("Holdout required")
    ids=[e.evidence_id for e in holdout]
    if len(set(ids))!=len(ids) or set(ids)&set(result["training_ids"]):
        raise ValueError("Holdout identity reused")
    if any(_covered(e.query,e.intervention,result["training_coverage"]) for e in holdout):
        raise ValueError("Holdout law already covered by training")
    return {r["model"].model_id:mismatches(r["model"],holdout)
            for r in result["survivors"]}


def rank_tests(result,designs,training,cost_budget,harm_budget):
    """Prior-free worst-pair TV across distinct ATEs, then best-pair TV.
    Positive max but zero min means partial separation only. Not EVSI.
    """
    models=tuple(r["model"] for r in result["survivors"])
    designs=tuple(designs)
    if len(designs)>8 or len({d.design_id for d in designs})!=len(designs):
        raise ValueError("Invalid design menu")
    cb,hb=map(nonnegative,(cost_budget,harm_budget))
    if not models:
        return {"selected":None,"status":"NO_COMPATIBLE_MODELS","rows":[],"action_authorized":False}
    training=tuple(training)
    if (tuple(sorted(e.evidence_id for e in training))!=result["training_ids"]
            or _coverage(training)!=result["training_coverage"]):
        raise ValueError("Training coverage does not match revision")
    if len(models)>128:
        return {"selected":None,"status":"RANKING_BUDGET_EXHAUSTED",
                "rows":[],"action_authorized":False}
    effects={m.model_id:m.risk_difference("X","Y") for m in models}
    pairs=[(a,b) for a,b in combinations(effects,2) if effects[a]!=effects[b]]
    if not pairs:
        return {"selected":None,"status":"NO_EFFECT_DISAGREEMENT_WITHIN_SET","rows":[],"action_authorized":False}
    rows=[]
    for d in designs:
        if d.samples!=1:
            raise ValueError("Only one fresh unit per candidate test supported")
        laws=likelihoods(models,d)
        reasons=[]
        if _covered(d.query,d.intervention,result["training_coverage"]):
            reasons.append("POPULATION_LAW_ALREADY_GIVEN")
        if d.feasibility!="SYNTHETIC_FEASIBLE":
            reasons.append("FEASIBILITY_NOT_ESTABLISHED")
        if d.harm is None:
            reasons.append("HARM_UNKNOWN")
        elif d.harm>hb:
            reasons.append("HARM_BUDGET_EXCEEDED")
        if d.cost>cb:
            reasons.append("COST_BUDGET_EXCEEDED")
        distances=[tv(laws[a],laws[b]) for a,b in pairs]
        rows.append({"id":d.design_id,"min_tv":min(distances),"max_tv":max(distances),
                     "cost":d.cost,"harm":d.harm,"reasons":reasons})
    best=min((r for r in rows if not r["reasons"] and r["max_tv"]>0),
             key=lambda r:(-r["min_tv"],-r["max_tv"],r["harm"],r["cost"],r["id"]),
             default=None)
    return {"selected":best["id"] if best else None,
            "status":("ALL_EFFECT_DISAGREEMENT_PAIRS_SEPARATED" if best["min_tv"]>0 else
                      "PARTIAL_PAIR_SEPARATION") if best else "NO_DISCRIMINATING_ELIGIBLE_TEST",
            "rows":rows,"action_authorized":False}
