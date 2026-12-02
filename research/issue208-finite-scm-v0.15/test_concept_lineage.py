"""Three-generation synthetic replay and historical fragment recovery."""
import json
import unittest
from test_concept_proposal_v31 import dataset, plan, proposal, reading
from test_concept_failure_learning import CATALOG
from concept_lineage import start, observe, advance, inspect, freeze_composition, record_composition

def model(n):
    p = proposal()
    p.pop("origin")
    p["concept"]["name"] = "Recovery model " + str(n)
    p["concept"]["definition"] = "Recovery definition " + str(n)
    p["concept"]["measurement"] = "Recovery measurement " + str(n)
    p["experiments"][0]["protocol"] = "New debt protocol " + str(n)
    for e in p["experiments"]:
        for k in ("cost","harm","feasibility"):
            e.pop(k)
    return json.dumps({"decision":"PROPOSE","proposal":p})

def rows(n, outcome="OTHER"):
    return [reading(e, y, evidence_id=f"g{n}-{e}", source_ref=f"g{n}:{e}")
            for e,y in (("debt",outcome),("pressure","LOW"))]

def root():
    p = plan()
    return start(dataset(), p, p["sha256"])

def read(h, n, outcome="OTHER"):
    return observe(h,h["sha256"],rows(n,outcome))

def step(h, n, call=None):
    return advance(h,h["sha256"],(lambda *_:model(n)) if call is None else call,
                   model_label="scripted-double",instrument_catalog=CATALOG,budget=2)

def three():
    h = step(read(root(),0),1)
    h = step(read(h,1),2)
    return read(h,2,"HIGH")

def comp(h, a=(0,"pressure","DEBT"), c=(2,"debt","DEBT"), budget=2):
    return freeze_composition(h,h["sha256"],a,c,budget=budget)

def recover(h, q, outcome="LOW", quality="DECLARED_PASS"):
    r = [reading("pressure",outcome,evidence_id="recover-old",source_ref="recover:old",
                 calibration=quality),
         reading("debt","HIGH",evidence_id="recover-current",source_ref="recover:current")]
    return record_composition(h,h["sha256"],q,q["sha256"],r)

class LineageTests(unittest.TestCase):
    def test_three_generations_and_links(self):
        h=three()
        gs=h["record"]["generations"]
        self.assertEqual(len(gs),3)
        self.assertEqual(gs[2]["parent_plan_sha256"],gs[1]["plan"]["sha256"])
        self.assertEqual(gs[0]["readout"]["evaluation"]["status"],"ALL_DECLARED_RIVALS_CONTRADICTED")
        self.assertEqual(gs[2]["readout"]["evaluation"]["survivors"],["DEBT"])
        self.assertFalse(h["record"]["action_authorized"])

    def test_history_reaches_model_including_counterevidence(self):
        h=read(step(read(root(),0),1),1)
        calls=[]
        def call(s,o):
            calls.append(o)
            return model(2)
        out=step(h,2,call)
        old=calls[0]["history"]["prior_generations"]
        self.assertTrue(any(x["local_status"]=="LOCALLY_CONTRADICTED" for x in old))
        self.assertTrue(any(x["local_status"]=="LOCALLY_COMPATIBLE" for x in old))
        self.assertEqual(out["record"]["generations"][1]["attempts"][0]
                         ["actual_history_request"]["observations"],calls[0])

    def test_ancestral_fragment_not_whole_theory(self):
        h=three()
        f=next(x for x in inspect(h,h["sha256"])["fragments"]
               if (x["generation"],x["experiment_id"],x["rival_id"])==(0,"pressure","DEBT"))
        self.assertEqual(f["global_status"],"CONTRADICTED")
        self.assertEqual(f["local_status"],"LOCALLY_COMPATIBLE")
        q=comp(h)
        r=recover(h,q)["record"]["recoveries"][0]
        self.assertEqual(r["status"],"JOINT_PREDICTIONS_COMPATIBLE_ON_DECLARED_FRESH_READINGS")
        self.assertEqual(r["scientific_improvement"],"NOT_ESTABLISHED")

    def test_composition_refutation_retained(self):
        h=three()
        r=recover(h,comp(h),"HIGH")["record"]["recoveries"][0]
        self.assertEqual(r["status"],"COMPOSITION_REFUTED")

    def test_unusable_measurement_unresolved(self):
        h=three()
        r=recover(h,comp(h),quality="UNKNOWN")["record"]["recoveries"][0]
        self.assertEqual(r["status"],"COMPOSITION_UNRESOLVED")

    def test_no_failed_fragment_or_same_scope_or_budget(self):
        h=three()
        with self.assertRaises(ValueError): comp(h,a=(0,"debt","DEBT"))
        with self.assertRaises(ValueError): comp(h,c=(2,"pressure","DEBT"))
        with self.assertRaises(ValueError): comp(h,budget=1)

    def test_global_id_and_source_reuse(self):
        h=step(read(root(),0),1)
        for key,value in (("evidence_id","g0-debt"),("source_ref","g0:debt")):
            r=rows(1);r[0][key]=value
            with self.assertRaises(ValueError): observe(h,h["sha256"],r)

    def test_recovery_reuse_rejected(self):
        h=three()
        h=recover(h,comp(h))
        with self.assertRaises(ValueError): recover(h,comp(h))

    def test_abstention_keeps_attempt_without_new_generation(self):
        h=read(root(),0)
        a=step(h,1,lambda *_:'{"decision":"ABSTAIN","reason":"Insufficient evidence"}')
        self.assertEqual(len(a["record"]["generations"]),1)
        self.assertEqual(a["record"]["generations"][0]["attempts"][0]["revision"]["record"]["status"],
                         "MODEL_ABSTAINED")
        self.assertEqual(len(step(a,1)["record"]["generations"]),2)

    def test_stale_composition_and_tamper_rejected(self):
        h=three();q=comp(h);updated=recover(h,q)
        with self.assertRaises(ValueError): recover(updated,q)
        old=h["sha256"];h["record"]["generations"].pop()
        with self.assertRaises(ValueError): inspect(h,old)

    def test_surviving_rival_not_forced_to_revise(self):
        h=read(root(),0,"HIGH")
        with self.assertRaises(ValueError): step(h,1,lambda *_:self.fail("unexpected call"))
