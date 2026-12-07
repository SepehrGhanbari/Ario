"""Stage45: test successful models beyond known scope; synthetic only."""
import sys,json,hashlib
from pathlib import Path
from itertools import product,combinations
from random import Random
from collections import Counter
from dataclasses import replace
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent/'prior'))
from diagnosis_probe import response, POINTS, HOLD, Site, eligible, initial, residual
GRID=tuple(product((0,1),repeat=5))
OLD=frozenset({(a,b,b,b,1) for a,b in product((0,1),repeat=2)}|{p for pair in POINTS for p in pair}|{HOLD})
NEW=tuple(p for p in GRID if p not in OLD)
BASE=(1,0,0,0); SITE=Site(0,False,0,0); BUDGET=4
POLICIES=('repeat','random','novelty','greedy','exact')
def support(pattern):
    return frozenset(x for x in GRID if all(v==-1 or v==a for v,a in zip(pattern,x)))
ROSTER=tuple((p,support(p)) for p in product((-1,0,1),repeat=5) if 1<=sum(v!=-1 for v in p)<=4 and not support(p)&OLD)
COVER={x:sum(1<<i for i,(_,s) in enumerate(ROSTER) if x in s) for x in GRID}
def cov(points):
    v=0
    for x in points:v|=COVER[x]
    return v

def choose(policy,seed,site=SITE):
    if not eligible(site):return ()
    rng=Random(seed); pool=list(NEW);rng.shuffle(pool)
    if policy=='repeat':return tuple(sorted(OLD)[:BUDGET])
    if policy=='random':return tuple(pool[:BUDGET])
    if policy=='exact':return max(combinations(pool,BUDGET),key=lambda xs:cov(xs).bit_count())
    chosen=[]
    for _ in range(BUDGET):
        if policy=='greedy':key=lambda x:(COVER[x]&~cov(chosen)).bit_count()
        elif policy=='novelty':key=lambda x:min(sum(a!=b for a,b in zip(x,y)) for y in OLD|set(chosen))
        else:raise ValueError(policy)
        x=max(pool,key=key);chosen.append(x);pool.remove(x)
    return tuple(chosen)

def digest(plan):return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def seal(points):
    if len(points)!=BUDGET or len(set(points))!=BUDGET or any(x not in GRID for x in points):raise ValueError('invalid plan')
    plan={'points':tuple(points),'base':BASE,'prior':sorted(OLD),'roster':[p for p,_ in ROSTER]}
    return plan,digest(plan)
def evaluate(plan,expected,hidden,loss=False,site=SITE):
    if not eligible(site):raise ValueError('ineligible')
    if digest(plan)!=expected:raise ValueError('changed plan')
    if seal(plan['points'])[1]!=expected:raise ValueError('invalid plan')
    rows=[];survivors=set(range(len(ROSTER))); mismatch=False
    for i,x in enumerate(plan['points']):
        value=None if loss and i==0 else response(BASE,x)^int(x in hidden)
        delta=None if value is None else value^response(BASE,x)
        rows.append((x,value,delta))
        if delta is not None:
            mismatch|=bool(delta);survivors={j for j in survivors if int(x in ROSTER[j][1])==delta}
    return {'detected':int(mismatch),'survivors':len(survivors),'valid':sum(r[1] is not None for r in rows),'readings':rows,'status':'SCOPED_MISMATCH' if mismatch else 'NO_MISMATCH_IN_VALID_READINGS','authority':False}

def tests():
    n=0
    assert len(OLD)==10 and len(NEW)==22 and len(ROSTER)==61;n+=1
    for _,s in ROSTER:
        assert s and not s&OLD and all(response(BASE,x)^int(x in s)==response(BASE,x) for x in OLD);n+=1
    blind=frozenset(x for x in GRID if response(BASE,x,'blind')!=response(BASE,x));assert blind in [s for _,s in ROSTER];n+=1
    assert sum(residual(initial(m))==0 and any(m) for m in product((0,1),repeat=4))==7;n+=1
    for field,val in [('consent',False),('isolated',False),('reversible',False),('bounded',False),('coverage',False),('stop_rule',False),('cost',True),('harm',None),('harm',1)]:
        for p in POLICIES:assert choose(p,0,replace(SITE,**{field:val}))==();n+=1
    for p in POLICIES:
        points=choose(p,0);plan,sha=seal(points)
        assert len(set(points))==4 and not evaluate(plan,sha,frozenset())['detected'];n+=1
        missed=next(x for x in NEW if x not in points);assert not evaluate(plan,sha,{missed})['detected'];n+=1
        assert evaluate(plan,sha,{points[0]},True)['valid']==3 and not evaluate(plan,sha,{points[0]},True)['detected'];n+=1
    def raises(fn):
        try:fn()
        except ValueError:return
        raise AssertionError('expected rejection')
    plan,sha=seal(choose('greedy',0));raises(lambda:evaluate(plan,'fake',set()));n+=1
    raises(lambda:seal((NEW[0],)*4));n+=1
    raises(lambda:seal(NEW[:5]));n+=1
    raises(lambda:evaluate(plan,sha,set(),site=replace(SITE,consent=False)));n+=1
    return n

def run():
    checks=tests();rows=[];summary={};plans=[]
    worlds=[('structured',str(p),s) for p,s in ROSTER]+[('singleton',str(x),frozenset({x})) for x in NEW]+[('null','base',frozenset())]
    for seed in range(24):
        for policy in POLICIES:
            points=choose(policy,450000+seed);plan,sha=seal(points);plans.append({'seed':seed,'policy':policy,'points':points,'sha256':sha,'roster_coverage':cov(points).bit_count()})
            for family,name,hidden in worlds:
                for loss in (False,True):
                    out=evaluate(plan,sha,hidden,loss)
                    row={'seed':seed,'policy':policy,'family':family,'world':name,'loss':loss,**out};rows.append(row)
                    c=summary.setdefault(family,{}).setdefault('loss' if loss else 'clean',{}).setdefault(policy,Counter());c.update({'runs':1,'detected':out['detected'],'valid':out['valid'],'survivors':out['survivors']})
    for seed in range(24):
        group=[r for r in plans if r['seed']==seed];best=next(r['roster_coverage'] for r in group if r['policy']=='exact');assert all(r['roster_coverage']<=best for r in group)
    return {'checks':checks,'prior_points':len(OLD),'novel_points':len(NEW),'roster':len(ROSTER),'worlds':len(worlds),'policy_runs':len(rows),'plans':plans,'summary':summary,'rows':rows,'action_authorized':False}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
