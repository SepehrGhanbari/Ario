import unittest
from unknown_kinship_v47 import freeze,evaluate
from emergent_questions_v46 import discover
from test_emergent_questions_v46 import calibration,traces
from test_joint_epistemic_v45 import measurements

ROLES=["Declared perturbation role","Declared reset role"]
def readouts(c,prefix,name,cells,flip=False):
    rows=[];assign={}
    for a,b in cells:
        for _ in range(2):
            i=len(rows)
            r=traces(c,prefix)[0]
            r["id"]=prefix+str(i);r["source_ref"]=prefix+"ref"+str(i)
            y=a^b^int(flip)
            r["trace"]=["a","a","a"] if not y else {
                "RETURN_AFTER_CHANGE":["a","b","a"],
                "PERSISTENT_CHANGE":["a","b","b"],
                "DELAYED_CHANGE":["a","a","b"]}[name]
            rows.append(r);assign[r["id"]]=[a,b]
    return rows,assign

def fixture():
    c=calibration()
    h=measurements(c["record"]["proposal_id"],"kinship-parent-holdout")
    bundles=[]
    for domain,name,cells in (
        ("A","RETURN_AFTER_CHANGE",[(0,0),(0,1),(1,0)]),
        ("B","PERSISTENT_CHANGE",[(0,1),(1,0),(1,1)]),
        ("C","DELAYED_CHANGE",[(0,0),(0,1),(1,0),(1,1)])):
        p=discover(c,c["sha256"],h,traces(c,"kinship-discovery-"+domain))
        q=next(x for x in p["record"]["questions"] if x["spec"]["predicate"]==name)
        r,a=readouts(c,"kinship-replication-"+domain,name,cells)
        bundles.append({"domain":domain,"plan":p,"plan_sha256":p["sha256"],"question_id":q["id"],
                        "replication":r,"factor_alignment":["Declared local perturbation "+domain,"Declared local reset "+domain],
                        "assignments":None if domain=="C" else a})
    return c,bundles

class KinshipTests(unittest.TestCase):
    def make(self):
        c,b=fixture()
        return c,freeze(b,target="C",role_definitions=ROLES)
    def read(self,c,p,flip=False,cells=None):
        r,a=readouts(c,"kinship-target","DELAYED_CHANGE",cells if cells is not None else [(0,0),(0,1),(1,0),(1,1)],flip)
        return evaluate(p,p["sha256"],r,a)
    def test_shared_law_transfer_and_pooled_gain(self):
        c,p=self.make()
        self.assertEqual(p["record"]["common_rules"],[[0,1,1,0]])
        self.assertEqual(p["record"]["question_kind"],"SHARED_EFFECT_REVERSAL")
        self.assertEqual(p["record"]["source_contrasts"][0]["interaction"],-2)
        self.assertTrue(all(len(x)==2 for x in p["record"]["source_rules"].values()))
        r=self.read(c,p)
        self.assertEqual(r["status"],"CROSS_DOMAIN_PREDICTION_SUPPORTED")
        self.assertEqual(r["joint_score"]["correct"],8)
        self.assertTrue(r["pooled_gain"])
        self.assertTrue(all(x["correct"]==6 for x in r["single_source_scores"].values()))
        self.assertEqual(r["root_cause"],"NOT_IDENTIFIED")
        self.assertIn("SAME_LAW_DIFFERENT_MECHANISMS",r["mechanism_rivals_retained"])
    def test_transfer_refuted(self):
        c,p=self.make()
        self.assertEqual(self.read(c,p,True)["status"],"SHARED_LAW_REFUTED_ON_TARGET")
    def test_partial_target_not_support(self):
        c,p=self.make()
        self.assertEqual(self.read(c,p,cells=[(0,0),(0,1)])["status"],"INCOMPLETE_TARGET_COVERAGE")
    def test_incompatible_sources_retained(self):
        c,b=fixture()
        r,a=readouts(c,"kinship-replication-B-alt","PERSISTENT_CHANGE",[(0,1),(1,0),(1,1)],True)
        b[1]["replication"]=r;b[1]["assignments"]=a
        p=freeze(b,target="C",role_definitions=ROLES)
        self.assertEqual(p["record"]["status"],"NO_SHARED_LAW_IN_DECLARED_GRAMMAR")
        self.assertEqual(self.read(c,p)["status"],"NO_FROZEN_SHARED_LAW")
    def test_target_assignments_blocked(self):
        c,b=fixture()
        b[2]["assignments"]={}
        with self.assertRaises(ValueError):freeze(b,target="C",role_definitions=ROLES)
    def test_cross_domain_reuse_blocked(self):
        c,b=fixture()
        b[1]["replication"][0]["id"]=b[0]["replication"][0]["id"]
        with self.assertRaises(ValueError):freeze(b,target="C",role_definitions=ROLES)
    def test_unreplicated_question_blocked(self):
        c,b=fixture()
        for r in b[0]["replication"]:r["trace"]=["a","a","a"]
        with self.assertRaises(ValueError):freeze(b,target="C",role_definitions=ROLES)
    def test_missing_target_quality_not_support(self):
        c,p=self.make()
        r,a=readouts(c,"kinship-target","DELAYED_CHANGE",[(0,0),(0,1),(1,0),(1,1)])
        r[0]["quality"]="UNKNOWN"
        self.assertEqual(evaluate(p,p["sha256"],r,a)["status"],"INCOMPLETE_TARGET_COVERAGE")
    def test_reuse_target_replication_blocked(self):
        c,p=self.make()
        r=p["record"]["domains"]["C"]["bundle"]["replication"]
        a={x["id"]:[0,0] for x in r}
        with self.assertRaises(ValueError):evaluate(p,p["sha256"],r,a)
    def test_tamper(self):
        c,p=self.make();p["record"]["common_rules"]=[]
        with self.assertRaises(ValueError):self.read(c,p)
if __name__=="__main__":unittest.main()
