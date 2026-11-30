from fractions import Fraction as F
from itertools import product
from causal_scm import FiniteSCM,StructuralEquation as Eq
from concept_transfer import observe_task,induce,propose,evaluate

def world(task,names,mode,noise=F(1,2)):
    # Concrete names differ. Declared alignment is an input, not inferred.
    a,b,c,y=names
    binding={"driver":a,"context":b,"other":c}
    models=[]
    for rival in (False,True):
        ed={v:(0,1) for v in names};xd={"U":(0,1)}
        eq={v:Eq(v,(),{():0}) for v in (a,b,c)}
        mass={(0,):1-noise,(1,):noise}
        if mode=="direct":
            eq[y]=Eq(y,(a,b),{(x,z):int(x and z and not rival) for x,z in product((0,1),repeat=2)})
        elif mode=="cascade":
            mid="intermediate"
            ed[mid]=(0,1);eq[mid]=Eq(mid,(a,b),{(x,z):x*z for x,z in product((0,1),repeat=2)})
            eq[y]=Eq(y,(mid,"U"),{(x,u):x*u if not rival else 0 for x,u in product((0,1),repeat=2)})
        elif mode=="reversal":
            eq[y]=Eq(y,(a,b,"U"),{(x,z,u):u if rival or not x*z else 1-u
                                        for x,z,u in product((0,1),repeat=3)})
        elif mode=="novel":
            # New mechanism: two hidden bits and a nuisance role affecting
            # the output in BOTH models. The nuisance is irrelevant only
            # to discrimination, not to the causal outcome.
            xd["V"]=(0,1)
            mass={r:F(1,4) for r in product((0,1),repeat=2)}
            eq[y]=Eq(y,(a,b,c,"U","V"),{(x,z,w,u,v):w if rival else w^(x*z*int(u or v))
                         for x,z,w,u,v in product((0,1),repeat=5)})
        elif mode=="negative":
            eq[y]=Eq(y,(a,b),{(x,z):0 if rival else x^z for x,z in product((0,1),repeat=2)})
        else:raise ValueError("Unknown fixture")
        models.append(FiniteSCM(task+("-b" if rival else "-a"),ed,xd,mass,eq))
    return task,tuple(models),binding,y

def training():
    tasks=(world("train-electrical",("switch","enable","lamp","response"),"direct"),
           world("train-biochemical",("substrate","catalyst","marker","product"),"cascade",F(1,3)),
           world("train-control",("input","gate","monitor","output"),"reversal",F(1,4)))
    return tuple(observe_task(*t) for t in tasks)

def concept():return induce(training())

def target(negative=False,budget=3):
    # No target SCM is passed to propose; only role and resource metadata.
    task,models,mapping,y=world("test-xor" if negative else "test-novel",
       ("stimulus","permissive","decoy","readout"),
       "negative" if negative else "novel",F(1,8))
    c=concept()
    p=propose(c,c["sha256"],task,mapping,y,{"driver":(1,0),"context":(1,0),"other":(1,0)},
              cost_budget=budget,harm_budget=0)
    return p,evaluate(p,p["sha256"],models)
