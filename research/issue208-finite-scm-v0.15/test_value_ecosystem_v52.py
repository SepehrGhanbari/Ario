import unittest
from copy import deepcopy
from itertools import product
from test_value_relations_v51 import initial
from predictive_revision import digest
from value_ecosystem_v52 import prepare,revise,forecast,STATES

ROLES=["freedom","knowledge","growth"]
REGIMES=["supportive","fragile","oscillatory"]
def step(g,s):
    f,k,x=s
    if g=="supportive":return (f|x,f,k)
    if g=="fragile":return (f^x,f&k,k)
    return (1-x,f,k)
def episode(g,s,i,mode="synthetic_clamp",y=None):
    return {"id":str(i),"source_ref":"synthetic:transition:"+str(i),"regime":g,"state":list(s),
            "next_state":list(step(g,s) if y is None else y),"mode":mode}
def fixture():
    ms,_,p=initial(budget=0)
    tr=[episode(g,s,g+str(i)) for g in REGIMES for i,s in enumerate(STATES[:-1])]
    return ms,p,tr
def setup(budget=3,allowed=None,training=None):
    ms,p,tr=fixture()
    a=prepare(ms,p,p["sha256"],ROLES,REGIMES,tr if training is None else training,allowed=REGIMES if allowed is None else allowed,budget=budget)
    return ms,p,a
def readout(q,i,y=None):
    return {"probe_sha256":digest(q),"episode":episode(q["regime"],q["state"],"fresh"+str(i),y=y)}
def run():
    ms,p,a=setup()
    for i in range(3):
        q=a["record"]["next_probe"]
        a=revise(ms,p,p["sha256"],a,a["sha256"],readout(q,i))
    return ms,p,a
class EcosystemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ms,cls.p,cls.a=setup();_,_,cls.z=run()
    def forecast(self,s,g,pulse,plan=None):
        z=self.z if plan is None else plan
        return forecast(self.ms,self.p,self.p["sha256"],z,z["sha256"],s,g,pulse=pulse)["record"]
    def test_rival_tables_and_frozen_probe(self):
        self.assertTrue(all(r["candidate_count"]==8 for r in self.a["record"]["reports"].values()))
        self.assertEqual(len(self.a["record"]["next_probe"]["possible_next"]),8)
        self.assertTrue(all(r["table"] is None for r in self.a["record"]["reports"].values()))
    def test_fresh_transition_resolves_rivals(self):
        self.assertTrue(all(r["candidate_count"]==1 and r["clamped_states"]==8 for r in self.z["record"]["reports"].values()))
        self.assertIsNone(self.z["record"]["next_probe"])
    def test_reinforcing_loop_and_basin(self):
        p=self.z["record"]["reports"]["supportive"]["profile"]
        self.assertTrue(any(x["kind"]=="POSITIVE_FEEDBACK_PATTERN" and len(x["roles"])==3 for x in p["loops"]))
        self.assertEqual({tuple(x["cycle"][0]) for x in p["attractors"]},{(0,0,0),(1,1,1)})
        self.assertTrue(any(x["one_bit_basin_exits"] for x in p["attractors"]))
    def test_negative_feedback_can_oscillate(self):
        p=self.z["record"]["reports"]["oscillatory"]["profile"]
        self.assertTrue(any(x["kind"]=="NEGATIVE_FEEDBACK_PATTERN" and len(x["roles"])==3 for x in p["loops"]))
        self.assertTrue(any(x["period"]>1 for x in p["attractors"]))
    def test_short_gain_long_loss(self):
        r=self.forecast([0,1,0],["fragile"]*8,{"role":"freedom","value":1})
        self.assertEqual(r["same_indicator_delta"][:2],[1,1])
        self.assertEqual(r["late_attractor_delta"][0],"-1")
        self.assertTrue(r["short_gain_long_loss"])
        self.assertEqual(r["baseline_terminal_cycle"],[[1,0,0]])
        self.assertEqual(r["pulse_terminal_cycle"],[[0,0,0]])
    def test_context_switch_changes_future(self):
        a=self.forecast([0,1,0],["fragile"]*8,{"role":"freedom","value":1})
        b=self.forecast([0,1,0],["fragile","supportive"]+["supportive"]*6,{"role":"freedom","value":1})
        self.assertNotEqual(a["pulse_path"],b["pulse_path"])
        self.assertFalse(b["short_gain_long_loss"])
    def test_ambiguous_forecast_abstains(self):
        r=self.forecast([0,1,0],["fragile"]*4,{"role":"freedom","value":1},self.a)
        self.assertEqual(r["status"],"UNRESOLVED_TRANSITION_RIVALS")
    def test_representation_collision_not_averaged(self):
        ms,p,tr=fixture();tr.append(episode("fragile",STATES[0],"conflict",y=(1,1,1)))
        _,_,a=setup(training=tr)
        self.assertEqual(a["record"]["reports"]["fragile"]["status"],"STATE_REPRESENTATION_COLLISION")
        self.assertIsNone(a["record"]["reports"]["fragile"]["table"])
    def test_sparse_coverage_does_not_invent_table(self):
        ms,p,tr=fixture();_,_,a=setup(training=tr[:3])
        self.assertEqual(a["record"]["reports"]["supportive"]["status"],"INSUFFICIENT_COVERAGE")
    def test_natural_observation_not_clamp(self):
        ms,p,tr=fixture()
        tr=[{**x,"mode":"natural"} for x in tr]+[episode(g,STATES[-1],"last"+g,mode="natural") for g in REGIMES]
        _,_,a=setup(training=tr,budget=1)
        self.assertTrue(all(r["clamped_states"]==0 for r in a["record"]["reports"].values()))
        self.assertEqual(a["record"]["next_probe"]["purpose"],"FALSIFICATION")
    def test_budget_permission_binding_and_tamper(self):
        _,_,a=setup(budget=0);self.assertIsNone(a["record"]["next_probe"])
        _,_,a=setup(allowed=[]);self.assertIsNone(a["record"]["next_probe"])
        q=self.a["record"]["next_probe"];o=readout(q,0);o["probe_sha256"]="0"*64
        with self.assertRaises(ValueError):revise(self.ms,self.p,self.p["sha256"],self.a,self.a["sha256"],o)
        bad=deepcopy(self.a);bad["record"]["causal_status"]="VERIFIED";bad["sha256"]=digest(bad["record"])
        with self.assertRaises(ValueError):revise(self.ms,self.p,self.p["sha256"],bad,bad["sha256"],readout(q,0))
    def test_duplicate_evidence_and_determinism(self):
        q=self.a["record"]["next_probe"];o=readout(q,0);o["episode"]["id"]=self.a["record"]["training"][0]["id"]
        with self.assertRaises(ValueError):revise(self.ms,self.p,self.p["sha256"],self.a,self.a["sha256"],o)
        self.assertEqual(self.z,run()[2]);self.assertFalse(self.z["record"]["action_authorized"])
if __name__=="__main__":unittest.main()
