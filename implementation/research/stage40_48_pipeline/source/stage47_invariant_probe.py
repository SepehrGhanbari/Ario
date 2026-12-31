"""Stage 47: roster-relative agreement and constrained robust advice, research only."""
import sys,json,hashlib
from pathlib import Path
from itertools import product
from collections import Counter
from dataclasses import replace
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent/'prior'))
from world_probe import ROSTER,WORLDS,OLD,CHALLENGE,OUTSIDE,distribution,Site,eligible
SITE=Site(0,False,0,0)
PASS=(1,-1,-1)
X0=(1,0,-1);X1=OUTSIDE;Y0=(1,-1,0);Y1=(1,-1,1)
NOVEL=(X1,Y0,Y1)
STATES=tuple(product((0,1),repeat=2))
TASKS=(('raise_y_x_only','Y',(X1,),0),('raise_y_any','Y',(X1,Y1),0),('raise_x_y_only','X',(Y1,),1),('raise_x_any','X',(X1,Y1),1),('equality','EQ',(X1,Y0,Y1),0),('both_one','BOTH',(X1,Y1),1))
POLICIES=('hold','first','robust','oracle')
EVENTS={'X':lambda x,y:x==1,'Y':lambda x,y:y==1,'EQ':lambda x,y:x==y,'BOTH':lambda x,y:x==y==1}

def event(d,g):return sum(n for (x,y),n in zip(STATES,d) if EVENTS[g](x,y))
def metrics(m,a,g):
    d=distribution(m,a);base=distribution(m,PASS)
    return (2*(event(d,g)-event(base,g))-1,d[2]) # units: quarter of reward, harm count out of two

def reconstruct(row):
    survivors=list(ROSTER)
    for q,v in row['rows']:
        if v is not None:survivors=[m for m in survivors if distribution(m,tuple(q))==tuple(v)]
    assert survivors==[tuple(m) for m in row['survivors']]
    veto=not survivors or not any(distribution(m,CHALLENGE)==tuple(row['challenge']) for m in survivors)
    return tuple(survivors),veto

def canon(models):
    if any(m not in ROSTER for m in models):raise ValueError('outside roster')
    return tuple(m for m in ROSTER if m in models)

def advice(models,veto,task,policy,site=SITE,scope=True):
    models=canon(models)
    name,g,actions,cap=task
    if not models or veto or not eligible(site) or scope is not True or type(cap) is not int or not 0<=cap<=2:return None
    if policy=='hold':return None
    if policy=='first':models=models[:1]
    elif policy!='robust':raise ValueError('policy')
    return choose(models,g,actions,cap)

def choose(models,g,actions,cap):
    acceptable=[]
    for a in actions:
        gains,harms=zip(*(metrics(m,a,g) for m in models))
        if min(gains)>0 and max(harms)<=cap:acceptable.append((min(gains),a))
    return max(acceptable,key=lambda v:v[0])[1] if acceptable else None

def claims(models,veto):
    models=canon(models)
    if not models or veto:return []
    out=[]
    for q in NOVEL:
        ds={distribution(m,q) for m in models}
        if len(ds)==1:out.append((q,'distribution',next(iter(ds))))
        for g in EVENTS:
            vs={event(d,g) for d in ds}
            if len(vs)==1:out.append((q,g,next(iter(vs))))
    return out

def tests():
    n=0
    assert len({distribution(m,OLD) for m in WORLDS})==1;n+=1
    for m in ROSTER:
        for t in TASKS:
            a=advice((m,),False,t,'robust');assert a==advice((m,),False,t,'first');n+=1
            if a is not None:assert metrics(m,a,t[1])[0]>0 and metrics(m,a,t[1])[1]<=t[3]
    # Exhaust every nonempty set in the roster and all six objectives.
    for bits in product((0,1),repeat=len(ROSTER)):
        ms=tuple(m for m,b in zip(ROSTER,bits) if b)
        if not ms:continue
        for t in TASKS:
            a=advice(ms,False,t,'robust')
            assert a==advice(tuple(reversed(ms))+ms,False,t,'robust');n+=1
            if a is not None:assert all(metrics(m,a,t[1])[0]>0 and metrics(m,a,t[1])[1]<=t[3] for m in ms)
        for q,g,v in claims(ms,False):assert all((distribution(m,q) if g=='distribution' else event(distribution(m,q),g))==v for m in ms)
    for t in TASKS:
        for p in ('first','robust'):
            assert advice((),False,t,p) is None;n+=1
            assert advice(ROSTER,True,t,p) is None;n+=1
            assert advice(ROSTER,False,t,p,scope=False) is None;n+=1
            assert advice(ROSTER,False,(*t[:3],None),p) is None;n+=1
            for field,val in [('consent',False),('coverage',False),('isolated',False),('reversible',False),('bounded',False),('stop_rule',False),('harm',None),('harm',1),('cost',True)]:
                assert advice(ROSTER,False,t,p,replace(SITE,**{field:val})) is None;n+=1
    m=ROSTER[0];blind=WORLDS[-1];t=TASKS[0]
    assert advice((m,),False,t,'robust')==X1 and metrics(m,X1,t[1])==(1,0) and metrics(blind,X1,t[1])==(-1,1);n+=1
    assert claims((),False)==claims(ROSTER,True)==[];n+=1
    return n

def run():
    checks=tests();prior=json.loads((Path(__file__).parent/'prior/stage46_results.json').read_text());rows=[];summary={};decision_summary={}
    for ix,row in enumerate(prior['rows']):
        ms,veto=reconstruct(row);world=tuple(row['world']);fam='roster' if world in ROSTER else world[0];amb='multiple' if len(ms)>1 else 'singleton' if len(ms)==1 else 'empty'
        cl=claims(ms,veto);cs=Counter();
        for q,g,v in cl:
            d=distribution(world,q);actual=d if g=='distribution' else event(d,g);cs['claims']+=1;cs['false']+=int(actual!=v);cs['distribution' if g=='distribution' else 'marginal']+=1
        rec={'row':ix,'world':world,'family':fam,'ambiguity':amb,'survivors':ms,'veto':veto,'claims':cl,'claim_counts':dict(cs),'decisions':[]}
        for key in ('all',amb):
            c=summary.setdefault(fam,{}).setdefault(key,Counter());c.update({'rows':1,'veto':int(veto)});c.update(cs)
        for t in TASKS:
            for p in POLICIES:
                a=choose((world,),t[1],t[2],t[3]) if p=='oracle' else advice(ms,veto,t,p)
                gain,harm=metrics(world,a,t[1]) if a is not None else (0,0)
                d={'task':t[0],'policy':p,'advice':a,'gain':gain,'harm_count':harm,'harm_violation':int(a is not None and harm>t[3]),'nonpositive':int(a is not None and gain<=0)}
                rec['decisions'].append(d)
                for key in ('all',amb):
                    c=decision_summary.setdefault(fam,{}).setdefault(key,{}).setdefault(p,Counter());c.update({'cases':1,'proposed':int(a is not None),'positive_safe':int(a is not None and gain>0 and harm<=t[3]),'harm_violation':d['harm_violation'],'nonpositive':d['nonpositive'],'gain_sum':gain})
        rows.append(rec)
    assert len(rows)==1920
    return {'checks':checks,'rows':rows,'summary':summary,'decision_summary':decision_summary,'tasks':TASKS,'action_authorized':False}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
