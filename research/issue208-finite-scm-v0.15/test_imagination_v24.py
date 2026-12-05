import sys,unittest
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from causal_scm import FiniteSCM,StructuralEquation as Eq
from test_latent_regime_v18 import learned
from test_method_evolution_v21 import evolved
from test_metacognition_v22 import historical,LEGACY,NEW
from metacognition_v22 import learn
from imagination_v24 import imagine,self_futures,propose,evaluate,_project
from latent_regime_v18 import _law

def oracle(kind,n=4):
    # Separate SCM implementation using correlated exogenous report tape.
    # The flip process has stationary first flip probability 1/4.
    # 'persistent' repeats its initial flip; 'alternate' never flips twice.
    noise={"U"+str(i):(0,1) for i in range(n)}
    mass={}
    for bits in product((0,1),repeat=n):
        flips=[a^b for a,b in zip(bits,bits[1:])]
        p=F(1,2)*(F(1,4) if flips[0] else F(3,4))
        for a,b in zip(flips,flips[1:]):
            q=F(1,4) if kind=="baseline" else F(a) if kind=="persistent" else F(0) if a else F(1,3)
            p*=q if b else 1-q
        mass[bits]=p
    if kind=="outside":mass={bits:F(int(not any(bits))) for bits in mass}
    eq={"K":Eq("K",(),{():0})}
    for i in range(n):eq["R"+str(i)]=Eq("R"+str(i),("U"+str(i),),{(b,):b for b in (0,1)})
    return FiniteSCM("fresh-"+kind,{k:(0,1) for k in eq},noise,mass,eq)

def build(horizon=4):
    t=learned()
    return imagine(t,t["sha256"],horizon=horizon)

def pick(w,budget=3,allowed=(0,1,2,3)):
    return propose(w,w["sha256"],"fresh",budget=budget,allowed_indices=allowed)

class ImaginationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.w=build()
    def test_worlds_preserve_evidence(self):
        r=self.w["record"]
        self.assertEqual(len(r["worlds"]),9)
        self.assertEqual(sum(w["kind"]=="BASELINE_MARKOV" for w in r["worlds"]),1)
        self.assertEqual(len({str(w["future_law"]) for w in r["worlds"]}),9)
        for w in r["worlds"]:
            law=_law(w["future_law"],4)
            for i in range(3):self.assertEqual(_project(law,(i,i+1)),_law(r["initial_pair"],2))
    def test_question_not_given(self):
        p=pick(self.w)["record"]["question"]
        self.assertGreater(p["distinct_laws"],1)
        self.assertLessEqual(p["cost"],3)
        self.assertTrue(any(i>=2 for i in p["indices"]))
        self.assertTrue(all(q["indices"] not in ([0,1],[1,2],[2,3]) for q in self.w["record"]["questions"]))
    def test_future_oracles(self):
        p=pick(self.w)
        found=[]
        for kind in ("baseline","persistent","alternate"):
            x=evaluate(self.w,self.w["sha256"],p,p["sha256"],oracle(kind),("R0","R1","R2","R3"),{"K":0})["record"]
            self.assertTrue(x["remaining"])
            self.assertFalse(x["action_authorized"])
            found.append(x["observed_law"])
        self.assertEqual(len({str(x) for x in found}),3)
    def test_outside_world(self):
        p=pick(self.w)
        x=evaluate(self.w,self.w["sha256"],p,p["sha256"],oracle("outside"),("R0","R1","R2","R3"),{"K":0})["record"]
        self.assertEqual(x["status"],"ALL_IMAGINED_WORLDS_FALSIFIED")
    def test_imagined_self_future_risks(self):
        e=evolved();m=learn(e,e["sha256"],historical())
        x=self_futures(self.w,self.w["sha256"],m,m["sha256"],{"0":LEGACY,"1":NEW})["record"]
        risks={F(w["probability_of_two_consecutive_context_changes"]) for w in x["reports"]}
        self.assertIn(F(0),risks);self.assertIn(F(1,4),risks)
        self.assertEqual(len({str(w["expected_fixed_strategy_totals"]) for w in x["reports"]}),1)
        self.assertEqual(x["status"],"IMAGINED_SELF_FUTURES_NOT_FORECAST")
    def test_longer_horizon(self):
        w=build(6)
        self.assertEqual(len(w["record"]["worlds"]),9)
        self.assertTrue(all(len(row["bits"])==6 for v in w["record"]["worlds"] for row in v["future_law"]))
    def test_no_budget_or_permission(self):
        self.assertIsNone(pick(self.w,1)["record"]["question"])
        self.assertIsNone(pick(self.w,3,(0,1))["record"]["question"])
    def test_tamper(self):
        x=deepcopy(self.w);x["record"]["worlds"][0]["rule"][0]["p_next_one"]="0" if x["record"]["worlds"][0]["rule"][0]["p_next_one"]!="0" else "1"
        with self.assertRaises(ValueError):propose(x,self.w["sha256"],"new",budget=3,allowed_indices=(0,1,2,3))
    def test_determinism(self):self.assertEqual(self.w,build())
    def test_wrong_context(self):
        p=pick(self.w)
        with self.assertRaises(ValueError):evaluate(self.w,self.w["sha256"],p,p["sha256"],oracle("baseline"),("R0","R1","R2","R3"),{"K":1})

if __name__=="__main__":unittest.main()
