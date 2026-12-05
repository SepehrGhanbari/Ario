"""Stage 42, offline: conditional probes and finite question composition."""
import json, hashlib, sys
from dataclasses import replace
from itertools import product, combinations
from collections import Counter
from random import Random
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent/'parent'))
from opportunity import Site, eligible

N=4; BUDGET=7; GRID=tuple(product((0,1),repeat=N))
SUBSETS=tuple(s for k in range(1,N+1) for s in combinations(range(N),k))
FAMILIES=('single','pair','triple','quad','and','null','shift')
POLICIES=('unary','broad_random','residual_compose','fixed_sensitivity')

def parity(x,s):return sum(x[i] for i in s)%2

def make_world(family,seed):
    r=Random(seed); k={'single':1,'pair':2,'triple':3,'quad':4,'and':2,'null':2,'shift':2}[family]
    s=tuple(sorted(r.sample(range(N),k))); b=r.randrange(2)
    tables=[]
    for split in (0,1):
        xx=list(GRID);r.shuffle(xx)
        if family=='null': yy=[r.randrange(2) for _ in xx]
        elif family=='and': yy=[int(all(x[i] for i in s))^b for x in xx]
        else: yy=[parity(x,s)^b^(split if family=='shift' else 0) for x in xx]
        tables.append(dict(zip(xx,yy)))
    truth=(s,b) if family in FAMILIES[:4] else None
    return *tables,truth

def canon(obj):return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()

class Probe:
    """Methods are intentionally bounded simulator interface, not a secure sandbox."""
    def __init__(self,train,holdout,site,budget=BUDGET):
        if type(budget) is not int or not 0<=budget<=BUDGET:raise ValueError('budget')
        self._train=dict(train);self._holdout=dict(holdout);self.site=site;self.budget=budget
        self.used=0;self.log=[];self.frozen=None;self.tested=False;self.matches=set()
    def charge(self,kind,request,holdout=False):
        if not eligible(self.site):raise PermissionError('ineligible')
        if self.frozen is not None and not holdout:raise ValueError('no refit')
        if self.used >= self.budget-(0 if holdout else 1):raise ValueError('budget/confirmation reserve')
        self.used+=1;self.log.append([kind,request]);
    def candidate(self,s):
        s=tuple(s)
        if s not in SUBSETS:raise ValueError('invalid grammar')
        self.charge('candidate',s)
        # The first partition may propose complement, but the heldout may not change it.
        agreement=sum(parity(x,s)==y for x,y in self._train.items())
        b=0 if agreement==16 else 1 if agreement==0 else None
        if b is not None:self.matches.add((s,b))
        return {'agreement':agreement,'match':b}
    def sensitivity(self,i):
        if type(i) is not int or not 0<=i<N:raise ValueError('variable')
        self.charge('sensitivity',i)
        changed=sum(self._train[x]!=self._train[x[:i]+(1,)+x[i+1:]] for x in GRID if x[i]==0)
        return changed # eight paired contrasts, sixteen row references
    def freeze(self,s,b):
        if self.frozen is not None or (tuple(s),b) not in self.matches:raise ValueError('not matched/frozen')
        rec={'subset':list(s),'complement':b,'null_rival':'no stable matching parity','train_digest':hashlib.sha256(canon(sorted(self._train.items()))).hexdigest()}
        self.frozen=(tuple(s),b,hashlib.sha256(canon(rec)).hexdigest());return self.frozen[2]
    def verify(self,digest):
        if self.frozen is None or self.tested or digest!=self.frozen[2]:raise ValueError('frozen plan required')
        self.charge('holdout',digest,True);self.tested=True
        s,b,_=self.frozen
        return all((parity(x,s)^b)==y for x,y in self._holdout.items())

def attempt(q,s):
    b=q.candidate(s)['match']
    if b is None:return None
    return 'CONFIRMED' if q.verify(q.freeze(s,b)) else 'REJECTED'

def policy(q,name,seed):
    if not eligible(q.site):return 'INELIGIBLE'
    r=Random(seed);singles=[(i,) for i in range(N)];r.shuffle(singles)
    if name in ('unary','broad_random'):
        qs=singles if name=='unary' else list(SUBSETS)
        if name=='broad_random':r.shuffle(qs)
        for s in qs[:q.budget-1]:
            result=attempt(q,s)
            if result:return result
        return 'UNRESOLVED'
    if name=='residual_compose':
        if q.budget<7:return 'UNRESOLVED'
        result=attempt(q,singles[0])
        if result:return result
    elif name=='fixed_sensitivity':
        if q.budget<6:return 'UNRESOLVED'
    else:raise ValueError(name)
    # The new question is assembled from responses to conditional contrasts.
    s=tuple(i for i in range(N) if q.sensitivity(i)>0)
    if not s:return 'UNRESOLVED'
    return attempt(q,s) or 'UNRESOLVED'

def tests():
    n=0;site=Site(0,False,0,0);a,b,t=make_world('pair',999)
    def raises(fn,ex=ValueError):
        try:fn()
        except ex:return
        raise AssertionError('expected exception')
    for field,value in [('consent',False),('isolated',False),('reversible',False),('bounded',False),('coverage',False),('stop_rule',False),('cost',2),('cost',True),('harm',None),('harm',1),('harm',False)]:
        for name in POLICIES:
            q=Probe(a,b,replace(site,**{field:value}));assert policy(q,name,0)=='INELIGIBLE' and q.used==0;n+=1
    q=Probe(a,b,site);raises(lambda:q.verify('fake'));n+=1
    raises(lambda:q.freeze((0,),0));n+=1
    s,flip=t; assert q.candidate(s)['match']==flip;n+=1
    d=q.freeze(s,flip);raises(lambda:q.verify('fake'));n+=1
    raises(lambda:q.candidate((0,)));n+=1
    assert q.verify(d);n+=1
    raises(lambda:q.verify(d));n+=1
    q=Probe(a,b,site,budget=2);q.candidate((0,));raises(lambda:q.candidate((1,)));n+=1
    q=Probe(a,b,site);raises(lambda:q.candidate(()));n+=1
    q=Probe(a,b,site);raises(lambda:q.sensitivity(True));n+=1
    # Distinct latent pair relations with identical complete unary transcript.
    w1={x:parity(x,(0,1)) for x in GRID};w2={x:parity(x,(2,3)) for x in GRID}
    p1,p2=Probe(w1,w1,site),Probe(w2,w2,site)
    assert [p1.candidate((i,)) for i in range(N)]==[p2.candidate((i,)) for i in range(N)]==[{'agreement':8,'match':None}]*4;n+=1
    assert policy(Probe(w1,w1,site),'fixed_sensitivity',0)==policy(Probe(w2,w2,site),'fixed_sensitivity',0)=='CONFIRMED';n+=1
    a,b,t=make_world('shift',999);assert policy(Probe(a,b,site),'residual_compose',0)=='REJECTED';n+=1
    a,b,t=make_world('and',999);assert policy(Probe(a,b,site),'fixed_sensitivity',0)=='UNRESOLVED';n+=1
    return n

def run():
    n=tests(); rows=[]; agg={}
    for fi,f in enumerate(FAMILIES):
        for i in range(120):
            seed=420000+fi*1000+i; a,b,truth=make_world(f,seed)
            for name in POLICIES:
                q=Probe(a,b,Site(0,False,0,0));status=policy(q,name,seed+1000000)
                candidate=q.frozen[:2] if q.frozen else None
                true=int(status=='CONFIRMED' and truth is not None and candidate==truth)
                false=int(status=='CONFIRMED' and not true)
                assert q.used<=BUDGET and sum(e[0]=='holdout' for e in q.log)<=1
                row={'family':f,'seed':seed,'policy':name,'status':status,'candidate':candidate,'truth':truth,'true':true,'false':false,'units':q.used,'row_references':16*q.used,'log':q.log}
                rows.append(row);c=agg.setdefault(f,{}).setdefault(name,Counter());c.update({'runs':1,'true':true,'false':false,'units':q.used,status:1})
    return {'checks':n,'worlds':840,'policy_runs':len(rows),'budget_per_run':BUDGET,'summary':agg,'rows':rows,'action_authorized':False}
if __name__=='__main__': print(json.dumps(run(),sort_keys=True,separators=(',',':')))
