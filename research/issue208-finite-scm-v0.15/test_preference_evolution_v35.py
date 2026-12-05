import unittest
from copy import deepcopy
from discovery_fixtures_v30 import problem
from collective_discovery_v30 import discover
from semantic_review_v32 import prepare,GENERATOR
from preference_evolution_v35 import start,append,assess,review_update
from predictive_revision import digest

def declaration(i,endorsement="endorsed",origin="unknown",pressure="unknown",setting="unknown",influence="unknown",binding=None,statement=None,ref=None):
    return {"id":"d"+str(i),"kind":"declaration","party":"A","subject":"a-confidentiality",
            "source_ref":ref or "synthetic:declaration:"+str(i),"statement":statement or "Synthetic declaration "+str(i),
            "endorsement":endorsement,"origin":origin,"pressure":pressure,"setting":setting,
            "influence":influence,"review_binding":binding}
def exposure(i,kind="new_option"):
    return {"id":"e"+str(i),"kind":"exposure","party":"A","subject":"a-confidentiality",
            "source_ref":"synthetic:exposure:"+str(i),"statement":"Synthetic exposure "+str(i),
            "exposure":kind,"reporter":"A"}
def history(*events,proposition_sha256=None):
    t=start("A","a-confidentiality",proposition_sha256=proposition_sha256)
    for e in events:t=append(t,t["sha256"],{**e,"proposition_sha256":proposition_sha256})
    return t
def report(*events):
    t=history(*events);return assess(t,t["sha256"])["record"]

def review_fixture():
    a=discover(problem())
    q=next(x for x in a["record"]["questions"] if x["party"]=="A" and x["kind"]=="MEANS_ALTERNATIVES" and x["target"]=="a-private")
    answer={"party":"A","question_id":q["id"],"answer":"I explicitly prefer the less restrictive privacy mechanism.","evidence_refs":["synthetic:answer"]}
    def model(system,data):
        if system==GENERATOR:
            return {"candidates":[{"interpretation":"Reduce the declared privacy threshold.",
                "support":[{"source":"answer","quote":answer["answer"]}],
                "patch":{"need_updates":[{"need_id":"a-confidentiality","statement":"Protect confidential work using a less restrictive mechanism.",
                    "weight":600,"requirements":[{"feature":"privacy","op":"gte","value":1}],"alternative_requirements":[]}]}}]}
        return {"critiques":[{"candidate_id":x["id"],"counterevidence":[],
                  "counterexample":"A less restrictive mechanism might not protect confidentiality.",
                  "question":"Is the exact proposed threshold what you intend?"} for x in data["drafts"]]}
    p=prepare(a,a["sha256"],answer,model,model_ref="scripted")
    b={"packet_sha256":p["sha256"],"candidate_id":p["record"]["candidates"][0]["id"]}
    d={**b,"party":"A","decision":"CONFIRM_EXACT","statement":"I confirm the displayed threshold and weight.","source_ref":"synthetic:confirmation"}
    return a,p,b,d

class PreferenceTests(unittest.TestCase):
    def test_prior_preference_and_formation_differ(self):
        a=report(declaration(0),exposure(1),declaration(2,origin="preexisting"))
        b=report(declaration(0,"not_endorsed"),exposure(1),declaration(2,origin="newly_formed",influence="learning"))
        self.assertEqual(a["origin_status"],"PRIOR_ENDORSEMENT_RECORDED")
        self.assertEqual(b["origin_status"],"FORMATION_SELF_REPORTED_WITH_EARLIER_NONENDORSEMENT")
        self.assertEqual(b["causal_origin"],"NOT_IDENTIFIED")
        self.assertEqual(b["reported_influences"],[{"event_id":"d2","reported_kind":"learning"}])

    def test_missing_baseline_is_not_negative_evidence(self):
        r=report(exposure(0),declaration(1,origin="newly_formed"))
        self.assertEqual(r["origin_status"],"FORMATION_SELF_REPORTED_BASELINE_INCOMPLETE")
        self.assertEqual(r["prior_nonendorsement_ids"],[])
        self.assertTrue(r["questions"])

    def test_unsure_is_not_nonendorsement(self):
        r=report(declaration(0,"unsure"),exposure(1),declaration(2,origin="newly_formed"))
        self.assertEqual(r["prior_nonendorsement_ids"],[])
        self.assertEqual(r["origin_status"],"FORMATION_SELF_REPORTED_BASELINE_INCOMPLETE")

    def test_conflicting_accounts_retained(self):
        r=report(declaration(0),exposure(1),declaration(2,origin="newly_formed"))
        self.assertEqual(r["origin_status"],"CONFLICTING_DECLARATIONS")
        self.assertIn("d0",r["origin_rivals"][0]["support"])
        self.assertIn("d2",r["origin_rivals"][0]["tension"])

    def test_learning_not_pressure(self):
        r=report(exposure(0,"information"),declaration(1,origin="changed_existing",influence="learning",pressure="none_reported"))
        self.assertEqual(r["origin_status"],"CHANGE_SELF_REPORTED")
        self.assertEqual(r["pressure_status"],"NO_CURRENT_PRESSURE_REPORTED")

    def test_pressure_report_separate_from_origin(self):
        r=report(declaration(0),exposure(1,"pressure_report"),declaration(2,pressure="reported",origin="preexisting"))
        self.assertEqual(r["origin_status"],"PRIOR_ENDORSEMENT_RECORDED")
        self.assertEqual(r["pressure_status"],"REPORTED_PRESSURE_UNRESOLVED")

    def test_context_reversal_not_proof_of_pressure(self):
        r=report(declaration(0,setting="shared"),declaration(1,"not_endorsed",setting="private"))
        self.assertTrue(r["context_sensitive_expression"])
        self.assertEqual(r["pressure_status"],"PRESSURE_UNKNOWN")
        self.assertEqual(r["freedom_or_consent"],"NOT_AUTHENTICATED")

    def test_private_reaffirmation_retains_prior_pressure(self):
        r=report(exposure(0,"pressure_report"),declaration(1,pressure="none_reported",setting="private"))
        self.assertEqual(r["pressure_status"],"PRIVATE_REAFFIRMATION_AFTER_REPORTED_PRESSURE")
        self.assertEqual(r["pressure_report_ids"],["e0"])
        self.assertEqual(r["freedom_or_consent"],"NOT_AUTHENTICATED")

    def test_later_exposure_makes_declaration_stale(self):
        r=report(declaration(0),exposure(1))
        self.assertFalse(r["fresh_declaration"])

    def test_replay_and_tamper(self):
        t=history(declaration(0),exposure(1))
        self.assertEqual(t,history(declaration(0),exposure(1)))
        bad=deepcopy(t);bad["record"]["events"][1]["previous_sha256"]="0"*64
        bad["sha256"]=digest(bad["record"])
        with self.assertRaises(ValueError):assess(bad,bad["sha256"])
        with self.assertRaises(ValueError):append(t,"0"*64,{**declaration(2),"proposition_sha256":None})

    def test_duplicate_and_cross_party_evidence_rejected(self):
        t=history(declaration(0))
        with self.assertRaises(ValueError):append(t,t["sha256"],{**declaration(0),"proposition_sha256":None})
        e={**declaration(1),"proposition_sha256":None};e["party"]="B"
        with self.assertRaises(ValueError):append(t,t["sha256"],e)

    @classmethod
    def setUpClass(cls):
        cls.a,cls.p,cls.b,cls.d=review_fixture()

    def update(self,*events,decision=None):
        t=history(*events,proposition_sha256=digest(self.p["record"]["candidates"][0]["patch"]))
        return review_update(self.a,self.a["sha256"],self.p,self.p["sha256"],
                             self.d if decision is None else decision,t,t["sha256"])["record"]

    def bound(self,i,**kwargs):
        return declaration(i,binding=self.b,statement=self.d["statement"],ref=self.d["source_ref"],**kwargs)

    def test_unknown_origin_does_not_block_current_confirmed_preference(self):
        r=self.update(self.bound(0,pressure="unknown"))
        self.assertEqual(r["status"],"CURRENT_DECLARATION_ACCEPTED_FOR_MODEL_ONLY")
        self.assertTrue(r["structured_edit_adopted"])
        self.assertEqual(r["assessment"]["origin_status"],"ORIGIN_UNRESOLVED")
        z=r["revision"]["record"]["revision"]["record"]
        self.assertNotEqual(z["new_problem_sha256"],z["prior_problem_sha256"])
        self.assertFalse(r["action_authorized"])

    def test_pressure_pause_preserves_model(self):
        r=self.update(exposure(0,"pressure_report"),self.bound(1,pressure="reported"))
        self.assertEqual(r["status"],"PRESSURE_REVIEW_REQUIRED")
        z=r["revision"]["record"]["revision"]["record"]
        self.assertEqual(z["new_problem_sha256"],z["prior_problem_sha256"])

    def test_private_reaffirmation_allows_declared_edit_without_consent_claim(self):
        r=self.update(exposure(0,"pressure_report"),self.bound(1,pressure="none_reported",setting="private"))
        self.assertTrue(r["structured_edit_adopted"])
        self.assertEqual(r["consent"],"NOT_AUTHENTICATED")

    def test_fresh_binding_and_current_endorsement_required(self):
        r=self.update(declaration(0))
        self.assertEqual(r["status"],"FRESH_BOUND_DECLARATION_REQUIRED")
        r=self.update(self.bound(0),exposure(1))
        self.assertEqual(r["status"],"FRESH_BOUND_DECLARATION_REQUIRED")
        r=self.update(self.bound(0,endorsement="unsure"))
        self.assertEqual(r["status"],"CURRENT_ENDORSEMENT_NOT_DECLARED")

    def test_old_need_version_cannot_be_used_as_current_proposition(self):
        t=history(self.bound(0),proposition_sha256="0"*64)
        with self.assertRaises(ValueError):
            review_update(self.a,self.a["sha256"],self.p,self.p["sha256"],self.d,t,t["sha256"])
        e={**declaration(1),"proposition_sha256":"1"*64}
        with self.assertRaises(ValueError):append(t,t["sha256"],e)

    def test_history_without_confirmation_does_not_update(self):
        d={**self.d,"decision":"UNSURE","candidate_id":None}
        r=self.update(self.bound(0),decision=d)
        self.assertFalse(r["structured_edit_adopted"])

if __name__=="__main__":unittest.main()
