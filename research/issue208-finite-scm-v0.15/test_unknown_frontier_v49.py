import unittest
from unknown_frontier_v49 import freeze,review
from unknown_geography_v48 import freeze as geography
from test_unknown_geography_v48 import fixture

def parent():
    p,rows,a,ns,rs=fixture()
    for n in ns:
        n["domain"]={"parallel":"B","future":"B","conditional":"C","unsupported":"C"}.get(n["id"],"A")
    return geography(p,p["sha256"],rows,a,ns,rs,{},{"new-concept":"MISSING"},budget=2)

def inputs(p,status="UNKNOWN"):
    roles={"anchor":"Initial response","extension":"Delayed response"}
    alignment={n["id"]:"extension" if n["id"] in ("shared","future") else "anchor" for n in p["record"]["nodes"]}
    coverage=[{"domain":d,"role":r,"status":status if (d,r)==("C","extension") else "DECLARED_SEARCHED",
               "source_ref":"coverage-"+d+"-"+r} for d in ("A","B","C") for r in roles]
    return roles,alignment,coverage

def readings(g,mode="mixed"):
    out=[]
    for i in range(4):
        o={"id":"frontier-read-"+str(i),"source_ref":"frontier-ref-"+str(i),"gap_id":g,
           "quality":"DECLARED_USABLE","old_signature":"same-old","new_readout":str(i%2),
           "representation":"AVAILABLE","existing_question_ref":None}
        if mode=="constant":o["new_readout"]="0"
        if mode=="blocked":o.update(representation="MISSING",new_readout=None)
        if mode=="unknown":o.update(quality="UNKNOWN",new_readout=None)
        if mode=="inventory":o["existing_question_ref"]="existing-study"
        out.append(o)
    return out

class FrontierTests(unittest.TestCase):
    def make(self,status="UNKNOWN",edit=None):
        p=parent();roles,a,c=inputs(p,status)
        if edit:edit(a,c)
        return freeze(p,p["sha256"],roles=roles,alignment=a,coverage=c)
    def gap(self,p):
        return next(g for g in p["record"]["gaps"] if g["spec"]["domain"]=="C" and g["spec"]["role"]=="extension")
    def run_review(self,p,mode="mixed",inventory="DECLARED_REVIEWED"):
        g=self.gap(p)["id"]
        return review(p,p["sha256"],g,readings(g,mode),inventory_status=inventory)
    def test_patterned_blank(self):
        p=self.make();g=self.gap(p)["spec"]
        self.assertEqual(p["record"]["status"],"FRONTIER_CANDIDATES_PROPOSED")
        self.assertEqual(g["status"],"PATTERNED_BLANK")
        self.assertEqual(len(g["patterns"][0]["donors"]),2)
        self.assertEqual(g["coverage"]["status"],"UNKNOWN")
        self.assertEqual(g["concept_candidate"]["status"],"HYPOTHETICAL_SLOT_NOT_ESTABLISHED")
    def test_one_donor_not_enough(self):
        p=self.make(edit=lambda a,c:a.update(future="anchor"))
        self.assertEqual(self.gap(p)["spec"]["status"],"BLANK_WITHOUT_ANALOGICAL_SUPPORT")
    def test_not_applicable_excluded(self):
        p=self.make("DECLARED_NOT_APPLICABLE")
        self.assertEqual(self.gap(p)["spec"]["status"],"DECLARED_NOT_APPLICABLE")
        with self.assertRaises(ValueError):self.run_review(p)
    def test_missing_coverage_rejected(self):
        with self.assertRaises(ValueError):self.make(edit=lambda a,c:c.pop())
    def test_new_distinction_not_novelty_proof(self):
        r=self.run_review(self.make())
        self.assertEqual(r["status"],"NEW_DISTINCTION_ON_DECLARED_CASES")
        self.assertEqual(r["witnesses"][0]["replicated_readouts"],["0","1"])
        self.assertEqual(r["novelty"],"NOT_ESTABLISHED")
        self.assertFalse(r["action_authorized"])
    def test_inventory_omission(self):
        r=self.run_review(self.make(),"inventory")
        self.assertEqual(r["status"],"EXISTING_QUESTION_FOUND")
        self.assertTrue(r["witnesses"])
    def test_representation_limit(self):
        self.assertEqual(self.run_review(self.make(),"blocked")["status"],"REPRESENTATION_LIMIT_REPORTED")
    def test_unknown_not_negative(self):
        self.assertEqual(self.run_review(self.make(),"unknown")["status"],"INCOMPLETE_FRONTIER_EVIDENCE")
        self.assertEqual(self.run_review(self.make(),"constant","UNKNOWN")["status"],"INCOMPLETE_FRONTIER_EVIDENCE")
    def test_no_distinction_sample_only(self):
        self.assertEqual(self.run_review(self.make(),"constant")["status"],"NO_REPLICATED_DISTINCTION_ON_DECLARED_SAMPLE")
    def test_reuse_and_gap_binding(self):
        p=self.make();g=self.gap(p)["id"];r=readings(g)
        r[0]["source_ref"]="coverage-A-anchor"
        with self.assertRaises(ValueError):review(p,p["sha256"],g,r,inventory_status="DECLARED_REVIEWED")
        r=readings(g);r[0]["gap_id"]="wrong"
        with self.assertRaises(ValueError):review(p,p["sha256"],g,r,inventory_status="DECLARED_REVIEWED")
    def test_tamper(self):
        p=self.make();p["record"]["roles"]["anchor"]="changed"
        with self.assertRaises(ValueError):self.run_review(p)
if __name__=="__main__":unittest.main()
