import unittest
from copy import deepcopy
from discovery_fixtures_v30 import problem,run,responses_for,_question
from collective_discovery_v30 import discover,apply_responses

class CollectiveDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agenda,cls.revision=run()
        cls.record=cls.revision["record"]
        cls.negotiation=cls.record["new_negotiation"]["record"]

    def test_agenda_is_bounded_neutral_and_reproducible(self):
        r=self.agenda["record"]
        self.assertEqual(len(r["questions"]),12)
        self.assertLessEqual(len(r["questions"]),r["question_budget"])
        self.assertTrue(all(q["answer_contract"]["leading"] is False for q in r["questions"]))
        self.assertTrue(all(q["answer_contract"]["none_is_valid"] and q["answer_contract"]["unsure_is_valid"] for q in r["questions"]))
        self.assertTrue(all(a["status"]=="UNTESTED_NOT_A_FACT" for a in r["assumptions"]))
        self.assertEqual(self.agenda,discover(problem(),question_budget=16))

    def test_questions_cover_needs_means_capabilities_and_stakeholders(self):
        kinds={q["kind"] for q in self.agenda["record"]["questions"]}
        self.assertTrue({"NEED_COMPLETENESS","MEANS_ALTERNATIVES","CAPABILITY_DISCOVERY",
                         "CONDITION_CHANGE","STAKEHOLDER_COVERAGE"}<=kinds)

    def test_free_text_does_not_silently_invent_a_need(self):
        q=_question(self.agenda,"B","NEED_COMPLETENESS","party")
        result=apply_responses(self.agenda,self.agenda["sha256"],[
            {"question_id":q["id"],"party":"B","answer":"Perhaps there is another concern, but I am not sure yet."}
        ])["record"]
        self.assertEqual(result["status"],"RESPONSES_RECORDED_NO_STRUCTURED_MODEL_CHANGE")
        self.assertEqual(result["new_problem_sha256"],result["prior_problem_sha256"])
        self.assertEqual(result["new_negotiation"],self.agenda["record"]["baseline_negotiation"])
        self.assertIn("UNSTRUCTURED_TEXT_RETAINED_NO_AUTOMATIC_NEED_INFERENCE",
                      result["responses"][0]["status"])

    def test_jointly_discovered_future_uses_two_separate_capabilities(self):
        s=self.negotiation["selected"]
        self.assertIsNotNone(s)
        self.assertEqual(self.negotiation["status"],"SHARED_THIRD_OPTION_WITHIN_DECLARED_SCOPE")
        self.assertEqual(s["kind"],"SYNTHESIZED_THIRD_OPTION")
        self.assertEqual(s["config"]["privacy"],1)
        self.assertEqual(s["config"]["access"],2)
        self.assertEqual(s["config"]["secure_channel"],1)
        self.assertEqual(s["config"]["extended_window"],1)
        self.assertEqual(s["selected_capabilities"],["extended-window","secure-channel"])
        self.assertEqual(s["cost"],2)
        self.assertEqual({k:v["satisfaction"] for k,v in s["parties"].items()},{"A":1000,"B":1000})
        self.assertTrue(self.record["selected_capability_combination_not_preproposed"])
        self.assertEqual(self.record["status"],"NEW_FUTURE_DISCOVERED")

    def test_new_need_routes_are_alternatives_not_additive_requirements(self):
        s=self.negotiation["selected"]
        a={x["id"]:x for x in s["parties"]["A"]["need_results"]}
        b={x["id"]:x for x in s["parties"]["B"]["need_results"]}
        self.assertEqual(a["a-confidentiality"]["matched_requirement_path"],1)
        self.assertEqual(a["a-collaboration"]["matched_requirement_path"],1)
        self.assertEqual(b["b-extended-access"]["matched_requirement_path"],1)
        self.assertFalse(a["a-confidentiality"]["requirement_results"][0])
        self.assertTrue(a["a-confidentiality"]["alternative_requirement_results"][0]==[True,True])

    def test_prior_future_is_replayed_under_new_needs_and_capabilities(self):
        prior=self.record["prior_future_under_new_conditions"]
        self.assertIsNotNone(prior)
        self.assertFalse(prior["feasible_for_all"])
        self.assertEqual(self.record["prior_future"]["config"]["privacy"],2)

    def test_capability_composition_has_explicit_provenance_and_cost(self):
        self.assertEqual(self.record["new_features"],["extended_window","secure_channel"])
        self.assertEqual({x["id"]:x["status"] for x in self.record["capability_registry"].__iter__()},
                         {"secure-channel":"PARTY_PROPOSED_NOT_VERIFIED","extended-window":"PARTY_PROPOSED_NOT_VERIFIED"})
        costs={x["capability_id"]:x["amount"] for x in self.negotiation["problem"]["capability_costs"]}
        self.assertEqual(costs,{"secure-channel":1,"extended-window":1})
        self.assertEqual(self.negotiation["candidate_count"],324)

    def test_party_assessments_are_not_treated_as_verified_facts(self):
        self.assertEqual({x["status"] for x in self.record["assumption_assessments"]},
                         {"PARTY_ASSESSMENT_NOT_VERIFIED"})
        self.assertEqual(self.record["assumptions_remain"],"UNTESTED_UNLESS_INDEPENDENTLY_VALIDATED")

    def test_response_evidence_is_party_and_need_linked(self):
        p=self.negotiation["problem"]
        evidence={x["id"]:x for x in p["evidence"]}
        for party in ("A","B"):
            need=next(n for n in p["parties"][party]["needs"] if n["id"] in
                      ({"A":["a-collaboration"],"B":["b-extended-access"]}[party]))
            ev=evidence[need["evidence_ids"][-1]]
            self.assertEqual(ev["party"],party)
            self.assertIn(need["id"],ev["supports_need_ids"])
            self.assertIn("synthetic-dialogue:"+party,ev["source_ref"])

    def test_removing_one_required_capability_does_not_force_a_deal(self):
        responses=responses_for(self.agenda)
        responses[0]["capability_proposals"]=[]
        revised=apply_responses(self.agenda,self.agenda["sha256"],responses)["record"]
        self.assertIsNone(revised["new_future"])
        self.assertEqual(revised["status"],"NO_SHARED_FUTURE_AFTER_DISCOVERY")

    def test_cost_budget_is_enforced_for_combined_capabilities(self):
        p=problem();p["budget"]=1
        a=discover(p,question_budget=16)
        revised=apply_responses(a,a["sha256"],responses_for(a))["record"]
        self.assertIsNone(revised["new_future"])
        self.assertEqual(revised["status"],"NO_SHARED_FUTURE_AFTER_DISCOVERY")

    def test_capability_preconditions_are_enforced(self):
        responses=responses_for(self.agenda)
        responses[0]["capability_proposals"][0]["constraints"]=[{"feature":"access","op":"gte","value":3}]
        revised=apply_responses(self.agenda,self.agenda["sha256"],responses)["record"]
        self.assertIsNone(revised["new_future"])

    def test_newly_identified_stakeholder_limits_the_claim(self):
        responses=responses_for(self.agenda)
        responses[0]["new_stakeholders"]=["local-community"]
        revised=apply_responses(self.agenda,self.agenda["sha256"],responses)["record"]
        self.assertEqual(revised["new_stakeholders"],["local-community"])
        self.assertEqual(revised["new_negotiation"]["record"]["status"],
                         "PROVISIONAL_THIRD_OPTION_INCOMPLETE_COVERAGE")
        self.assertFalse(revised["new_negotiation"]["record"]["coverage"]["universal_representation_claim"])

    def test_need_revision_preserves_before_and_after(self):
        q=_question(self.agenda,"A","MEANS_ALTERNATIVES","a-private")
        response={"question_id":q["id"],"party":"A","answer":"The acceptable privacy mechanism has been clarified.",
          "need_updates":[{"need_id":"a-confidentiality","statement":"Protect confidential work with the least restrictive adequate means.",
                           "weight":600,"requirements":[{"feature":"privacy","op":"gte","value":1}],
                           "alternative_requirements":[]}]}
        revised=apply_responses(self.agenda,self.agenda["sha256"],[response])["record"]
        self.assertEqual(len(revised["need_history"]),1)
        h=revised["need_history"][0]
        self.assertEqual(h["before"]["requirements"][0]["value"],2)
        self.assertEqual(h["after"]["requirements"][0]["value"],1)

    def test_wrong_party_cannot_answer_for_another_party(self):
        q=_question(self.agenda,"A","NEED_COMPLETENESS","party")
        with self.assertRaises(ValueError):
            apply_responses(self.agenda,self.agenda["sha256"],[{"question_id":q["id"],"party":"B","answer":"I speak for A."}])

    def test_unknown_and_duplicate_questions_are_rejected(self):
        q=_question(self.agenda,"A","NEED_COMPLETENESS","party")
        with self.assertRaises(ValueError):
            apply_responses(self.agenda,self.agenda["sha256"],[{"question_id":"unknown","party":"A","answer":"x"}])
        response={"question_id":q["id"],"party":"A","answer":"x"}
        with self.assertRaises(ValueError):
            apply_responses(self.agenda,self.agenda["sha256"],[response,response])

    def test_tampered_agenda_is_rejected(self):
        bad=deepcopy(self.agenda);bad["record"]["questions"][0]["prompt"]="leading question"
        with self.assertRaises(ValueError):
            apply_responses(bad,self.agenda["sha256"],[])

    def test_invalid_new_feature_defaults_are_rejected(self):
        responses=responses_for(self.agenda)
        responses[0]["capability_proposals"][0]["defaults"]={"A":0,"B":1}
        with self.assertRaises(ValueError):
            apply_responses(self.agenda,self.agenda["sha256"],responses)

    def test_unhashable_defaults_and_malformed_question_ids_are_rejected(self):
        responses=responses_for(self.agenda)
        responses[0]["capability_proposals"][0]["defaults"]={"A":[],"B":[]}
        with self.assertRaises(ValueError):
            apply_responses(self.agenda,self.agenda["sha256"],responses)
        with self.assertRaises(ValueError):
            apply_responses(self.agenda,self.agenda["sha256"],[{"question_id":[],"party":"A","answer":"x"}])

    def test_malformed_assessments_and_empty_routes_are_rejected(self):
        responses=responses_for(self.agenda)
        responses[0]["assumption_assessments"][0]["assessment"]=[]
        with self.assertRaises(ValueError):
            apply_responses(self.agenda,self.agenda["sha256"],responses)
        responses=responses_for(self.agenda)
        responses[0]["capability_proposals"][0]["need_routes"][0]["requirements"]=[]
        with self.assertRaises(ValueError):
            apply_responses(self.agenda,self.agenda["sha256"],responses)

    def test_no_consent_or_action_authority_is_inferred(self):
        self.assertEqual(self.record["agreement_or_consent"],"NOT_AUTHENTICATED")
        self.assertFalse(self.record["action_authorized"])
        self.assertEqual(self.record["evidence_status"],"PARTY_DECLARED_NOT_AUTHENTICATED")

    def test_deterministic_replay(self):
        self.assertEqual(self.revision,run()[1])

if __name__=="__main__":unittest.main()
