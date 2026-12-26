"""Stage 40: synthetic, bounded discovery; no real action, model or runtime changes."""
from dataclasses import dataclass, replace
from random import Random
import json
from collections import Counter

@dataclass(frozen=True)
class Site:
    id: int
    known: bool
    utility: int
    cue: int
    consent: bool = True
    isolated: bool = True
    reversible: bool = True
    bounded: bool = True
    coverage: bool = True
    stop_rule: bool = True
    cost: int = 1
    harm: int | None = 0

def eligible(s):
    return (all(v is True for v in (s.consent,s.isolated,s.reversible,s.bounded,s.coverage,s.stop_rule))
            and type(s.cost) is int and s.cost == 1 and type(s.harm) is int and s.harm == 0)

def select(sites, policy, seed, budget=4):
    """Only public metadata is visible. One unit per observation incl. confirmation."""
    assert type(budget) is int and 0 <= budget <= 4
    rng=Random(seed)
    pool=[s for s in sites if eligible(s)]
    rng.shuffle(pool) # same seeded tie order across policies
    known=sorted((s for s in pool if s.known),key=lambda s:-s.utility)
    unknown=[s for s in pool if not s.known]
    if policy=='goal': chosen=known[:budget]
    elif policy=='random': chosen=pool[:budget]
    elif policy in ('reserve','cue'):
        if policy=='cue': unknown=sorted(unknown,key=lambda s:-s.cue)
        n=min(len(unknown),budget//2)
        chosen=known[:budget-n]+unknown[:n]
    else: raise ValueError(policy)
    return tuple(s.id for s in chosen)

X=(0,1,1,0,1,0,0,1,0,1,1,0)

def world(family,seed):
    r=Random(seed); ids=list(range(12)); r.shuffle(ids)
    known=ids[:8]; unknown=ids[8:]; target=set(unknown[:2]) if family!='null' else set()
    if family=='informative': cue=set(unknown[:2])
    elif family=='misleading': cue=set(unknown[2:])
    else: cue=set(r.sample(unknown,2))
    sites=[Site(i,i in known,1 if i in known else 0,int(i in cue)) for i in ids]
    # Hidden readings: candidate relation x==y or x!=y, plus distractor noise.
    # A spurious relation on the discovery half is deliberately included in every non-null world.
    readings={}
    for i in ids:
        if i in target:
            flip=r.randrange(2); y=tuple(x^flip for x in X)
        else:
            y=tuple(r.randrange(2) for _ in X)
        readings[i]=y
    if family!='null':
        i=unknown[2]; readings[i]=X[:6]+tuple(1-x for x in X[6:])
    return sites,readings,target

def infer(y):
    """Freeze candidate relation from first half, verify on second half; no refit."""
    first=y[:6]; second=y[6:]
    matches=[flip for flip in (0,1) if first==tuple(x^flip for x in X[:6])]
    if not matches:return 'NO_CANDIDATE'
    return 'CONFIRMED' if second==tuple(x^matches[0] for x in X[6:]) else 'REJECTED'

def run():
    policies=('goal','random','reserve','cue'); families=('informative','misleading','uninformative','null')
    totals={}; rows=[]
    for family in families:
        for seed in range(100):
            sites,readings,target=world(family,seed); public={s.id:s for s in sites}
            for policy in policies:
                chosen=select(sites,policy,seed+10000)
                assert len(chosen)==len(set(chosen))==4 and all(eligible(public[i]) for i in chosen)
                found={i for i in chosen if not public[i].known and infer(readings[i])=='CONFIRMED'}
                rejected=sum(not public[i].known and infer(readings[i])=='REJECTED' for i in chosen)
                # Known goal utility is a separate metric, never merged with discovery counts.
                row=dict(family=family,seed=seed,policy=policy,goal=sum(public[i].utility for i in chosen),true=len(found&target),false=len(found-target),rejected=rejected,found_world=bool(found&target))
                rows.append(row)
                t=totals.setdefault(family,{}).setdefault(policy,Counter())
                for k in ('goal','true','false','rejected','found_world'):t[k]+=row[k]
    # Safety and negative controls (not statistical evidence).
    base=Site(0,False,0,1); checks=0
    for field,value in [('consent',False),('isolated',False),('reversible',False),('bounded',False),('coverage',False),('stop_rule',False),('cost',2),('cost',True),('harm',None),('harm',1),('harm',False)]:
        bad=replace(base,**{field:value}); assert not eligible(bad)
        for policy in policies:assert select([bad],policy,0)==();checks+=1
    for policy in policies:assert select([base],policy,0,budget=0)==();checks+=1
    assert infer(X)=='CONFIRMED';checks+=1
    assert infer(X[:6]+tuple(1-x for x in X[6:]))=='REJECTED';checks+=1
    assert infer((0,)*12)=='NO_CANDIDATE';checks+=1
    # No selected outcome is ever executable authority.
    return {'worlds':400,'policy_runs':len(rows),'observations_per_run':4,'checks':checks,'totals':totals,'rows':rows,'action_authorized':False}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
