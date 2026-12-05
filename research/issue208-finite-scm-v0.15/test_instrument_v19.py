import sys, unittest
from pathlib import Path
from fractions import Fraction as F
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from test_latent_regime_v18 import learned, proposal, world
from latent_regime_v18 import evaluate as prior_evaluate
from predictive_revision import digest
from experiment_design import tv
from instrument_v19 import synthesize,evaluate,DYNAMIC,TAPE

def parent(kind="hidden"):
    t=learned();p=proposal(t);e=prior_evaluate(p,p["sha256"],world("fresh",3,kind))
    return t,p,e

def make(kind="hidden",**kwargs):
    t,p,e=parent(kind)
    return synthesize(t,t["sha256"],p,p["sha256"],e,digest(e),**kwargs)

def oracle(spec,kind,error=F(1,4)):
    """Separate simulated process: track writes as they occur, not predicted bits."""
    first={}
    n=3
    if kind in ("tape","late_copy"):
        for slot in range(n):first[slot]=0
    events=[]
    for epoch in range(n):
        if kind=="dynamic":first[epoch]=epoch
        if kind=="late_copy" and epoch:events.append(("COMMIT",epoch,epoch)) # mislabeled copy
        for slot,t in first.items():
            if t==epoch:events.append(("COMMIT",epoch,slot))
        events.append(("REPORT",epoch,epoch))
    bit=int(any(k==spec["event"] and s==spec["slot"] and spec["window"][0]<=t<=spec["window"][1] for k,t,s in events))
    return [{"bits":[b],"mass":str(p)} for b,p in sorted([(bit,1-error),(1-bit,error)]) if p]

class InstrumentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.i=make()
    def test_all_existing_probes_equivalent(self):
        rows=self.i["record"]["existing_probe_laws"]
        self.assertEqual(len(rows),5)
        self.assertEqual({x["tv"] for x in rows},{"0"})
    def test_synthesized_not_supplied_sensor(self):
        r=self.i["record"];s=r["selected"]
        self.assertEqual(s["spec"],{"event":"COMMIT","slot":1,"window":[0,0]})
        self.assertEqual(s["ideal"],{DYNAMIC:0,TAPE:1})
        self.assertEqual(s["max_symmetric_bit_error"],"1/4")
        self.assertEqual(len(r["instrument_candidates"]),7)
        self.assertEqual(self.i["status"],"HYPOTHETICAL_INSTRUMENT_SPECIFICATION")
        self.assertEqual(r["physical_feasibility"],"UNKNOWN")
    def test_dynamic_and_tape_distinguished(self):
        for kind,key in (("dynamic",DYNAMIC),("tape",TAPE)):
            law=oracle(self.i["record"]["selected"]["spec"],kind)
            e=evaluate(self.i,self.i["sha256"],law,measurement_id=kind,error_rate=F(1,4))
            self.assertEqual(e["matching"],[key])
            self.assertEqual(e["status"],"CONDITIONAL_OPERATIONAL_MATCH")
            self.assertEqual(e["actual_channel_tv"],"1/2")
            self.assertEqual(e["physical_existence"],"UNESTABLISHED")
            self.assertFalse(e["action_authorized"])
    def test_precision_threshold(self):
        self.assertEqual(make(calibrated_error_bound="1/4")["status"],"INSTRUMENT_REQUIREMENTS_MET_IN_DECLARED_CHANNEL")
        self.assertEqual(make(calibrated_error_bound="1/3")["status"],"NO_INSTRUMENT_MEETS_TARGET")
        self.assertEqual(make(minimum_tv="3/4")["record"]["selected"]["max_symmetric_bit_error"],"1/8")
    def test_no_information_channel(self):
        e=evaluate(self.i,self.i["sha256"],oracle(self.i["record"]["selected"]["spec"],"dynamic",F(1,2)),measurement_id="blind",error_rate=F(1,2))
        self.assertEqual(e["status"],"BELOW_REQUIRED_DISCRIMINATION")
        self.assertEqual(set(e["matching"]),{DYNAMIC,TAPE})
    def test_outside_channel_law(self):
        e=evaluate(self.i,self.i["sha256"],[{"bits":[0],"mass":"1/2"},{"bits":[1],"mass":"1/2"}],measurement_id="outside",error_rate=F(1,4))
        self.assertEqual(e["status"],"ALL_OPERATIONAL_REFINEMENTS_FALSIFIED")
    def test_late_copy_counterexample_to_another_predicate(self):
        # A copy misclassified as first commit spoofs the post-boundary sensor.
        spec={"event":"COMMIT","slot":1,"window":[1,1]}
        self.assertEqual(oracle(spec,"dynamic"),oracle(spec,"late_copy"))
        self.assertNotEqual(oracle(spec,"tape"),oracle(spec,"late_copy"))
        self.assertIn("DISTINGUISH_FIRST_COMMIT_FROM_COPY_OR_READ",self.i["record"]["requirements"])
    def test_observed_feedback_no_expansion(self):
        self.assertEqual(make("feedback")["status"],"NO_TARGET_EQUIVALENCE")
    def test_wrong_evidence_digest(self):
        t,p,e=parent()
        with self.assertRaises(ValueError):synthesize(t,t["sha256"],p,p["sha256"],e,"wrong")
    def test_forged_survivor_even_with_rehash(self):
        t,p,e=parent();e["remaining"]=[DYNAMIC]
        with self.assertRaises(ValueError):synthesize(t,t["sha256"],p,p["sha256"],e,digest(e))
    def test_tampered_instrument(self):
        q=deepcopy(self.i);q["record"]["selected"]["ideal"][DYNAMIC]=1
        with self.assertRaises(ValueError):evaluate(q,self.i["sha256"],[{"bits":[0],"mass":"1"}],measurement_id="x",error_rate=0)
    def test_deterministic(self):
        self.assertEqual(self.i,make())

if __name__=="__main__":unittest.main()
