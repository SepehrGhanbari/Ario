import sys,unittest
from pathlib import Path
from copy import deepcopy
from discovery_fixtures_v30 import problem,responses_for
from collective_discovery_v30 import discover
from semantic_review_v32 import prepare,resolve,revise,GENERATOR,CRITIC,prepare_clarification,CLARIFY_GENERATOR,CLARIFY_CRITIC
from predictive_revision import digest

def fixture():
    return discover(problem(),question_budget=16)

def raw(r):
    return {k:deepcopy(r[k]) for k in ("party","question_id","answer","evidence_refs")}

class SyntheticModel:
    """Scripted model double; not evidence of actual language understanding."""
    def __init__(self,response):
        self.response=response;self.calls=[]
    def __call__(self,system,data):
        self.calls.append(deepcopy(data))
        if system==GENERATOR:
            r=self.response
            return {"candidates":[
                {"interpretation":"The proposed additional outcome and means may be important, subject to confirming every operational field.",
                 "support":[{"source":"answer","quote":r["answer"]}],
                 "patch":{k:deepcopy(v) for k,v in r.items() if k not in raw(r)}},
                {"interpretation":"This could be an exploratory suggestion rather than a new requirement.",
                 "support":[{"source":"answer","quote":r["answer"]}],"patch":{}}]}
        if system==CRITIC:
            return {"critiques":[{"candidate_id":x["id"],"counterevidence":[],
                 "counterexample":"The party may accept an arrangement without the suggested new capability.",
                 "question":"Which outcome and conditions matter, if any? Neither or unsure is valid."}
                 for x in data["drafts"]]}
        raise AssertionError("Unexpected prompt")

def packet(a,r):
    return prepare(a,a["sha256"],raw(r),SyntheticModel(r),model_ref="scripted-test-double")

def decision(p,mode="CONFIRM_EXACT",index=0):
    r=p["record"]
    return {"packet_sha256":p["sha256"],"party":r["answer"]["party"],"decision":mode,
            "candidate_id":r["candidates"][index]["id"] if mode=="CONFIRM_EXACT" else None,
            "statement":"I confirm the exact displayed structured declaration." if mode=="CONFIRM_EXACT" else "Not confirmed.",
            "source_ref":"synthetic:separate-party-decision"}

def item(p,d=None):
    return {"packet":p,"packet_sha256":p["sha256"],"decision":d}

class SemanticReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=fixture();cls.h=cls.a["sha256"];cls.responses=responses_for(cls.a)
        cls.packets=[packet(cls.a,r) for r in cls.responses]

    def test_two_passes_and_distinct_readings(self):
        m=SyntheticModel(self.responses[0])
        p=prepare(self.a,self.h,raw(self.responses[0]),m,model_ref="scripted-test-double")
        self.assertEqual(p,self.packets[0]);self.assertEqual(len(m.calls),2)
        self.assertEqual(len(p["record"]["candidates"]),2)
        self.assertIsNone(p["record"]["selected"])
        self.assertNotIn("prior:eb1",m.calls[0]["sources"])
        self.assertTrue(all(x["critique"]["counterexample"] for x in p["record"]["candidates"]))
        self.assertGreater(p["record"]["candidates"][0]["contrast"]["changed_original_configurations"],0)

    def test_pending_text_leaves_model_unchanged(self):
        z=revise(self.a,self.h,[item(p) for p in self.packets])["record"]
        r=z["revision"]["record"]
        self.assertEqual(r["new_problem_sha256"],r["prior_problem_sha256"])
        self.assertTrue(all(x["status"]=="PENDING" for x in z["reviews"]))

    def test_confirmed_joint_solution(self):
        z=revise(self.a,self.h,[item(p,decision(p)) for p in self.packets])["record"]
        r=z["revision"]["record"]
        self.assertEqual(r["status"],"NEW_FUTURE_DISCOVERED")
        self.assertEqual(r["selected_capability_ids"],["extended-window","secure-channel"])
        self.assertTrue(r["selected_capability_combination_not_preproposed"])
        self.assertTrue(all(x["status"]=="DECLARED_EXACT_CONFIRMATION" for x in z["reviews"]))
        self.assertFalse(z["action_authorized"])
        self.assertEqual(z["agreement_or_consent"],"NOT_AUTHENTICATED")
        self.assertIn("Party confirmation:",r["responses"][0]["answer"])

    def test_one_confirmation_does_not_adopt_other(self):
        a,b=self.packets
        z=revise(self.a,self.h,[item(a,decision(a)),item(b)])["record"]["revision"]["record"]
        self.assertNotIn("extended-window",z["selected_capability_ids"])
        self.assertEqual([x["id"] for x in z["capability_registry"]],["secure-channel"])

    def test_rejection_uncertainty_and_correction_leave_model_unchanged(self):
        p=self.packets[0]
        for mode in ("REJECT_ALL","UNSURE","CORRECTION_REQUIRED"):
            r=revise(self.a,self.h,[item(p,decision(p,mode))])["record"]["revision"]["record"]
            self.assertEqual(r["new_problem_sha256"],r["prior_problem_sha256"])

    def test_confirm_clarification_only(self):
        p=self.packets[0]
        r=revise(self.a,self.h,[item(p,decision(p,index=1))])["record"]["revision"]["record"]
        self.assertEqual(r["new_problem_sha256"],r["prior_problem_sha256"])

    def test_wrong_party_wrong_hash_and_unknown_candidate(self):
        p=self.packets[0]
        for field,val in (("party","B"),("packet_sha256","0"*64),("candidate_id","0"*64)):
            d=decision(p);d[field]=val
            with self.assertRaises(ValueError):resolve(self.a,self.h,p,p["sha256"],d)

    def test_tamper_and_rehashed_forged_selection(self):
        p=deepcopy(self.packets[0]);p["record"]["selected"]=p["record"]["candidates"][0]["id"]
        with self.assertRaises(ValueError):resolve(self.a,self.h,p,self.packets[0]["sha256"])
        p["sha256"]=digest(p["record"])
        with self.assertRaises(ValueError):resolve(self.a,self.h,p,p["sha256"])

    def test_no_reading_and_no_critic_call(self):
        calls=[]
        def m(system,data):
            calls.append(system);return {"candidates":[]}
        p=prepare(self.a,self.h,raw(self.responses[0]),m,model_ref="none")
        self.assertEqual(calls,[GENERATOR]);self.assertEqual(p["record"]["status"],"NO_STRUCTURED_READING")

    def test_fabricated_quote_or_cross_party_evidence(self):
        for source,quote in (("answer","not a real quote"),("prior:eb1","The public needs meaningful access.")):
            def m(system,data):
                return {"candidates":[{"interpretation":"x","support":[{"source":source,"quote":quote}],"patch":{}}]}
            with self.assertRaises(ValueError):prepare(self.a,self.h,raw(self.responses[0]),m,model_ref="bad")

    def test_model_cannot_submit_approval_or_boundary_change(self):
        for patch in ({"decision":"CONFIRM_EXACT"},{"hard_boundaries":[]},{"party":"B"}):
            def m(system,data):
                return {"candidates":[{"interpretation":"x","support":[{"source":"answer","quote":data["sources"]["answer"]}],"patch":patch}]}
            with self.assertRaises(ValueError):prepare(self.a,self.h,raw(self.responses[0]),m,model_ref="bad")

    def test_critique_must_cover_every_candidate_and_ground_quotes(self):
        for bad in ("missing","invented"):
            m=SyntheticModel(self.responses[0])
            def call(system,data):
                z=m(system,data)
                if system==CRITIC:
                    if bad=="missing":z["critiques"].pop()
                    else:z["critiques"][0]["counterevidence"]=[{"source":"answer","quote":"fabricated"}]
                return z
            with self.assertRaises(ValueError):prepare(self.a,self.h,raw(self.responses[0]),call,model_ref="bad")

    def test_correction_requires_new_packet_and_fresh_decision(self):
        p=self.packets[0];r=deepcopy(self.responses[0]);r["answer"]+=" I have changed my statement."
        q=packet(self.a,r)
        self.assertNotEqual(p["sha256"],q["sha256"])
        with self.assertRaises(ValueError):resolve(self.a,self.h,q,q["sha256"],decision(p))

    def test_duplicate_review_rejected(self):
        p=self.packets[0]
        with self.assertRaises(ValueError):revise(self.a,self.h,[item(p),item(p)])

    def test_invalid_own_need_reference_rejected_before_confirmation(self):
        r=deepcopy(self.responses[0]);r["capability_proposals"][0]["need_routes"][0]["need_id"]="b-access"
        with self.assertRaises(ValueError):packet(self.a,r)

    def test_multiple_underdefined_readings_remain_distinct(self):
        m=SyntheticModel(self.responses[0])
        def call(system,data):
            z=m(system,data)
            if system==GENERATOR:
                for c in z["candidates"]:c["patch"]={}
            else:
                z["critiques"][0]["counterevidence"]=[{"source":"prior:ea1","quote":"Private conditions are needed"}]
            return z
        p=prepare(self.a,self.h,raw(self.responses[0]),call,model_ref="ambiguous")
        self.assertEqual(len(p["record"]["candidates"]),2)
        self.assertTrue(all(not c["patch"] for c in p["record"]["candidates"]))
        self.assertEqual(p["record"]["candidates"][0]["critique"]["counterevidence"][0]["source"],"prior:ea1")
        z=revise(self.a,self.h,[item(p)])["record"]["revision"]["record"]
        self.assertEqual(z["new_problem_sha256"],z["prior_problem_sha256"])

    def test_clarification_only_cannot_invent_structured_values(self):
        def call(system,data):
            if system==CLARIFY_GENERATOR:
                return {"readings":[{"meaning":"A conditional possibility","quote":data["answer"]},
                                    {"meaning":"An exploratory suggestion","quote":data["answer"]}]}
            self.assertEqual(system,CLARIFY_CRITIC)
            return {"critiques":[{"counterexample":"A different situation","question":"What do you mean?",
                                  "counterquote":None} for _ in data["readings"]]}
        p=prepare_clarification(self.a,self.h,raw(self.responses[0]),call,model_ref="small")
        self.assertEqual(len(p["record"]["candidates"]),2)
        self.assertTrue(all(not c["patch"] for c in p["record"]["candidates"]))
        z=revise(self.a,self.h,[item(p,decision(p))])["record"]["revision"]["record"]
        self.assertEqual(z["new_problem_sha256"],z["prior_problem_sha256"])

    def test_clarification_only_rejects_extra_patch_and_forged_counterquote(self):
        def call(system,data):
            if system==CLARIFY_GENERATOR:
                return {"readings":[{"meaning":"x","quote":data["answer"],"patch":{}}]}
        with self.assertRaises(ValueError):prepare_clarification(self.a,self.h,raw(self.responses[0]),call,model_ref="bad")
        def call2(system,data):
            if system==CLARIFY_GENERATOR:return {"readings":[{"meaning":"x","quote":data["answer"]}]}
            return {"critiques":[{"counterexample":"x","question":"x","counterquote":"not in source"}]}
        with self.assertRaises(ValueError):prepare_clarification(self.a,self.h,raw(self.responses[0]),call2,model_ref="bad")

if __name__=="__main__":unittest.main()


