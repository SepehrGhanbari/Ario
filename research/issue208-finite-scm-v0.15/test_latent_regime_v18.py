import sys,unittest
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from causal_scm import FiniteSCM,StructuralEquation as Eq
from test_revision_v16 import registry
from latent_regime_v18 import _alphabet,measure,invent,propose,evaluate,_predict

CTX={"K":0}
def world(task,n,kind="hidden",flip=F(1,4)):
    # External synthetic oracle. Only observed reports and fixed K enter learner.
    noise={"U":(0,1),**{"E"+str(i):(0,1) for i in range(1,n)}}
    mass={b:F(1,2)*prod_mass(b[1:],flip) for b in product((0,1),repeat=n)}
    eq={"K":Eq("K",(),{():0})}
    for i in range(n):
        report="R"+str(i); hidden="H"+str(i)
        if kind=="feedback":
            eq[report]=Eq(report,("U",),{(x,):x for x in (0,1)}) if i==0 else Eq(report,("R"+str(i-1),"E"+str(i)),{(a,b):a^b for a,b in product((0,1),repeat=2)})
        else:
            eq[hidden]=Eq(hidden,("U",),{(x,):x for x in (0,1)}) if i==0 else Eq(hidden,("H"+str(i-1),"E"+str(i)),{(a,b):a^b for a,b in product((0,1),repeat=2)})
            eq[report]=Eq(report,(hidden,),{(x,):x for x in (0,1)})
    if kind=="outside" and n>=3:
        eq["R2"]=Eq("R2",("H2","R0"),{(h,r):h^r for h,r in product((0,1),repeat=2)})
    return FiniteSCM(task,{k:(0,1) for k in eq},noise,mass,eq)

def prod_mass(bits,flip):
    p=F(1)
    for b in bits:p*=flip if b else 1-flip
    return p

def learned(kind="hidden",flip=F(1,4)):
    r=registry();a=_alphabet(r,r["sha256"])
    e=measure("train",world("train",2,kind,flip),("R0","R1"),CTX,a)
    return invent(r,r["sha256"],e)

def proposal(t,budget=2,permissions=("R0","R1"),harm=0):
    return propose(t,t["sha256"],"fresh",("R0","R1","R2"),CTX,permissions=permissions,
                   charges={k:(1,harm) for k in permissions},cost_budget=budget,harm_budget=0)

class LatentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.t=learned();cls.p=proposal(cls.t)
    def test_invent_from_sequence_not_model(self):
        e=self.t["theory"]["entity"]
        self.assertEqual(e["transition"],[["3/4","1/4"],["1/4","3/4"]])
        self.assertEqual(e["cardinality"],2)
        self.assertEqual(e["physical_existence"],"UNESTABLISHED")
        self.assertEqual(len(self.t["theory"]["candidates"]),3)
    def test_passive_equivalence(self):
        self.assertEqual(self.p["record"]["baseline"]["distinct_prediction_laws"],1)
        self.assertEqual(self.p["record"]["baseline"]["pairwise_tv_sum"],"0")
        self.assertEqual(learned("feedback")["theory"]["entity"],self.t["theory"]["entity"])
    def test_clamp_breaks_equivalence(self):
        d=self.p["record"]["selected"]
        self.assertEqual(d["clamp"],[0,0])
        self.assertEqual(d["distinct_prediction_laws"],2)
        self.assertEqual(d["pairwise_tv_sum"],"1/2")
        self.assertEqual(d["worst_pair_tv"],"0")
    def test_hidden_retains_open_loop_rival(self):
        r=evaluate(self.p,self.p["sha256"],world("fresh",3))
        self.assertEqual(set(r["remaining"]),{"LATENT_MARKOV_STATE","CORRELATED_OPEN_LOOP_SCHEDULE"})
        self.assertEqual(len(r["passive_matches"]),3)
        self.assertEqual(r["physical_existence"],"UNESTABLISHED")
    def test_open_loop_real_oracle_equivalence(self):
        # A different SCM: all report bits are jointly distributed exogenous
        # coordinates. There are no endogenous evolving hidden states.
        n=3; reports=("R0","R1","R2")
        noise={"T"+str(i):(0,1) for i in range(n)}
        mass={b:F(1,2)*prod_mass(tuple(b[i]^b[i-1] for i in range(1,n)),F(1,4))
              for b in product((0,1),repeat=n)}
        eq={"K":Eq("K",(),{():0})}
        for i,v in enumerate(reports):
            eq[v]=Eq(v,("T"+str(i),),{(x,):x for x in (0,1)})
        tape=FiniteSCM("open-loop",{v:(0,1) for v in eq},noise,mass,eq)
        hidden=world("hidden",n)
        for clamp in [None]+[(i,b) for i in range(n-1) for b in (0,1)]:
            a=measure("tape",tape,reports,CTX,self.p["record"]["alphabet"],clamp)
            b=measure("hidden",hidden,reports,CTX,self.p["record"]["alphabet"],clamp)
            self.assertEqual(a["law"],b["law"])
        self.assertEqual(set(evaluate(self.p,self.p["sha256"],tape)["remaining"]),
                         {"LATENT_MARKOV_STATE","CORRELATED_OPEN_LOOP_SCHEDULE"})
    def test_feedback_world(self):
        r=evaluate(self.p,self.p["sha256"],world("fresh",3,"feedback"))
        self.assertEqual(r["remaining"],["OBSERVED_REPORT_FEEDBACK"])
        self.assertFalse(r["action_authorized"])
    def test_outside_world(self):
        r=evaluate(self.p,self.p["sha256"],world("fresh",3,"outside"))
        self.assertEqual(r["status"],"ALL_EXPLANATIONS_FALSIFIED")
    def test_iid_no_invention(self):
        self.assertEqual(learned(flip=F(1,2))["status"],"IID_SUFFICIENT_NO_LATENT_NECESSITY")
    def test_constant_no_invention(self):
        r=registry();a=_alphabet(r,r["sha256"])
        e=measure("train",world("train",2),("R0","R1"),CTX,a)
        e["law"]=[{"bits":[0,0],"mass":"1"}]
        self.assertEqual(invent(r,r["sha256"],e)["status"],"NO_CONFLICT_AT_FIXED_CONTEXT")
    def test_nonstationary_abstention(self):
        r=registry();a=_alphabet(r,r["sha256"])
        e=measure("train",world("train",2),("R0","R1"),CTX,a)
        e["law"]=[{"bits":[0,1],"mass":"1"}]
        self.assertEqual(invent(r,r["sha256"],e)["status"],"NONSTATIONARY_OUTSIDE_GRAMMAR")
    def test_permission_budget_harm(self):
        for p in (proposal(self.t,0),proposal(self.t,permissions=()),proposal(self.t,harm=1)):
            self.assertEqual(p["status"],"NO_FEASIBLE_DISCRIMINATING_PROBE")
    def test_only_permitted_report(self):
        p=proposal(self.t,permissions=("R1",))
        self.assertEqual(p["record"]["selected"]["clamp"][0],1)
    def test_context_drift(self):
        with self.assertRaises(ValueError):measure("fresh",world("fresh",3),("R0","R1","R2"),{"K":1},self.p["record"]["alphabet"])
    def test_tamper(self):
        p=deepcopy(self.p);p["record"]["selected"]["clamp"]=[1,1]
        with self.assertRaises(ValueError):evaluate(p,self.p["sha256"],world("fresh",3))
    def test_probability_normalization(self):
        e=self.t["theory"]["entity"]
        for k in self.t["theory"]["candidates"]:
            for n in (2,3,4):
                for clamp in [None]+[(i,b) for i in range(n-1) for b in (0,1)]:
                    self.assertEqual(sum(_predict(e,k,n,clamp).values()),1)
    def test_repeatable(self):
        self.assertEqual(self.t,learned());self.assertEqual(self.p,proposal(self.t))
    def test_bad_mass(self):
        r=registry();e=deepcopy(self.t["theory"]["evidence"]);e["law"][0]["mass"]="1"
        with self.assertRaises(ValueError):invent(r,r["sha256"],e)

if __name__=="__main__":unittest.main()
