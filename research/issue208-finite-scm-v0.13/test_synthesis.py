import sys,unittest
from pathlib import Path
from fractions import Fraction as F
from itertools import product
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in
                ("0.1","0.2","0.3","0.4","0.5","0.6","0.7","0.10","0.11","0.12"))
from causal_scm import FiniteSCM,StructuralEquation as Eq
from experiment_synthesis import synthesize,compare_observation,from_revision
from test_mechanism import seed,events
from mechanism_revision import prepare
from experiment_design import Design

def pair(name,direct,opposite):
    ed={v:(0,1) for v in ("X","Y","A","B")}
    xd={"U":(0,1),"V":(0,1)}
    return FiniteSCM(name,ed,xd,{r:F(1,4) for r in product((0,1),repeat=2)},
       {"X":Eq("X",("U",),{(0,):0,(1,):1}),
        "Y":Eq("Y",("X",) if direct else ("U",),{(0,):0,(1,):1}),
        "A":Eq("A",("V",),{(0,):0,(1,):1}),
        "B":Eq("B",("V",),{(0,):int(opposite),(1,):int(not opposite)})})

def multi(name,direct):
    ed={v:(0,1) for v in ("X","Y","Z","D")}
    return FiniteSCM(name,ed,{"U":(0,1)},{(0,):F(1,2),(1,):F(1,2)},
       {"X":Eq("X",("U",),{(0,):0,(1,):1}),
        "Y":Eq("Y",("X",) if direct else ("U",),{(0,):0,(1,):1}),
        "Z":Eq("Z",(),{():0}),
        "D":Eq("D",("X","Y","Z"),{r:all(r)*1 for r in product((0,1),repeat=3)})})

def tagged(name,kind):
    ed={v:(0,1) for v in ("X","Y","A","B")}
    return FiniteSCM(name,ed,{"U":(0,1)},{(0,):F(1,2),(1,):F(1,2)},
       {"X":Eq("X",("U",),{(0,):0,(1,):1}),
        "Y":Eq("Y",("X","U"),{(x,u):u if kind==0 else x*u if kind==1 else x for x,u in product((0,1),repeat=2)}),
        "A":Eq("A",(),{():int(kind==1)}),"B":Eq("B",(),{():int(kind==2)})})

def joint():
    return synthesize((pair("direct",True,False),pair("confounded",False,True)),
        {"A":(1,0),"B":(1,0)}, {},(),cost_budget=2,harm_budget=0)

def portfolio():
    return synthesize(tuple(tagged(str(i),i) for i in range(3)),{"A":(1,0),"B":(1,0)}, {},(),
                      cost_budget=2,harm_budget=0,max_query=1)

def two_do():
    return synthesize((multi("direct",True),multi("confounded",False)),{"D":(1,0)},
         {"X":{1:(1,1)},"Z":{1:(1,1)}},(),cost_budget=3,harm_budget=2,max_steps=1)

def revision_case():
    ms=(seed("a",False),seed("b",True))
    ds=(Design("x1",("Y",),(("X",1),),cost=F(1,32),harm=1,feasibility="SYNTHETIC_FEASIBLE"),)
    p=prepare(ms,("X","Y"),ms[0].distribution(("X","Y")),ds,events((1,1)),
              ("x1",)*4,F(1),8,retain_tied_models=True)
    models=from_revision(p,p["sha256"])
    return synthesize(models,{"Y":(1,0)},{"X":{0:(1,1),1:(1,1)}},
                     ((("X","Y"),()),(("Y",),(("X",1),))),cost_budget=2,harm_budget=1,max_steps=1)

class SynthesisTests(unittest.TestCase):
    def test_joint_not_marginal(self):
        r=joint()["selected"]
        self.assertEqual(r["designs"][0]["query"],["A","B"])
        self.assertEqual(r["worst_tv"],"1")
        self.assertEqual(len(r["designs"]),1)

    def test_distinguish_with_fresh_portfolio(self):
        r=portfolio()["selected"]
        self.assertEqual(r["worst_tv"],"1")
        self.assertEqual(r["best_single_worst_tv"],"0")
        self.assertEqual(len(r["designs"]),2)
        self.assertEqual({tuple(d["query"]) for d in r["designs"]},{("A",),("B",)})

    def test_multi_intervention(self):
        r=two_do()["selected"]
        self.assertEqual(r["designs"][0]["intervention"],[["X",1],["Z",1]])
        self.assertEqual(r["worst_tv"],"1/2")

    def test_falsification(self):
        p=joint();r=compare_observation(p,p["sha256"],(((0,1),),))
        self.assertEqual(r["zero_support_models"],["direct"])
        self.assertEqual(r["remaining_effects"],["0"])
        self.assertFalse(r["action_authorized"])

    def test_no_distinction(self):
        r=synthesize((pair("d",True,False),pair("c",False,True)),{"A":(1,0)}, {},(),
                    cost_budget=2,harm_budget=0)
        self.assertEqual(r["status"],"NO_DISCRIMINATING_ELIGIBLE_TEST")

    def test_joint_harm_budget(self):
        r=synthesize((multi("d",True),multi("c",False)),{"D":(1,0)},
            {"X":{1:(1,1)},"Z":{1:(1,1)}},(),cost_budget=3,harm_budget=1,max_steps=1)
        self.assertIsNone(r["selected"])
        self.assertGreater(r["counts"]["budget"],0)

    def test_known_population_excluded(self):
        r=synthesize((pair("d",True,False),pair("c",False,True)),{"A":(1,0),"B":(1,0)}, {},
            ((("A","B"),()),),cost_budget=2,harm_budget=0)
        self.assertIsNone(r["selected"])
        self.assertEqual(r["counts"]["covered"],3)

    def test_generated_scope_exhaustion(self):
        r=synthesize((pair("d",True,False),pair("c",False,True)),{"A":(1,0),"B":(1,0)}, {},
            (),cost_budget=2,harm_budget=0,max_designs=1)
        self.assertEqual(r["status"],"SEARCH_BUDGET_EXHAUSTED")
        self.assertIsNone(r["selected"])

    def test_revision_integration(self):
        r=revision_case()
        self.assertEqual(r["selected"]["designs"][0]["intervention"],[["X",0]])
        self.assertEqual(r["selected"]["worst_tv"],"1/10")
        self.assertEqual(set(r["selected"]["effects"].values()),{"9/10","1"})

    def test_tampered_proposal(self):
        p=joint();p["selected"]["cost"]="0"
        with self.assertRaises(ValueError):compare_observation(p,p["sha256"],(((0,1),),))

    def test_impossible_for_all(self):
        p=portfolio()
        # The fourth tag (1,1) is absent from all three models.
        r=compare_observation(p,p["sha256"],(((1,),),((1,),)))
        self.assertEqual(r["status"],"CLASS_REVIEW_REQUIRED")

    def test_deterministic(self):
        self.assertEqual(joint(),joint())

    def test_unknown_primitive(self):
        with self.assertRaises(ValueError):
            synthesize((pair("d",True,False),pair("c",False,True)),{"latent":(1,0)}, {},(),
                       cost_budget=2,harm_budget=0)
if __name__=="__main__":unittest.main()
