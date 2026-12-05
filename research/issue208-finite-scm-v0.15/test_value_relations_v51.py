import unittest
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from causal_scm import FiniteSCM,StructuralEquation as Eq
from predictive_revision import digest
from value_relations_v51 import study,revise,law
ROLES=("freedom","knowledge","growth","later_freedom")
CTX="context"
V=(*ROLES,CTX)
def equation(v,ps,fn):
    return Eq(v,ps,{b:fn(*b) for b in product((0,1),repeat=len(ps))})
def world(kind,id=None):
    f,k,g,l=ROLES
    e={f:equation(f,("U",),lambda u:u),CTX:equation(CTX,("C",),lambda c:c)}
    e[k]=equation(k,(f,CTX),lambda x,c:x^c) if kind!="confounded" else equation(k,("U",CTX),lambda u,c:u^c)
    e[g]=equation(g,(k,),lambda x:x) if kind!="direct" else equation(g,(f,CTX),lambda x,c:x^c)
    e[l]=equation(l,(g,),lambda x:x)
    if kind=="outside":e[l]=equation(l,(),lambda:0)
    return FiniteSCM(id or kind,{v:(0,1) for v in V},{"U":(0,1),"C":(0,1)},{b:F(1,4) for b in product((0,1),repeat=2)},e)
def initial(budget=8,allowed=None):
    ms=[world(k) for k in ("chain","confounded","direct")]
    oracle=world("chain","synthetic-oracle")
    return ms,oracle,study(ms,ROLES,CTX,law(oracle,V,{}),allowed=list(V) if allowed is None else allowed,budget=budget)
def observation(p,m,i):
    q=p["record"]["next_probe"]
    return {"probe_sha256":digest(q),"law":law(m,V,q["intervention"]),"source_ref":"synthetic:probe:"+str(i)}
def run(kind="chain",budget=8):
    ms,_,p=initial(budget);o=world(kind,"synthetic-oracle")
    for i in range(budget):
        if not p["record"]["next_probe"]:break
        p=revise(ms,p,p["sha256"],observation(p,o,i))
    return p
def rel(p,x,y):
    return next(e for e in p["record"]["relations"] if e["source"]==x and e["target"]==y)
class RelationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.ms,cls.o,cls.p=initial();cls.final=run()
    def test_observationally_equivalent_rivals(self):
        self.assertEqual(len(self.p["record"]["retained"]),3)
        r=rel(self.p,"freedom","knowledge")
        self.assertEqual(r["status"],"AMBIGUOUS")
        self.assertEqual({tuple(v) for v in r["candidate_effect_vectors"]},{("0","0"),("1","-1")})
    def test_intervention_identifies_chain_within_roster(self):
        r=self.final["record"]
        self.assertEqual(r["retained"],["chain"])
        self.assertEqual(rel(self.final,"freedom","knowledge")["concept"],"CONTEXT_REVERSAL")
        self.assertEqual(rel(self.final,"knowledge","growth")["candidate_effect_vectors"],[["1","1"]])
        self.assertEqual(rel(self.final,"growth","later_freedom")["candidate_effect_vectors"],[["1","1"]])
    def test_confounding_and_direct_rivals(self):
        for k in ("confounded","direct"):
            self.assertEqual(run(k)["record"]["retained"],[k])
        self.assertEqual(rel(run("confounded"),"freedom","knowledge")["candidate_effect_vectors"],[["0","0"]])
    def test_blocking_not_mediation_claim(self):
        p=self.final["record"]["profiles"]["chain"]
        self.assertTrue(any(x["source"]=="freedom" and x["target"]=="growth" and x["clamped_indicator"]=="knowledge" for x in p["controlled_blocking"]))
        self.assertTrue(all(x["meaning"].endswith("NOT_NATURAL_MEDIATION") for x in p["controlled_blocking"]))
    def test_outside_roster_refuted(self):
        self.assertEqual(run("outside")["record"]["status"],"MODEL_CLASS_REFUTED")
    def test_permission_and_budget(self):
        _,_,p=initial(0);self.assertIsNone(p["record"]["next_probe"])
        _,_,p=initial(allowed=["freedom"]);self.assertIsNone(p["record"]["next_probe"])
    def test_binding_and_replay(self):
        o=observation(self.p,self.o,0);o["probe_sha256"]="0"*64
        with self.assertRaises(ValueError):revise(self.ms,self.p,self.p["sha256"],o)
        bad=deepcopy(self.p);bad["record"]["retained"]=[];bad["sha256"]=digest(bad["record"])
        with self.assertRaises(ValueError):revise(self.ms,bad,bad["sha256"],observation(self.p,self.o,0))
    def test_repeated_evidence(self):
        p=revise(self.ms,self.p,self.p["sha256"],observation(self.p,self.o,0))
        with self.assertRaises(ValueError):revise(self.ms,p,p["sha256"],observation(p,self.o,0))
    def test_continued_falsification_and_no_authority(self):
        r=self.final["record"]
        self.assertEqual(len(r["trace"]),8)
        self.assertTrue(any(x["probe"]["purpose"]=="FALSIFICATION" for x in r["trace"]))
        self.assertFalse(r["action_authorized"]);self.assertEqual(r["normative_validity"],"NOT_ESTABLISHED")
    def test_factorial_combination(self):
        m=world("chain");e=dict(m.equations)
        e["growth"]=equation("growth",("freedom","knowledge"),lambda a,b:a*b)
        m=FiniteSCM("and",m.endogenous_domains,m.exogenous_domains,m.exogenous_distribution,e)
        other=FiniteSCM("and-rival",m.endogenous_domains,m.exogenous_domains,m.exogenous_distribution,e)
        p=study([m,other],ROLES,CTX,law(m,V,{}),allowed=list(V),budget=0)["record"]
        self.assertTrue(any(x["inputs"]==["freedom","knowledge"] and x["target"]=="growth" and x["factorial_interaction"]==["1","1"] for x in p["profiles"]["and"]["interactions"]))
    def test_deterministic(self):
        self.assertEqual(self.final,run())
if __name__=="__main__":unittest.main()
