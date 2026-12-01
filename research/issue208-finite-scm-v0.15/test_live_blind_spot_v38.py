import json
import unittest
from blind_spot_v38 import audit
from live_blind_spot_v38 import generate
from test_blind_spot_v38 import setup,rows,lineage

def packet():
    f=setup()
    return audit(f,f["sha256"],rows("fresh",True),lineage(),[],budget=2)

def proposal():
    return {"decision":"PROPOSE","name":"Independent reference reading",
            "principle":"Different observation process","protocol":"Compare matched cases",
            "avoided_dependencies":["clock"],"new_dependencies":["new_reference"],
            "calibration":"Use declared independent standard",
            "rival_predictions":{"CONSENSUS_VALID":"agree with tools","COMMON_ERROR":"agree with reference","REFERENCE_ERROR":"disagree with reference"},
            "limitations":"hypothetical independence"}

class LiveBlindSpotTests(unittest.TestCase):
    def test_no_authored_probe_in_prompt(self):
        def call(system,context):
            self.assertNotIn("probes",context)
            self.assertIn("clock",context["common_dependencies"])
            return json.dumps(proposal())
        r=generate(packet(),call)
        self.assertEqual(r["status"],"MODEL_ALTERNATE_BASIS_PROPOSED")
        self.assertEqual(r["validation"],"STRUCTURAL_ONLY")
        self.assertFalse(r["action_authorized"])

    def test_model_cannot_assert_authority(self):
        p=proposal();p["feasibility"]="VERIFIED"
        self.assertEqual(generate(packet(),lambda *a:json.dumps(p))["status"],"MODEL_ALTERNATE_BASIS_FAILED")

    def test_unknown_avoided_root_rejected(self):
        p=proposal();p["avoided_dependencies"]=["invented"]
        self.assertEqual(generate(packet(),lambda *a:json.dumps(p))["status"],"MODEL_ALTERNATE_BASIS_FAILED")

    def test_abstain(self):
        r=generate(packet(),lambda *a:json.dumps({"decision":"ABSTAIN","reason":"No adequate alternative"}))
        self.assertEqual(r["status"],"MODEL_ABSTAINED")

    def test_bad_json(self):
        self.assertEqual(generate(packet(),lambda *a:"not JSON")["status"],"MODEL_ALTERNATE_BASIS_FAILED")

if __name__=="__main__": unittest.main()
