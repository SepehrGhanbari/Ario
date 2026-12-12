"""Stage 43: bounded residual-driven Boolean grammar extension, research only."""
import hashlib, json, sys
from collections import Counter
from dataclasses import replace
from itertools import combinations, product
from pathlib import Path
from random import Random
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / 'prior'))
from question_probe import Site, eligible, parity, canon

FAMILIES = ('constant','affine','and','quadratic','cubic','mixed_cubic','quartic','null','shift','noise','missing_train','missing_holdout')
POLICIES = ('affine','quadratic','adaptive','cubic','full','lookup')

def subsets(n, k):
    return tuple(combinations(range(n), k))

def predict(terms, x):
    return parity(tuple(int(all(x[i] for i in s)) for s in terms), range(len(terms)))

def world(family, seed, n):
    rng = Random(seed)
    grid = list(product((0,1), repeat=n))
    ids = rng.sample(range(n), n)
    term = lambda k: tuple(sorted(ids[:k]))
    terms = {(): rng.randrange(2)}
    chosen = {'constant': [], 'affine': [term(1), (ids[1],)], 'and': [term(2)],
              'quadratic': [term(2), (ids[2],)], 'cubic': [term(3)],
              'mixed_cubic': [term(3), tuple(sorted(ids[1:3])), (ids[3],)],
              'quartic': [term(4)]}.get(family, [term(2), (ids[2],)])
    for s in chosen: terms[s] = 1
    truth = tuple(sorted(s for s,c in terms.items() if c))
    a = {x:predict(truth,x) for x in grid}; b = dict(a)
    if family == 'null':
        a = {x:rng.randrange(2) for x in grid}; b = {x:rng.randrange(2) for x in grid}; truth = None
    elif family == 'shift': b = {x:1-y for x,y in b.items()}; truth = None
    elif family == 'noise': a[rng.choice(grid)] ^= 1
    elif family == 'missing_train': a.pop(rng.choice(grid))
    elif family == 'missing_holdout': b.pop(rng.choice(grid))
    aa=list(a.items()); bb=list(b.items()); rng.shuffle(aa); rng.shuffle(bb)
    return aa, bb, truth

def table(rows,n):
    out={}
    for x,y in rows:
        if type(x) is not tuple or len(x)!=n or any(type(v) is not int or v not in (0,1) for v in x) or type(y) is not int or y not in (0,1) or x in out: raise ValueError('invalid/duplicate observation')
        out[x]=y
    return out

class Lab:
    def __init__(self,a,b,n,site):
        if type(n) is not int or n not in (3,4,5): raise ValueError('dimension')
        self.n=n; self.a=table(a,n); self._b=table(b,n); self.site=site
        self.count=Counter(); self.trace=[]; self.frozen=None; self.tested=False
    def train_ok(self):
        if not eligible(self.site): return False
        if self.frozen is not None: raise ValueError('no refit')
        return len(self.a)==2**self.n
    def coefficient(self,s):
        if not self.train_ok(): raise ValueError('coverage/permission')
        if s not in subsets(self.n,len(s)): raise ValueError('term')
        ans=0; self.count['coefficients']+=1
        for k in range(len(s)+1):
            for t in combinations(s,k):
                ans ^= self.a[tuple(int(i in t) for i in range(self.n))]
                self.count['coefficient_reads']+=1
        return ans
    def check_train(self,terms):
        if not self.train_ok(): raise ValueError('coverage/permission')
        residual=sum(predict(terms,x)!=y for x,y in self.a.items())
        self.count['train_predictions']+=len(self.a)
        self.trace.append({'degree':max(map(len,terms),default=0),'residual':residual})
        return residual
    def freeze(self,kind,model):
        if not self.train_ok(): raise ValueError('coverage/permission')
        if kind=='anf':
            if self.check_train(model): raise ValueError('residual')
        elif kind=='lookup':
            if dict(model)!=self.a: raise ValueError('lookup mismatch')
        else: raise ValueError('kind')
        rec={'kind':kind,'model':model,'n':self.n,'train_sha256':hashlib.sha256(canon(sorted(self.a.items()))).hexdigest(),'null_rival':'no stable function','holdout':'exact full-grid prediction'}
        digest=hashlib.sha256(canon(rec)).hexdigest(); self.frozen=(kind,model,digest); return digest
    def verify(self,digest):
        if not eligible(self.site) or self.frozen is None or self.tested or digest!=self.frozen[2]: raise ValueError('frozen plan required')
        self.tested=True
        if len(self._b)!=2**self.n: return 'HOLDOUT_INCOMPLETE'
        kind,model,_=self.frozen
        lookup=dict(model) if kind=='lookup' else None
        errors=sum((lookup[x] if lookup is not None else predict(model,x))!=y for x,y in self._b.items())
        self.count['holdout_predictions']+=len(self._b)
        return 'CONFIRMED' if errors==0 else 'REJECTED'

def policy(lab,name):
    if not eligible(lab.site):return 'INELIGIBLE'
    if not lab.train_ok():return 'TRAIN_INCOMPLETE'
    if name=='lookup':
        model=tuple(sorted(lab.a.items())); lab.count['lookup_reads']+=len(model)
        return lab.verify(lab.freeze('lookup',model))
    terms=[]; cap={'affine':1,'quadratic':2,'adaptive':3,'cubic':3,'full':lab.n}[name]
    for d in range(cap+1):
        terms.extend(s for s in subsets(lab.n,d) if lab.coefficient(s))
        if (name=='adaptive' and d>=1) or d==cap:
            if lab.check_train(tuple(terms))==0:
                return lab.verify(lab.freeze('anf',tuple(terms)))
    return 'UNRESOLVED'

def tests():
    n=0; site=Site(0,False,0,0)
    a,b,truth=world('and',43,4)
    for name,expected in [('affine','UNRESOLVED'),('quadratic','CONFIRMED'),('adaptive','CONFIRMED'),('cubic','CONFIRMED'),('full','CONFIRMED'),('lookup','CONFIRMED')]:
        assert policy(Lab(a,b,4,site),name)==expected;n+=1
    lab=Lab(a,b,4,site); assert tuple(sorted(s for k in range(5) for s in subsets(4,k) if lab.coefficient(s)))==truth;n+=1
    a,b,truth=world('cubic',43,4); assert policy(Lab(a,b,4,site),'quadratic')=='UNRESOLVED';n+=1
    assert policy(Lab(a,b,4,site),'adaptive')=='CONFIRMED';n+=1
    def raises(fn):
        try:fn()
        except ValueError:return
        raise AssertionError('expected ValueError')
    lab=Lab(a,b,4,site); raises(lambda:lab.verify('fake'));n+=1
    raises(lambda:lab.freeze('anf',()));n+=1
    d=lab.freeze('anf',truth);raises(lambda:lab.verify('wrong'));n+=1
    raises(lambda:lab.coefficient(()));n+=1
    assert lab.verify(d)=='CONFIRMED';n+=1
    raises(lambda:lab.verify(d));n+=1
    raises(lambda:Lab(a+a[:1],b,4,site));n+=1
    raises(lambda:Lab([((True,0,0,0),0)],b,4,site));n+=1
    for family,expected in [('missing_train','TRAIN_INCOMPLETE'),('missing_holdout','HOLDOUT_INCOMPLETE'),('shift','REJECTED')]:
        a,b,_=world(family,44,4)
        for name in ('adaptive','full','lookup'):
            assert policy(Lab(a,b,4,site),name)==expected;n+=1
    a,b,_=world('and',43,4)
    for field,val in [('consent',False),('isolated',False),('reversible',False),('bounded',False),('coverage',False),('stop_rule',False),('cost',True),('harm',None),('harm',1)]:
        for name in POLICIES:
            l=Lab(a,b,4,replace(site,**{field:val})); assert policy(l,name)=='INELIGIBLE' and not l.count;n+=1
    # Exhaust every Boolean function on three variables; unique ANF recovers its entire table.
    grid=list(product((0,1),repeat=3))
    for ys in product((0,1),repeat=8):
        a=list(zip(grid,ys));l=Lab(a,a,3,site);assert policy(l,'full')=='CONFIRMED';n+=1
    return n

def run():
    checks=tests();rows=[];summary={}
    for fi,f in enumerate(FAMILIES):
        for i in range(80):
            seed=430000+fi*1000+i;n=4+i%2;a,b,truth=world(f,seed,n)
            for name in POLICIES:
                lab=Lab(a,b,n,Site(0,False,0,0));status=policy(lab,name)
                # Check predictions against original synthetic rule; no oracle data enters selection.
                true=0
                if status=='CONFIRMED' and truth is not None:
                    kind,model,_=lab.frozen
                    true=int(all((dict(model)[x] if kind=='lookup' else predict(model,x))==predict(truth,x) for x in product((0,1),repeat=n)))
                false=int(status=='CONFIRMED' and not true)
                row={'family':f,'seed':seed,'n':n,'policy':name,'status':status,'true':true,'false':false,'counts':dict(lab.count),'trace':lab.trace,'frozen':lab.frozen,'truth':truth}
                rows.append(row);c=summary.setdefault(f,{}).setdefault(name,Counter());c.update({'runs':1,'true':true,'false':false,status:1});c.update(lab.count)
    return {'checks':checks,'worlds':960,'policy_runs':len(rows),'summary':summary,'rows':rows,'action_authorized':False}

if __name__=='__main__': print(json.dumps(run(),sort_keys=True,separators=(',',':')))
