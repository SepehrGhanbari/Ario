import unittest
from copy import deepcopy
from discovery_fixtures_v30 import problem  # existing dependency paths
from predictive_revision import digest
from preference_evolution_v35 import start,append
from shared_principles_v37 import induce,revise,review

ROLES=["voice","reversible","benefit"]
PARTIES=["A","B"]
def hist(p,subject,ph,state,ref,pressure="none_reported"):
    h=start(p,subject,proposition_sha256=ph)
    e={"id":ref,"kind":"declaration","party":p,"subject":subject,"proposition_sha256":ph,
       "source_ref":ref,"statement":"Synthetic declaration "+state,"endorsement":state,
       "origin":"unknown","pressure":pressure,"setting":"private","influence":"unknown","review_binding":None}
    return append(h,h["sha256"],e)
def episode(i,bits,states=("endorsed","endorsed"),unrepresented=None,pressure="none_reported"):
    eid="case"+str(i);comparison="Prefer the described arrangement over its reference in this context."
    ph=digest({"episode_id":eid,"roles":ROLES,"bits":bits,"comparison":comparison})
    return {"id":eid,"bits":bits,"comparison":comparison,"unrepresented":unrepresented or [],
            "histories":{p:hist(p,"experience:"+eid,ph,s,eid+":"+p,pressure) for p,s in zip(PARTIES,states) if s is not None}}
def training():
    return [episode(0,[1,1,0]),episode(1,[1,1,1]),episode(2,[0,0,0],("endorsed","not_endorsed"))]
def model(es=None):
    return induce(ROLES,PARTIES,training() if es is None else es,prior_terms=[[None,None,1]])
def terms(m):return {tuple(x["term"]) for x in m["record"]["principles"]}
def approvals(m,t,states=("endorsed","endorsed"),pressure="none_reported"):
    ph=digest({"model_sha256":m["sha256"],"principle_id":t,"scope":m["record"]["scope"]})
    return {p:hist(p,"principle:"+t,ph,s,"review:"+p,pressure) for p,s in zip(PARTIES,states) if s is not None}

class SharedPrincipleTests(unittest.TestCase):
    def test_rivals_from_experience(self):
        m=model()
        self.assertEqual(terms(m),{(1,None,None),(None,1,None),(1,1,None)})
        self.assertEqual(sum(t["new_to_supplied_prior_terms"] for t in m["record"]["principles"]),3)
        self.assertTrue(all(t["status"]=="HYPOTHESIS_NOT_SHARED_VALUE" for t in m["record"]["principles"]))
    def test_questions_distinguish_and_falsify(self):
        qs=model()["record"]["questions"]
        self.assertEqual(qs[0]["split"],1)
        self.assertEqual(qs[0]["purpose"],"DISCRIMINATE_RIVALS")
        self.assertTrue(any(q["purpose"]=="SEEK_COUNTEREXAMPLE" for q in qs))
    def test_counterexample_refines_rule(self):
        m=model();z=revise(m,m["sha256"],[episode(3,[1,0,0],("endorsed","not_endorsed"))])["record"]
        self.assertEqual(terms(z["updated"]),{(None,1,None),(1,1,None)})
        self.assertEqual(sum(x["status"]=="COUNTEREXAMPLE" for x in z["tests"]),1)
        self.assertEqual(z["updated"]["record"]["parent_sha256"],m["sha256"])
        y=revise(z["updated"],z["updated"]["sha256"],[episode(4,[0,1,0])])["record"]
        self.assertEqual(terms(y["updated"]),{(None,1,None)})
    def test_same_context_conflict_is_not_erased(self):
        m=model();z=revise(m,m["sha256"],[episode(3,[1,1,0],("endorsed","not_endorsed"))])["record"]["updated"]["record"]
        self.assertEqual(z["status"],"CONFLICTING_CONTEXT_EVIDENCE")
        self.assertEqual(z["conflicting_contexts"],[[1,1,0]])
        self.assertEqual(z["principles"],[])
    def test_missing_unsure_and_pressure_not_positive_or_negative(self):
        for es in (episode(3,[0,1,0],("endorsed",None)),episode(3,[0,1,0],("endorsed","unsure")),
                   episode(3,[0,1,0],pressure="reported"),episode(3,[0,1,0],unrepresented=["C"])):
            m=model(training()+[es])
            self.assertIsNone(m["record"]["evidence"][-1]["label"])
            self.assertEqual(terms(m),terms(model()))
    def test_dissent_retained_even_with_missing_coverage(self):
        m=model(training()+[episode(3,[1,0,0],("not_endorsed",None),["C"],pressure="reported")])
        self.assertIs(m["record"]["evidence"][-1]["label"],False)
    def test_no_positive_only_generalization(self):
        self.assertFalse(model(training()[:2])["record"]["principles"])
    def test_duplicate_episode_and_scope_mismatch(self):
        with self.assertRaises(ValueError):model(training()+[training()[0]])
        e=episode(4,[0,1,0]);e["bits"]=[1,0,0]
        with self.assertRaises(ValueError):model(training()+[e])
    def test_explicit_shared_review_and_dissent(self):
        m=model();t=m["record"]["principles"][0]["id"]
        a=review(m,m["sha256"],t,approvals(m,t),unrepresented=[])["record"]
        self.assertEqual(a["status"],"SHARED_DECLARED_PRINCIPLE_WITHIN_SCOPE")
        self.assertFalse(a["action_authorized"])
        b=review(m,m["sha256"],t,approvals(m,t,("endorsed","not_endorsed")),unrepresented=[])["record"]
        self.assertEqual(b["status"],"DISSENT_RETAINED")
    def test_missing_party_and_pressure_prevent_shared_claim(self):
        m=model();t=m["record"]["principles"][0]["id"]
        for h,u in [(approvals(m,t,("endorsed",None)),[]),(approvals(m,t),["C"]),(approvals(m,t,pressure="reported"),[])]:
            self.assertEqual(review(m,m["sha256"],t,h,unrepresented=u)["record"]["status"],"PROVISIONAL_OR_UNRESOLVED")
    def test_prior_review_cannot_be_reused_after_revision(self):
        m=model();t=next(x["id"] for x in m["record"]["principles"] if x["term"]==[None,1,None])
        h=approvals(m,t)
        n=revise(m,m["sha256"],[episode(3,[1,0,0],("endorsed","not_endorsed"))])["record"]["updated"]
        with self.assertRaises(ValueError):review(n,n["sha256"],t,h,unrepresented=[])
    def test_digest_and_determinism(self):
        m=model();self.assertEqual(m,model())
        bad=deepcopy(m);bad["record"]["principles"][0]["status"]="UNIVERSAL"
        bad["sha256"]=digest(bad["record"])
        with self.assertRaises(ValueError):revise(bad,bad["sha256"],[episode(3,[0,1,0])])
    def test_unseen_predictions_abstain_when_rivals_disagree(self):
        m=model();row=next(x for x in m["record"]["forecast"] if x["bits"]==[1,0,0])
        self.assertIsNone(row["prediction"])
if __name__=="__main__":unittest.main()
