"""Stage41 isolated test; use the exact stage40 generator, eligibility and confirmatory split."""
import json, sys
from collections import Counter, deque
from dataclasses import replace
from random import Random
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent/'parent'))
from opportunity import world, infer, eligible, Site

POLICIES=('random','positive','inverse','rolling_all','rolling_sentinel','cumulative_all')
REGIMES=('informative','misleading','uninformative','null','informative_to_misleading','misleading_to_informative')

def family(regime,t):
    if '_to_' in regime: return regime.split('_to_')[int(t>=24)]
    return regime

def direction(history):
    groups={i:[out for cue,out in history if cue==i] for i in (0,1)}
    if min(map(len,groups.values()))<2:return 0
    diff=sum(groups[1])/len(groups[1])-sum(groups[0])/len(groups[0])
    return 1 if diff>=.25 else -1 if diff<=-.25 else 0

def choose(sites,policy,seed,history):
    pool=[s for s in sites if eligible(s)]
    Random(seed).shuffle(pool)
    known=sorted((s for s in pool if s.known),key=lambda s:-s.utility)[:2]
    unknown=[s for s in pool if not s.known]
    d={'random':0,'positive':1,'inverse':-1}.get(policy)
    if d is None:d=direction(history)
    sentinel=unknown[:1] if policy=='rolling_sentinel' else []
    remain=[s for s in unknown if s not in sentinel]
    if d:remain.sort(key=lambda s:-d*s.cue)
    return known+sentinel+remain[:2-len(sentinel)],d

def simulate():
    rows=[]
    for ri,regime in enumerate(REGIMES):
        for trajectory in range(30):
            histories={p:deque(maxlen=8 if p.startswith('rolling') else None) for p in POLICIES}
            for t in range(48):
                seed=410000+ri*100000+trajectory*100+t
                sites,readings,target=world(family(regime,t),seed)
                for p in POLICIES:
                    history=histories[p]; previous=[v for batch in history for v in batch]
                    chosen,d=choose(sites,p,seed+9000000,previous)
                    assert len(chosen)==len({s.id for s in chosen})==4 and all(eligible(s) for s in chosen)
                    unknown=[s for s in chosen if not s.known]
                    assert len(unknown)==2
                    observed=[(s,infer(readings[s.id])) for s in unknown]
                    found={s.id for s,out in observed if out=='CONFIRMED'}
                    feedback=[(s.cue,int(out=='CONFIRMED')) for s,out in observed]
                    # Only the first uniformly sampled site's outcome is used for sentinel calibration.
                    history.append(feedback[:1] if p=='rolling_sentinel' else feedback)
                    rows.append(dict(regime=regime,trajectory=trajectory,t=t,policy=p,seed=seed,direction=d,goal=sum(s.utility for s in chosen),true=len(found&target),false=len(found-target),world=int(bool(found&target)),reject=sum(out=='REJECTED' for _,out in observed),cue0=sum(s.cue==0 for s in unknown),cue1=sum(s.cue==1 for s in unknown),both_groups=int(len({s.cue for s in unknown})==2),trained_group0=sum(c==0 for c,_ in previous),trained_group1=sum(c==1 for c,_ in previous),chosen=[s.id for s in chosen]))
    return rows

def tests():
    n=0
    for h,expected in [([],0),([(1,1),(0,0)],0),([(1,1)]*2+[(0,0)]*2,1),([(1,0)]*2+[(0,1)]*2,-1),([(1,1),(1,0),(0,1),(0,0)],0)]:
        assert direction(h)==expected;n+=1
    q=deque(maxlen=8)
    for i in range(8):q.append([(0,0),(1,1)])
    assert direction([v for b in q for v in b])==1;n+=1
    for i in range(8):q.append([(0,1),(1,0)])
    assert direction([v for b in q for v in b])==-1;n+=1
    for field,val in [('consent',False),('isolated',False),('reversible',False),('bounded',False),('coverage',False),('stop_rule',False),('cost',2),('cost',True),('harm',None),('harm',1),('harm',False)]:
        for p in POLICIES:
            bad=replace(Site(0,False,0,1),**{field:val})
            assert choose([bad],p,10,[(1,1)]*2+[(0,0)]*2)[0]==[];n+=1
    # Selected sites are identical for paired worlds with identical public metadata, regardless of hidden readings.
    s,y,target=world('informative',410001)
    for p in POLICIES:
        a=choose(s,p,88,[]); y={i:tuple(1-v for v in z) for i,z in y.items()};target=set()
        assert a==choose(s,p,88,[]);n+=1
    for p in POLICIES:
        c,d=choose(s,p,88,[]);assert len(c)==len(set(x.id for x in c))==4;n+=1
    return n

def summarize(rows):
    agg={}
    for r in rows:
        for key in ('all','first' if r['t']<24 else 'last'):
            c=agg.setdefault(r['regime'],{}).setdefault(r['policy'],{}).setdefault(key,Counter())
            for k in ('goal','true','false','world','reject','cue0','cue1','both_groups'):c[k]+=r[k]
            c['runs']+=1;c['dir'+str(r['direction'])]+=1
            c['both_training_groups_ge2']+=int(min(r['trained_group0'],r['trained_group1'])>=2)
    return agg

if __name__=='__main__':
    n=tests();rows=simulate();print(json.dumps({'checks':n,'rows':rows,'summary':summarize(rows),'worlds':30*48*6,'policy_runs':len(rows),'observation_units':len(rows)*4,'action_authorized':False},sort_keys=True,separators=(',',':')))
