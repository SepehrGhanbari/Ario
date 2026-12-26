"""Stage 44: bounded rival diagnostics. Offline only; no action authority."""
import sys,json,hashlib
from pathlib import Path
from itertools import product,permutations
from collections import Counter
from fractions import Fraction
from dataclasses import replace
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent/'prior'))
from grammar_probe import Lab, Site, eligible, canon

NAMES=('G','H','S','T')
MASKS=tuple(m for m in product((0,1),repeat=4) if sum(m)%2)
POLICIES=('residual_only','fixed','cheapest','adaptive')
REGIMES=('clean','unavailable','calibration_fail','missing_initial','missing_holdout','extra_visible','extra_blind','misreported')
BUDGET=6
SITE=Site(0,False,0,0)
# Contrast pairs (x0,x1,z,t,bad); the second reading changes one condition.
POINTS=(((1,0,0,0,0),(1,1,0,0,0)),((1,0,0,0,0),(1,0,1,0,0)),((1,1,0,0,0),(1,1,0,0,1)),((1,0,0,0,0),(1,0,0,1,0)))
HOLD=(1,0,1,1,0)

def response(m,p,extra=None):
    a,b,z,t,bad=p;g,h,s,d=m
    y=a*((g*b)^(h*z)^(s*b*bad)^(d*t))
    if extra=='visible':y^=a*z*t*(1-b)
    if extra=='blind':y^=(1-a)*z*(1-t)*(1-b)
    return y

def initial(m,extra=None):
    # Stage43's Lab requires at least three dimensions; third observed input is inert.
    return [(x,response(m,(x[0],x[1],x[1],x[1],1),extra)) for x in product((0,1),repeat=3)]

def residual(rows):
    l=Lab(rows,[],3,SITE)
    if not l.train_ok():return None
    terms=tuple(s for s in ((),(0,),(1,),(2,)) if l.coefficient(s))
    return l.check_train(terms)

def freeze(m,history):
    rec={'mask':list(m),'history':history,'challenge':HOLD,'null_rival':'other mechanisms may agree on this scope'}
    return hashlib.sha256(canon(rec)).hexdigest()

class Probe:
    def __init__(self,m,costs,regime,site=SITE):
        self._m=m;self.costs=costs;self.site=site;self.regime=regime
        self.extra={'extra_visible':'visible','extra_blind':'blind'}.get(regime)
        self.rows=initial(m,self.extra)
        if regime=='missing_initial':self.rows.pop()
        self.available=set(range(4))-(set((1,3)) if regime=='unavailable' else set())
        self.history=[];self.spent=0;self.seen=set();self.frozen=None;self.tested=False
    def usable(self,i):
        return eligible(self.site) and i in self.available and i not in self.seen and self.spent+self.costs[i]<=BUDGET and self.frozen is None
    def read(self,i):
        if not self.usable(i):raise ValueError('ineligible, repeated, frozen or over budget')
        self.spent+=self.costs[i];self.seen.add(i)
        p,q=POINTS[i];value=response(self._m,p,self.extra)^response(self._m,q,self.extra)
        if self.regime=='calibration_fail' and i==2:value=None
        if self.regime=='misreported' and i==2:value^=1
        self.history.append((i,value));return value
    def seal(self,m):
        if self.frozen is not None or m not in MASKS or not eligible(self.site):raise ValueError('invalid freeze')
        self.frozen=(m,freeze(m,self.history));return self.frozen[1]
    def challenge(self,digest):
        if not eligible(self.site) or self.frozen is None or self.tested or digest!=self.frozen[1]:raise ValueError('frozen plan required')
        self.tested=True
        if self.regime=='missing_holdout':return 'HOLDOUT_INCOMPLETE'
        return 'SUPPORTED_IN_ROSTER' if response(self.frozen[0],HOLD)==response(self._m,HOLD,self.extra) else 'REJECTED'

def diagnose(p,policy):
    if not eligible(p.site):return 'INELIGIBLE',MASKS
    r=residual(p.rows)
    if r is None:return 'INITIAL_INCOMPLETE',MASKS
    if r==0:return 'NO_RESIDUAL',()
    if policy=='residual_only':
        m=(1,0,0,0);return p.challenge(p.seal(m)),(m,)
    survivors=MASKS
    while len(survivors)>1:
        candidates=[i for i in range(4) if p.usable(i) and len({m[i] for m in survivors})>1]
        if not candidates:break
        if policy=='fixed':i=min(candidates)
        elif policy=='cheapest':i=min(candidates,key=lambda i:(p.costs[i],i))
        elif policy=='adaptive':
            i=min(candidates,key=lambda i:(-Fraction(min(sum(m[i]==b for m in survivors) for b in (0,1)),p.costs[i]),p.costs[i],i))
        else:raise ValueError(policy)
        v=p.read(i)
        if v is not None:survivors=tuple(m for m in survivors if m[i]==v)
    if len(survivors)!=1:return 'UNRESOLVED',survivors
    return p.challenge(p.seal(survivors[0])),survivors

def tests():
    n=0
    for m in product((0,1),repeat=4):
        assert residual(initial(m))==(2 if sum(m)%2 else 0);n+=1
        for i,(a,b) in enumerate(POINTS):
            assert response(m,a)^response(m,b)==m[i];n+=1
    assert len({tuple(initial(m)) for m in MASKS})==1;n+=1
    assert len({tuple(initial(m)) for m in product((0,1),repeat=4) if not sum(m)%2})==1;n+=1
    for m in MASKS:
        for policy in ('cheapest','adaptive'):
            p=Probe(m,(4,2,3,1),'clean');status,s=diagnose(p,policy)
            assert status=='SUPPORTED_IN_ROSTER' and s==(m,) and p.spent==6;n+=1
    def raises(fn):
        try:fn()
        except ValueError:return
        raise AssertionError('expected rejection')
    p=Probe(MASKS[0],(1,2,3,4),'clean');raises(lambda:p.challenge('fake'));n+=1
    p.read(0);raises(lambda:p.read(0));n+=1
    p.read(3);raises(lambda:p.read(2));n+=1
    d=p.seal(MASKS[0]);raises(lambda:p.read(1));n+=1
    raises(lambda:p.challenge('wrong'));n+=1
    p.challenge(d);raises(lambda:p.challenge(d));n+=1
    for field,val in [('consent',False),('isolated',False),('reversible',False),('bounded',False),('coverage',False),('stop_rule',False),('cost',True),('harm',None),('harm',1)]:
        for policy in POLICIES:
            p=Probe(MASKS[0],(1,2,3,4),'clean',replace(SITE,**{field:val}));assert diagnose(p,policy)[0]=='INELIGIBLE' and not p.spent and not p.tested;n+=1
    p=Probe(MASKS[0],(1,2,3,4),'calibration_fail');assert p.read(2) is None and p.spent==3;n+=1
    for regime,want in [('missing_initial','INITIAL_INCOMPLETE'),('missing_holdout','HOLDOUT_INCOMPLETE'),('extra_visible','REJECTED'),('extra_blind','SUPPORTED_IN_ROSTER'),('unavailable','UNRESOLVED')]:
        p=Probe(MASKS[0],(1,2,3,4),regime);assert diagnose(p,'adaptive')[0]==want;n+=1
    # A challenge-invisible mechanism is nevertheless different outside observed scope.
    m=MASKS[0];x=(0,0,1,0,0);assert response(m,x,'blind')!=response(m,x);n+=1
    return n

def run():
    checks=tests();rows=[];agg={}
    for regime in REGIMES:
        for m in MASKS:
            for costs in permutations((1,2,3,4)):
                for policy in POLICIES:
                    p=Probe(m,costs,regime);status,s=diagnose(p,policy)
                    support=status=='SUPPORTED_IN_ROSTER';correct=support and s==(m,) and p.extra is None
                    row=dict(regime=regime,mask=m,costs=costs,policy=policy,status=status,survivors=s,diagnostic_cost=p.spent,challenge_cost=int(p.tested),history=p.history,correct=int(correct),false_global=int(support and not correct))
                    rows.append(row);c=agg.setdefault(regime,{}).setdefault(policy,Counter());c.update({'runs':1,status:1,'correct':int(correct),'false_global':int(support and not correct),'diagnostic_cost':p.spent,'challenge_cost':int(p.tested)})
    return dict(checks=checks,worlds=len(rows)//len(POLICIES),policy_runs=len(rows),summary=agg,rows=rows,action_authorized=False)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
