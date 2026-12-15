"""Stage46: authored rival SCMs, exact finite distributions, no runtime authority."""
import sys,json,hashlib
from pathlib import Path
from itertools import product,combinations
from collections import Counter
from random import Random
from dataclasses import replace
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent/'prior'))
from scope_probe import Site,eligible
ROSTER=tuple((d,s) for d in ('forward','reverse','common') for s in (0,1))
WORLDS=ROSTER+(('visible_extra',0),('blind_extra',0))
# context, forced X, forced Y; -1 denotes no intervention
OLD=(0,-1,-1)
Q=((0,0,-1),(0,1,-1),(0,-1,0),(0,-1,1),(1,-1,-1))
CHALLENGE=(1,0,-1); OUTSIDE=(1,1,-1)
POLICIES=('repeat','random','fixed','greedy','exact')
SITE=Site(0,False,0,0)

def distribution(model,q):
    d,s=model;c,dx,dy=q;out=Counter()
    for u in (0,1):
        if d=='reverse':
            y=u if dy==-1 else dy;x=y^(s*c) if dx==-1 else dx
        elif d=='common':
            x=u if dx==-1 else dx;y=u^(s*c) if dy==-1 else dy
        else:
            x=u if dx==-1 else dx
            y=x^(s*c) if dy==-1 else dy
            if dy==-1 and d=='visible_extra':y^=c*(1-x)*u
            if dy==-1 and d=='blind_extra':y^=c*x*(1-u)
        out[x,y]+=1
    return tuple(out[x,y] for x,y in product((0,1),repeat=2))

def groups(qs):
    c=Counter(tuple(distribution(m,q) for q in qs) for m in ROSTER)
    return max(c.values()),-len(c)

def choose(policy,seed,site=SITE):
    if not eligible(site):return ()
    pool=list(Q);Random(seed).shuffle(pool)
    if policy=='repeat':return (OLD,)*3
    if policy=='random':return tuple(pool[:3])
    if policy=='fixed':return (Q[0],Q[2],Q[4])
    if policy=='exact':return min(combinations(pool,3),key=groups)
    if policy!='greedy':raise ValueError(policy)
    chosen=[]
    for _ in range(3):
        q=min(pool,key=lambda q:groups(chosen+[q]));chosen.append(q);pool.remove(q)
    return tuple(chosen)

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def seal(qs):
    if len(qs)!=3 or (qs!=(OLD,)*3 and (len(set(qs))!=3 or any(q not in Q for q in qs))):raise ValueError('plan')
    rec={'prior':(OLD,distribution(ROSTER[0],OLD)),'roster':ROSTER,'questions':qs,'challenge':CHALLENGE}
    return rec,digest(rec)

def evaluate(plan,sha,world,loss=False,site=SITE):
    if not eligible(site):raise ValueError('ineligible')
    if digest(plan)!=sha or seal(plan['questions'])[1]!=sha:raise ValueError('plan mismatch')
    survivors=list(ROSTER);rows=[]
    for i,q in enumerate(plan['questions']):
        v=None if loss and i==0 else distribution(world,q);rows.append((q,v))
        if v is not None:survivors=[m for m in survivors if distribution(m,q)==v]
    # Charge the same held-out read for every policy, but never use it to refit/select.
    h=distribution(world,CHALLENGE)
    if len(survivors)!=1:status='UNRESOLVED' if survivors else 'ROSTER_REJECTED'
    else:status='SUPPORTED_IN_ROSTER' if distribution(survivors[0],CHALLENGE)==h else 'CHALLENGE_REJECTED'
    supported=status=='SUPPORTED_IN_ROSTER'
    return {'status':status,'survivors':survivors,'rows':rows,'challenge':h,'valid':sum(v is not None for _,v in rows)+1,'correct':int(supported and survivors[0]==world),'false_global':int(supported and survivors[0]!=world),'causal_class_identified':int(bool(survivors) and len({m[0] for m in survivors})==1),'authority':False}

def tests():
    n=0
    assert len({distribution(m,OLD) for m in WORLDS})==1;n+=1
    for m in WORLDS:
        for q in (OLD,*Q,CHALLENGE,OUTSIDE):assert sum(distribution(m,q))==2;n+=1
    for m in ROSTER:
        rec,sha=seal(choose('fixed',0));assert evaluate(rec,sha,m)['correct']==1;n+=1
    for m in WORLDS[-2:]:
        assert all(distribution(m,q)==distribution(ROSTER[0],q) for q in (OLD,*Q));n+=1
    rec,sha=seal(choose('fixed',0))
    assert evaluate(rec,sha,WORLDS[-2])['status']=='CHALLENGE_REJECTED';n+=1
    assert evaluate(rec,sha,WORLDS[-1])['false_global']==1;n+=1
    assert distribution(WORLDS[-1],OUTSIDE)!=distribution(ROSTER[0],OUTSIDE);n+=1
    assert evaluate(rec,sha,ROSTER[0],True)['status']=='UNRESOLVED';n+=1
    for field,val in [('consent',False),('isolated',False),('reversible',False),('bounded',False),('coverage',False),('stop_rule',False),('cost',True),('harm',None),('harm',1)]:
        for p in POLICIES:assert choose(p,0,replace(SITE,**{field:val}))==();n+=1
    def raises(fn):
        try:fn()
        except ValueError:return
        raise AssertionError('expected rejection')
    raises(lambda:evaluate(rec,'bad',ROSTER[0]));n+=1
    raises(lambda:evaluate(rec,sha,ROSTER[0],site=replace(SITE,consent=False)));n+=1
    raises(lambda:seal((Q[0],)*3));n+=1
    raises(lambda:seal(Q[:2]));n+=1
    return n

def run():
    checks=tests();rows=[];summary={};plans=[]
    for seed in range(24):
        for p in POLICIES:
            qs=choose(p,460000+seed);rec,sha=seal(qs);plans.append({'seed':seed,'policy':p,'questions':qs,'sha256':sha,'worst_group':groups(qs)[0]})
            for m in WORLDS:
                for loss in (False,True):
                    r=evaluate(rec,sha,m,loss);family='roster' if m in ROSTER else m[0];rows.append({'seed':seed,'policy':p,'world':m,'loss':loss,**r})
                    c=summary.setdefault(family,{}).setdefault('loss' if loss else 'clean',{}).setdefault(p,Counter());c.update({'runs':1,r['status']:1,'correct':r['correct'],'false_global':r['false_global'],'causal_class_identified':r['causal_class_identified'],'valid':r['valid']})
    return {'checks':checks,'worlds':len(WORLDS),'runs':len(rows),'units':4*len(rows),'plans':plans,'summary':summary,'rows':rows,'action_authorized':False}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
