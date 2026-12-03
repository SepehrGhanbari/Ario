import unittest
from unknown_geography_v48 import freeze,inspect_outcome
from test_unknown_kinship_v47 import KinshipTests,readouts

def node(id,kind="QUESTION",question=None,ref="declared-source"):
    return {"id":id,"question":question or "Investigate "+id,"domain":"declared-domain",
            "kind":kind,"answers":["yes","no"],"cost":1,"harm":0,
            "feasibility":"DECLARED_FEASIBLE","source_ref":ref}

def rule(id,target,requires=(),concepts=(),status="DECLARED_SUPPORTED"):
    return {"id":id,"target":target,"requires":[{"question":q,"allowed":list(a)} for q,a in requires],
            "concepts":list(concepts),"source_ref":"declared-rule-"+id,"status":status}

def fixture():
    c,p=KinshipTests().make()
    rows,assign=readouts(c,"map-transfer","DELAYED_CHANGE",[(0,0),(0,1),(1,0),(1,1)])
    ns=[node("root","KINSHIP_QUESTION",p["record"]["higher_question"],p["sha256"]),
        node("parallel"),node("conditional"),node("shared"),node("future"),node("chain"),
        node("cycle-a"),node("cycle-b"),node("unsupported")]
    rs=[rule("r0","root"),rule("r1","parallel"),
        rule("r2","conditional",[("root",["yes"])]),
        rule("r3","shared",[("root",["yes","no"]),("parallel",["yes","no"])]),
        rule("r4","future",[("root",["yes","no"])],["new-concept"]),
        rule("r5","chain",[("conditional",["yes","no"])]),
        rule("r6","cycle-a",[("cycle-b",["yes","no"])]),
        rule("r7","cycle-b",[("cycle-a",["yes","no"])]),
        rule("r8","unsupported",[("root",["yes","no"])],status="HYPOTHETICAL")]
    return p,rows,assign,ns,rs

class GeographyTests(unittest.TestCase):
    def make(self,concept="MISSING",budget=2,edit=None):
        p,rows,a,ns,rs=fixture()
        if edit:edit(ns,rs)
        return freeze(p,p["sha256"],rows,a,ns,rs,{},{"new-concept":concept},budget=budget)
    def test_joint_and_answer_dependent_unlock(self):
        p=self.make()["record"]
        self.assertEqual(p["ready"],["parallel","root"])
        top=p["portfolios"][0]
        self.assertEqual(top["questions"],["parallel","root"])
        self.assertEqual((top["min_unlock"],top["max_unlock"]),(1,2))
        self.assertTrue(all("shared" in b["newly_researchable"] for b in top["branches"]))
        self.assertTrue(all(("conditional" in b["newly_researchable"])==(b["answers"]["root"]=="yes") for b in top["branches"]))
    def test_no_automatic_answers(self):
        p=self.make()["record"]
        self.assertIn("chain",p["structural_reach_hints"]["root"])
        self.assertTrue(all("chain" not in b["newly_researchable"] for s in p["portfolios"] for b in s["branches"]))
    def test_missing_concept_and_cycle(self):
        p=self.make()["record"]
        self.assertEqual(p["blocked"]["future"][0]["missing_concepts"],["new-concept"])
        self.assertEqual(p["cycle_members"],["cycle-a","cycle-b"])
        self.assertEqual(p["blocked"]["unsupported"],[])
    def test_concept_availability_changes_map(self):
        p=self.make("DECLARED_AVAILABLE")["record"]
        self.assertTrue(all("future" in b["newly_researchable"] for b in p["portfolios"][0]["branches"]))
    def test_hypothetical_edge_not_counted(self):
        p=self.make()["record"]
        self.assertTrue(all("unsupported" not in b["newly_researchable"] for s in p["portfolios"] for b in s["branches"]))
    def test_alternative_gate(self):
        p=self.make(edit=lambda n,r:r.append(rule("alternate","future",[("root",["no"])])))["record"]
        b=next(b for b in p["portfolios"][0]["branches"] if b["answers"]["root"]=="no")
        self.assertIn("future",b["newly_researchable"])
    def test_budget(self):
        p=self.make(budget=1)["record"]
        self.assertTrue(all(len(s["questions"])==1 for s in p["portfolios"]))
    def test_unknown_harm_excluded(self):
        p=self.make(edit=lambda n,r:n[0].update(harm=None))["record"]
        self.assertTrue(all("root" not in s["questions"] for s in p["portfolios"]))
    def test_inspection_complete_and_contradicted(self):
        p=self.make();r=p["record"];s=r["portfolios"][0];b=s["branches"][0]
        obs={n:"DECLARED_READY" if n in b["newly_researchable"] else "DECLARED_BLOCKED" for n in r["blocked"]}
        result=inspect_outcome(p,p["sha256"],s["questions"],b["answers"],obs)
        self.assertEqual(result["status"],"MAP_MATCHES_DECLARED_READINESS")
        obs["shared"]="DECLARED_BLOCKED"
        self.assertEqual(inspect_outcome(p,p["sha256"],s["questions"],b["answers"],obs)["status"],"MAP_PREDICTION_CONTRADICTED")
    def test_incomplete_inspection(self):
        p=self.make();s=p["record"]["portfolios"][0];b=s["branches"][0]
        self.assertEqual(inspect_outcome(p,p["sha256"],s["questions"],b["answers"],{})["status"],"INCOMPLETE_READINESS_EVIDENCE")
    def test_tamper(self):
        p=self.make();p["record"]["budget"]=99
        with self.assertRaises(ValueError):inspect_outcome(p,p["sha256"],[],{},{})

if __name__=="__main__":unittest.main()
