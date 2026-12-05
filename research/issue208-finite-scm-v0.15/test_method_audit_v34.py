import json
import unittest
from pathlib import Path
from method_audit_v34 import AXES, freeze_audit, diagnose, compare_revision, revise_proposal
from unknown_variable_v29 import digest
from live_concept_v33 import synthetic_observations
from test_concept_proposal_v31 import plan
from test_live_concept_v33 import reply

def controls():
    return {x:{"id":x+"-control","procedure":"Compare against reserved reference case.",
               "reference":"declared synthetic reference","expected":"MATCH"} for x in AXES}

def reading(axis, observed="MATCH", **kw):
    return dict({"axis":axis,"control_id":axis+"-control","evidence_id":"new-"+axis,
                 "source_ref":"case-"+axis,"observed":observed,"quality":"DECLARED_USABLE"},**kw)

class MethodAuditTests(unittest.TestCase):
    def setUp(self):
        p=plan()
        self.audit=freeze_audit(p,p["sha256"],controls())

    def report(self, failures=()):
        return diagnose(self.audit,self.audit["sha256"],
                        [reading(x,"MISMATCH" if x in failures else "MATCH") for x in AXES])

    def test_each_axis_distinct(self):
        for axis in AXES:
            with self.subTest(axis=axis):
                r=self.report([axis])
                self.assertEqual(r["failed_controls"],[axis])
                self.assertEqual(r["status"],"SINGLE_DECLARED_CONTROL_FAILURE")
                self.assertEqual(r["unique_cause"],"NOT_ESTABLISHED")

    def test_multiple_failures(self):
        self.assertEqual(self.report(AXES)["status"],"MULTIPLE_CONTROL_FAILURES")

    def test_unknown_not_failure(self):
        r=diagnose(self.audit,self.audit["sha256"],[reading("CONCEPT","MISMATCH",quality="UNKNOWN")])
        self.assertEqual(r["failed_controls"],[])
        self.assertEqual(r["status"],"INSUFFICIENT_CONTROL_EVIDENCE")

    def test_failed_with_unresolved(self):
        r=diagnose(self.audit,self.audit["sha256"],[reading("INSTRUMENT","MISMATCH")])
        self.assertEqual(r["status"],"CONTROL_FAILURE_WITH_UNRESOLVED_RIVALS")

    def test_all_pass_not_unique_cause(self):
        self.assertEqual(self.report()["status"],"NO_FAILURE_IN_DECLARED_CONTROLS")

    def test_reused_training_id(self):
        eid=self.audit["record"]["training_ids"][0]
        with self.assertRaises(ValueError):
            diagnose(self.audit,self.audit["sha256"],[reading("CONCEPT",evidence_id=eid)])

    def test_tampering(self):
        self.audit["record"]["controls"]["CONCEPT"]["expected"]="CHANGED"
        with self.assertRaises(ValueError): self.report()

    def compare(self,p,c):
        return compare_revision(p,c,digest(p),digest(c),{x:"case-"+x for x in AXES})

    def test_improved_without_regression(self):
        r=self.compare(self.report(["INSTRUMENT"]),self.report())
        self.assertEqual(r["status"],"IMPROVED_ON_DECLARED_CONTROLS")
        self.assertFalse(r["adoption_authorized"])

    def test_regression_even_with_gain(self):
        r=self.compare(self.report(["INSTRUMENT"]),self.report(["THEORY_LINK"]))
        self.assertEqual(r["status"],"REGRESSION")

    def test_tie_not_improvement(self):
        self.assertEqual(self.compare(self.report(),self.report())["status"],"NO_DEMONSTRATED_IMPROVEMENT")

    def test_incomplete_comparison(self):
        child=diagnose(self.audit,self.audit["sha256"],[])
        self.assertEqual(self.compare(self.report(),child)["status"],"INCOMPLETE_COMPARISON")

    def test_actual_retained_failure_replay(self):
        previous=json.loads(Path(__file__).with_name("retained_live_failure_v33.json").read_text(encoding="utf-8"))["record"]
        calls=[]
        def call(system,obs):
            calls.append(obs)
            self.assertEqual(obs["revision_feedback"]["validation_error"],"need competing tests")
            return json.dumps(reply())
        r=revise_proposal(synthetic_observations(),call,model_label="scripted",previous=previous)
        self.assertEqual(len(calls),1)
        self.assertEqual(r["attempts"][0],previous)
        self.assertEqual(r["status"],"MODEL_CONCEPT_PROPOSED")
        self.assertEqual(r["scientific_improvement"],"NOT_ESTABLISHED")
        self.assertEqual(r["attempts"][1]["actual_revision_request_sha256"],digest(r["attempts"][1]["actual_revision_request"]))

    def test_revision_failure_retained(self):
        def call(*args): return "{}"
        r=revise_proposal(synthetic_observations(),call,model_label="scripted")
        self.assertEqual(len(r["attempts"]),2)
        self.assertEqual(r["status"],"MODEL_PROPOSAL_INVALID")

if __name__=="__main__":
    unittest.main()
