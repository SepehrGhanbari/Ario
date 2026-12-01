import sys,unittest
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from negotiation_v28 import negotiate,revise,SCHEMA

def problem():
    return {"schema":SCHEMA,
      "dimensions":{"privacy":[0,1,2],"access":[0,1,2],"schedule":[0,1,2],"cost":[0,1,2]},
      "cost_feature":"cost","budget":2,
      "global_rules":[{"op":"sum_lte","features":["privacy","access"],"value":3}],
      "parties":{
       "A":{"proposal":{"privacy":2,"access":0,"schedule":2,"cost":0},
        "position_components":[
         {"id":"a-private","kind":"means","statement":"Keep the work area private.","feature":"privacy","value":2},
         {"id":"a-exclusive","kind":"means","statement":"Prevent unrestricted public access.","feature":"access","value":0}],
        "needs":[
         {"id":"a-confidentiality","statement":"Protect confidential work.","weight":600,"requirements":[{"feature":"privacy","op":"gte","value":2}],"evidence_ids":["ea1"],"derived_from_components":["a-private"]},
         {"id":"a-predictability","statement":"Keep a predictable usable schedule.","weight":400,"requirements":[{"feature":"schedule","op":"gte","value":1}],"evidence_ids":["ea2"],"derived_from_components":[]}],
        "hard_boundaries":[],"minimum_satisfaction":800},
       "B":{"proposal":{"privacy":0,"access":2,"schedule":2,"cost":0},
        "position_components":[
         {"id":"b-no-private","kind":"means","statement":"Avoid exclusive private control.","feature":"privacy","value":0},
         {"id":"b-open","kind":"means","statement":"Provide open public access.","feature":"access","value":2}],
        "needs":[
         {"id":"b-access","statement":"Ensure meaningful public access.","weight":600,"requirements":[{"feature":"access","op":"gte","value":1}],"evidence_ids":["eb1"],"derived_from_components":["b-open"]},
         {"id":"b-reliability","statement":"Keep access available on a predictable schedule.","weight":400,"requirements":[{"feature":"schedule","op":"gte","value":1}],"evidence_ids":["eb2"],"derived_from_components":[]}],
        "hard_boundaries":[],"minimum_satisfaction":800}},
      "evidence":[
       {"id":"ea1","party":"A","statement":"Private conditions are needed for confidential work.","source_ref":"declared-simulation:A:1","supports_need_ids":["a-confidentiality"]},
       {"id":"ea2","party":"A","statement":"The schedule must be predictable.","source_ref":"declared-simulation:A:2","supports_need_ids":["a-predictability"]},
       {"id":"eb1","party":"B","statement":"The public needs meaningful access.","source_ref":"declared-simulation:B:1","supports_need_ids":["b-access"]},
       {"id":"eb2","party":"B","statement":"Access must be predictably available.","source_ref":"declared-simulation:B:2","supports_need_ids":["b-reliability"]}],
      "unrepresented":[]}

def run(p=None):return negotiate(p or problem())

class NegotiationTests(unittest.TestCase):
    def test_third_option_satisfies_both(self):
        r=run()["record"];s=r["selected"]
        self.assertIsNotNone(s)
        self.assertEqual(r["status"],"SHARED_THIRD_OPTION_WITHIN_DECLARED_SCOPE")
        self.assertEqual(s["kind"],"SYNTHESIZED_THIRD_OPTION")
        self.assertTrue(all(x["eligible_under_declared_criteria"] for x in s["parties"].values()))
        self.assertEqual({k:v["satisfaction"] for k,v in s["parties"].items()},{"A":1000,"B":1000})
        self.assertNotIn(s["config"],[p["proposal"] for p in problem()["parties"].values()])
        self.assertIn({"feature":"access","value":1},s["novel_feature_assignments"])
    def test_positions_decomposed_from_needs(self):
        r=run()["record"]
        self.assertEqual(len(r["position_decomposition"]["A"]["position_decomposition"]["means"]),2)
        self.assertEqual(r["position_decomposition"]["A"]["underlying_needs"][0]["derived_from_components"],["a-private"])
        self.assertEqual(len(r["position_conflicts"]),2)
        self.assertIn("NOT_AUTHENTICATED",r["evidence"])
    def test_each_party_prefers_own_position(self):
        r=run()["record"]
        byid={x["id"]:x for x in r["assessments"]}
        for name,p in problem()["parties"].items():
            own=next(x for x in r["assessments"] if x["config"]==p["proposal"])
            top=byid[r["party_rankings"][name][0]["candidate_id"]]
            self.assertEqual(top["config"],p["proposal"])
            self.assertTrue(own["parties"][name]["eligible_under_declared_criteria"])
            self.assertFalse(own["feasible_for_all"])
    def test_no_agreement_when_needs_incompatible(self):
        p=problem();p["parties"]["B"]["needs"][0]["requirements"][0]["value"]=2
        r=run(p)["record"]
        self.assertIsNone(r["selected"])
        self.assertEqual(r["status"],"NO_SHARED_SOLUTION_IN_DECLARED_SEARCH_SPACE")
        self.assertTrue(r["search"]["exhaustive"])
        self.assertIn("No candidate satisfied",r["no_agreement_explanation"])
    def test_hard_boundaries_are_not_compensated(self):
        p=problem()
        p["parties"]["A"]["hard_boundaries"]=[{"feature":"privacy","op":"eq","value":2}]
        p["parties"]["B"]["hard_boundaries"]=[{"feature":"access","op":"eq","value":2}]
        r=run(p)["record"]
        self.assertIsNone(r["selected"])
    def test_revise_when_new_evidence_changes_need(self):
        old=run();p=problem();p["parties"]["B"]["needs"][0]["requirements"][0]["value"]=2
        new=revise(old,old["sha256"],p,evidence_id="new-declared-need")
        self.assertEqual(new["record"]["status"],"AGREEMENT_WITHDRAWN")
        self.assertFalse(new["record"]["prior_future_under_new_conditions"]["feasible_for_all"])
        self.assertIsNone(new["record"]["new_future"])
    def test_unrepresented_party_limits_claim(self):
        p=problem();p["unrepresented"]=["local-community"]
        r=run(p)["record"]
        self.assertEqual(r["status"],"PROVISIONAL_THIRD_OPTION_INCOMPLETE_COVERAGE")
        self.assertFalse(r["coverage"]["universal_representation_claim"])
    def test_evidence_must_link_to_party_and_need(self):
        p=problem();p["evidence"][0]["supports_need_ids"]=["other"]
        with self.assertRaises(ValueError):run(p)
    def test_needs_require_evidence(self):
        p=problem();p["parties"]["A"]["needs"][0]["evidence_ids"]=[]
        with self.assertRaises(ValueError):run(p)
    def test_component_must_match_original_position(self):
        p=problem();p["parties"]["A"]["position_components"][0]["value"]=1
        with self.assertRaises(ValueError):run(p)
    def test_no_consent_or_execution_claim(self):
        r=run()["record"]
        self.assertEqual(r["agreement_or_consent"],"NOT_AUTHENTICATED")
        self.assertFalse(r["action_authorized"])
    def test_candidate_bound(self):
        p=problem();p["dimensions"]={f"f{i}":[0,1,2,3,4] for i in range(6)}
        p["cost_feature"]="f0";p["budget"]=4
        with self.assertRaises(ValueError):run(p)
    def test_tampered_prior_result(self):
        old=run();bad=deepcopy(old);bad["record"]["status"]="FORCED_AGREEMENT"
        with self.assertRaises(ValueError):revise(bad,old["sha256"],problem(),evidence_id="x")
    def test_position_boundary_component_is_non_negotiable(self):
        p=problem()
        next(c for c in p["parties"]["A"]["position_components"] if c["id"]=="a-private")["kind"]="boundary"
        next(c for c in p["parties"]["B"]["position_components"] if c["id"]=="b-open")["kind"]="boundary"
        r=run(p)["record"]
        self.assertIsNone(r["selected"])
        self.assertTrue(any(x["hard_boundary_violations"] for x in r["assessments"][0]["parties"].values()))
    def test_composition_trace_explains_third_option(self):
        s=run()["record"]["selected"]
        trace={x["feature"]:x for x in s["composition_trace"]}
        self.assertEqual(trace["access"]["origin"],"NEW_VALUE_IN_DECLARED_DOMAIN")
        self.assertEqual(trace["privacy"]["source_parties"],["A"])
    def test_unrepresented_party_type_is_validated(self):
        p=problem();p["unrepresented"]=[{"unknown":"party"}]
        with self.assertRaises(ValueError):run(p)
    def test_need_component_must_support_need_dimension(self):
        p=problem();p["parties"]["A"]["needs"][0]["derived_from_components"]=["a-exclusive"]
        with self.assertRaises(ValueError):run(p)
    def test_determinism_and_full_enumeration(self):
        a,b=run(),run()
        self.assertEqual(a,b)
        self.assertEqual(a["record"]["candidate_count"],81)
        self.assertTrue(a["record"]["search"]["exhaustive"])
    def test_revision_retains_same_agreement(self):
        old=run()
        new=revise(old,old["sha256"],problem(),evidence_id="same-evidence")
        self.assertEqual(new["record"]["status"],"AGREEMENT_RETAINED")

if __name__=="__main__":unittest.main()
