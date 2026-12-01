import json
import unittest
from live_concept_v33 import propose, synthetic_observations
from test_concept_proposal_v31 import proposal

def reply():
    p = proposal()
    del p["origin"]
    for e in p["experiments"]:
        for k in ("cost","harm","feasibility"): del e[k]
    return {"decision":"PROPOSE","proposal":p}

class LiveConceptTests(unittest.TestCase):
    def run_model(self, value, **kw):
        return propose(synthetic_observations(),lambda s,o:json.dumps(value),
                       model_label="scripted test double",**kw)

    def test_model_not_given_target(self):
        def call(system, observations):
            self.assertNotIn("Recovery debt", json.dumps(observations))
            self.assertNotIn("Recovery debt", system)
            return json.dumps(reply())
        r=propose(synthetic_observations(),call,model_label="test")
        self.assertEqual(r["status"],"MODEL_CONCEPT_PROPOSED")
        self.assertEqual(r["plan"]["record"]["proposal"]["concept"]["name"],"Recovery debt")
        self.assertEqual(r["plan"]["record"]["selected"],[])
        self.assertEqual(r["measurement_status"],"NOT_EXECUTED")

    def test_caller_catalog(self):
        catalog={x:{"cost":1,"harm":0,"feasibility":"DECLARED_FEASIBLE"} for x in ("debt","pressure")}
        r=self.run_model(reply(),instrument_catalog=catalog)
        self.assertEqual(r["plan"]["record"]["selected"],["debt","pressure"])
        self.assertFalse(r["action_authorized"])

    def test_model_cannot_declare_permission(self):
        x=reply()
        x["proposal"]["experiments"][0]["harm"]=0
        r=self.run_model(x)
        self.assertEqual(r["status"],"MODEL_PROPOSAL_INVALID")

    def test_abstention(self):
        r=self.run_model({"decision":"ABSTAIN","reason":"insufficient observations"})
        self.assertEqual(r["status"],"MODEL_ABSTAINED")
        self.assertNotIn("plan",r)

    def test_transport_failure(self):
        def fail(*args): raise OSError("offline")
        r=propose(synthetic_observations(),fail,model_label="test")
        self.assertEqual(r["status"],"MODEL_CALL_FAILED")

    def test_no_residual_no_call(self):
        d=synthetic_observations()
        for row in d["episodes"]: row["outcome"]=1
        def fail(*args): self.fail("model called unnecessarily")
        self.assertEqual(propose(d,fail,model_label="test")["status"],"NO_RESIDUAL")

    def test_invalid_json_retained(self):
        r=propose(synthetic_observations(),lambda *a:'{"decision":1,"decision":2}',model_label="test")
        self.assertEqual(r["status"],"MODEL_PROPOSAL_INVALID")
        self.assertIn("raw_response",r)

    def test_missing_rival_rejected(self):
        x=reply()
        x["proposal"]["rivals"].pop()
        self.assertEqual(self.run_model(x)["status"],"MODEL_PROPOSAL_INVALID")

    def test_one_experiment_rejected(self):
        x=reply()
        x["proposal"]["experiments"].pop()
        self.assertEqual(self.run_model(x)["status"],"MODEL_PROPOSAL_INVALID")

if __name__=="__main__":
    unittest.main()
