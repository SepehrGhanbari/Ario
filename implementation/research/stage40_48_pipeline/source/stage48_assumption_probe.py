"""Research-only finite distribution perturbations; no operational authority."""
import sys,json,hashlib
from pathlib import Path
from itertools import combinations,product
from collections import Counter
from random import Random
from dataclasses import replace
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent/'prior'))
import invariant_probe as old
from world_probe import ROSTER,OLD,Q,CHALLENGE,distribution,Site,eligible
NOVEL=old.NOVEL; TASKS=old.TASKS; SITE=old.SITE
POLICIES=('original','expanded','fixed','random','disagreement')
EMPTY=()
def variants(m):
    singles=[((i,kind),) for i in range(3) for kind in ('fidelity','response')]
    return [(m,EMPTY)]+[(m,p) for p in singles]+[(m,tuple((i,'fidelity') for i in pair)) for pair in combinations(range(3),2)]
def dist(w,q):
    m,edits=w; d=list(distribution(m,q))
    if q in NOVEL:
        for i,kind in edits:
            if NOVEL[i]!=q:continue
            forced=0 if q[1]!=-1 else 1
            coord=forced if kind=='fidelity' else 1-forced
            ix=next(j for j,n in enumerate(d) if n>0)
            d[ix]-=1;d[ix^(2 if coord==0 else 1)]+=1
    return tuple(d)
def expanded(ms):return tuple(w for m in ROSTER if m in ms for w in variants(m)[:7])
def original(ms):return tuple((m,EMPTY) for m in ROSTER if m in ms)
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def freeze(ms,policy,seed,site=SITE):
    if not eligible(site):return None
    if policy not in POLICIES:raise ValueError('policy')
    models=original(ms) if policy=='original' else expanded(ms)
    q=None
    if policy=='fixed':q=NOVEL[0]
    elif policy=='random':q=Random(seed).choice(NOVEL)
    elif policy=='disagreement':
        def score(q):
            c=Counter(dist(w,q) for w in models)
            return len(models)**2-sum(n*n for n in c.values())
        q=max(NOVEL,key=score)
    plan=(models,q,policy);return plan,digest(plan)
def filter_plan(frozen,reading,site=SITE):
    if frozen is None or not eligible(site):return (),None
    (models,q,policy),sha=frozen
    if digest((models,q,policy))!=sha:raise ValueError('plan changed')
    if reading is not None and (q is None or len(reading)!=4 or any(type(v) is not int or v<0 for v in reading) or sum(reading)!=2):raise ValueError('reading invalid')
    return tuple(w for w in models if reading is None or dist(w,q)==reading),q if reading is not None else None
def claims(ms,tested=None):
    if not ms:return []
    out=[]
    for q in NOVEL:
        if q==tested:continue
        ds={dist(w,q) for w in ms}
        if len(ds)==1:out.append((q,'distribution',next(iter(ds))))
        for g in old.EVENTS:
            vs={old.event(d,g) for d in ds}
            if len(vs)==1:out.append((q,g,next(iter(vs))))
    return out
def metric(w,q,g):
    d=dist(w,q);return (2*(old.event(d,g)-old.event(dist(w,old.PASS),g))-1,d[2])
def advice(ms,t,site=SITE):
    if not ms or not eligible(site):return None
    _,g,actions,cap=t;opts=[]
    for a in actions:
        gains,harms=zip(*(metric(w,a,g) for w in ms))
        if min(gains)>0 and max(harms)<=cap:opts.append((min(gains),a))
    return max(opts,key=lambda v:v[0])[1] if opts else None
def check():
    n=0
    for m in ROSTER:
        for w in variants(m):
            assert all(dist(w,q)==distribution(m,q) for q in (OLD,*Q,CHALLENGE));n+=1
            assert all(sum(dist(w,q))==2 for q in NOVEL);n+=1
            assert all((dist(w,q)!=distribution(m,q))==(i in dict(w[1])) for i,q in enumerate(NOVEL));n+=1
        for t in TASKS:assert advice(original((m,)),t)==old.advice((m,),False,t,'robust');n+=1
    for bits in product((0,1),repeat=6):
        ms=tuple(m for m,b in zip(ROSTER,bits) if b)
        if not ms:continue
        for q in NOVEL:
            g='X' if q[1]!=-1 else 'Y'
            assert len({old.event(dist(w,q),g) for w in original(ms)})==1;n+=1
            assert len({old.event(dist(w,q),g) for w in expanded(ms)})>1;n+=1
        for p in POLICIES:
            f=freeze(ms,p,0);assert f==freeze(tuple(reversed(ms))+ms,p,0);n+=1
            assert filter_plan(f,None)[0]==f[0][0];n+=1
            if p in ('fixed','random','disagreement'):
                q=f[0][1];v=dist(original(ms)[0],q);s,checked=filter_plan(f,v);assert checked==q and all(dist(w,q)==v for w in s);n+=1
        for t in TASKS:
            a=advice(expanded(ms),t);assert a is None or all(metric(w,a,t[1])[0]>0 and metric(w,a,t[1])[1]<=t[3] for w in expanded(ms));n+=1
    for p in POLICIES:
        assert freeze(ROSTER,p,0,replace(SITE,consent=False)) is None;n+=1
    for t in TASKS:assert advice((),t) is None and advice(expanded(ROSTER),t,replace(SITE,consent=False)) is None;n+=1
    assert claims(())==[];n+=1
    f=freeze(ROSTER,'fixed',0)
    for read in ((0,0,0,3),(True,1,0,0)):
        try:filter_plan(f,read);raise AssertionError('must reject')
        except ValueError:n+=1
    try:filter_plan((f[0],'wrong'),None);raise AssertionError('must reject')
    except ValueError:n+=1
    return n
def run():
    checks=check();prior=json.loads((Path(__file__).parent/'prior/results.json').read_text());cases=sorted({(tuple(r['world']),tuple(map(tuple,r['survivors']))) for r in prior['rows'] if r['family']=='roster' and not r['veto']});assert len(cases)==30
    rows=[];summary={}
    for ci,(base,ms) in enumerate(cases):
        for wi,w in enumerate(variants(base)):
            family='base' if wi==0 else 'single' if wi<=6 else 'paired'
            for p in POLICIES:
                for loss in ((False,) if p in ('original','expanded') else (False,True)):
                    f=freeze(ms,p,480000+ci);q=f[0][1];v=None if loss or q is None else dist(w,q);survivors,tested=filter_plan(f,v)
                    cl=claims(survivors,tested);false=sum((dist(w,x) if g=='distribution' else old.event(dist(w,x),g))!=pred for x,g,pred in cl)
                    ctr=Counter(runs=1,claims=len(cl),false_claims=false,empty=int(not survivors),valid=int(tested is not None));dec=[]
                    for t in TASKS:
                        a=advice(survivors,t);gain,harm=metric(w,a,t[1]) if a else (0,0)
                        ctr.update({'proposed':int(a is not None),'positive_safe':int(a is not None and gain>0 and harm<=t[3]),'violation':int(a is not None and harm>t[3]),'nonpositive':int(a is not None and gain<=0),'gain':gain})
                        dec.append((t[0],a,gain,harm))
                    if family!='paired':assert (w in survivors or p=='original')
                    rows.append({'case':ci,'base':base,'prior_survivors':ms,'world':w,'family':family,'policy':p,'loss':loss,'plan_sha256':f[1],'query':q,'reading':v,'remaining':survivors,'claims':cl,'decisions':dec,'counts':dict(ctr)})
                    for group in ('all','multiple' if len(ms)>1 else 'singleton'):
                        summary.setdefault(family,{}).setdefault(group,{}).setdefault(p+('_loss' if loss else ''),Counter()).update(ctr)
    return {'checks':checks,'cases':len(cases),'runs':len(rows),'summary':summary,'rows':rows,'action_authorized':False}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
