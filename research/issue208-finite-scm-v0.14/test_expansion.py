import sys,unittest
from pathlib import Path
from fractions import Fraction as F
from itertools import product
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in
    ("0.1","0.2","0.3","0.4","0.5","0.6","0.7","0.10","0.11","0.12","0.13"))
from causal_scm import FiniteSCM,StructuralEquation as Eq
from experiment_design import Design
from mechanism_revision import prepare as simple
from expand_space import prepare,validate,propose_measurement

def seed(name,p):
    return FiniteSCM(name,{v:(0,1) for v in ("X","Y","A","B")},
        {v:(0,1) for v in ("U","V","W")},
        {r:F(1,2)*prod_prob(r[1:],p) for r in product((0,1),repeat=3)},
        {"X":Eq("X",("U",),{(0,):0,(1,):1}),
         "Y":Eq("Y",("X",),{(0,):0,(1,):1}),
         "A":Eq("A",("V",),{(0,):0,(1,):1}),
         "B":Eq("B",("W",),{(0,):0,(1,):1})})
def prod_prob(bits,p):
    return p**sum(bits)*(1-p)**(len(bits)-sum(bits))
def events(n,prefix="t",row=(1,1)):
    return tuple((prefix+str(i),"joint",(row,)) for i in range(n))
def run(method=prepare):
    ms=(seed("a",F(1,20)),seed("b",F(1,10)))
    ds=(Design("joint",("A","B"),(("X",1),),cost=F(1,32),harm=1,feasibility="SYNTHETIC_FEASIBLE"),)
    return method(ms,("X","Y"),ms[0].distribution(("X","Y")),ds,events(2),
                  ("joint",)*4,F(1),8,targets=("A","B"))
def pair(name,direct):
    return FiniteSCM(name,{"X":(0,1),"Y":(0,1)},{"U":(0,1),"V":(0,1)},
        {r:(F(1,4) if direct else F(1,2)*int(r[0]==r[1])) for r in product((0,1),repeat=2)},
        {"X":Eq("X",("U",),{(0,):0,(1,):1}),
         "Y":Eq("Y",("X",) if direct else ("U",),{(0,):0,(1,):1})})
def probe(flip=F(1,4),budget=2):
    return propose_measurement((pair("d",True),pair("c",False)),
         {"Y":(1,0)}, {},((("Y",),()),),cost_budget=budget,harm_budget=0,
         hypothetical_charge=(1,0),flip=flip)
class ExpansionTests(unittest.TestCase):
    def test_shared_latent_wins_training(self):
        p=run();r=p["record"]
        self.assertEqual(r["edit"]["family"],"shared_latent")
        self.assertGreater(F(r["training_scores"]["candidate"]),F(simple_run()["record"]["training_scores"]["candidate"]))
        self.assertEqual(r["candidate"]["exogenous"][-1][0],"__NEW_SHARED_FACTOR__")
    def test_shared_gate_fresh(self):
        p=run();r=validate(p,p["sha256"],events(4,"v"))
        self.assertEqual(r["status"],"PREDICTIVE_REPLACEMENT_SUPPORTED")
        self.assertTrue(r["beats_laplace"])
    def test_reversal(self):
        p=run();r=validate(p,p["sha256"],events(4,"v",(0,0)))
        self.assertIsNone(r["selected_model"])
    def test_simple_loses_to_learner(self):
        p=simple_run();r=validate(p,p["sha256"],events(4,"v"))
        self.assertFalse(r["beats_laplace"])
        self.assertIsNone(r["selected_model"])
    def test_probe(self):
        r=probe()
        self.assertEqual(r["status"],"MEASUREMENT_RESEARCH_PROPOSAL")
        p=r["proposals"][0]
        self.assertEqual(p["source"],"V")
        self.assertEqual(p["worst_tv"],"1/4")
        self.assertEqual(p["feasibility"],"UNKNOWN")
        self.assertFalse(p["action_authorized"])
    def test_uninformative_probe(self):
        self.assertEqual(probe(F(1,2))["status"],"NO_SUPPORTED_EXPANSION_IN_GRAMMAR")
    def test_budget(self):
        self.assertEqual(probe(budget=1)["status"],"NO_SUPPORTED_EXPANSION_IN_GRAMMAR")
    def test_existing_measurement_suffices(self):
        r=propose_measurement((pair("d",True),pair("c",False)),{"Y":(1,0)},
           {"X":{0:(1,0)}},(),cost_budget=2,harm_budget=0,hypothetical_charge=(1,0))
        self.assertEqual(r["status"],"NO_MEASUREMENT_EXPANSION_JUSTIFIED")
    def test_determinism(self):
        self.assertEqual(run(),run());self.assertEqual(probe(),probe())
def simple_run():return run(simple)
if __name__=="__main__":unittest.main()
