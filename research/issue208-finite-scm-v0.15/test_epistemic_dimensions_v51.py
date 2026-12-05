import unittest
from epistemic_dimensions_v51 import freeze,evaluate,reproject
from test_unknown_frontier_v49 import FrontierTests,readings

PATTERNS=("aabb","abab","abba","abac","abcb")

def cases(prefix,domains,reverse=False):
    out=[]
    for d in domains:
        for t in PATTERNS:
            for _ in range(2):
                i=len(out)
                out.append({"id":prefix+str(i),"source_ref":prefix+"ref"+str(i),
                    "domain":d,"old":"four observations","trace":list(t),
                    "label":int(t=="abab")^int(reverse),"quality":"DECLARED_USABLE"})
    return out

class DimensionTests(unittest.TestCase):
    def make(self,edit=None,inventory="DECLARED_REVIEWED"):
        p=FrontierTests().make();g=FrontierTests().gap(p)["id"]
        t=cases("dimension-training",["A","B"])
        if edit:edit(t)
        return freeze(p,p["sha256"],g,readings(g),t,inventory_status=inventory)

    def run_eval(self,p,h=None):
        return evaluate(p,p["sha256"],cases("dimension-holdout",["C"]) if h is None else h)

    def test_relational_axis_transfer(self):
        p=self.make()
        self.assertEqual(p["record"]["survivors"],["CROSSING_RECURRENCE"])
        r=self.run_eval(p)
        self.assertEqual(r["status"],"AXIS_TRANSFER_SUPPORTED")
        self.assertEqual(r["results"][0]["correct"],10)
        self.assertEqual(r["old"]["abstained"],10)
        self.assertEqual(r["unordered_counts"]["correct"],4)
        self.assertFalse(r["adoption_authorized"])

    def test_reversed_law_refutes(self):
        p=self.make()
        r=self.run_eval(p,cases("dimension-holdout",["C"],True))
        self.assertEqual(r["status"],"AXIS_TRANSFER_NOT_SUPPORTED")
        self.assertEqual(r["results"][0]["wrong"],10)

    def test_renaming_tokens_invariant(self):
        p=self.make();h=cases("dimension-holdout",["C"])
        for r in h:r["trace"]=[{"a":"x","b":"y","c":"z"}[v] for v in r["trace"]]
        self.assertEqual(self.run_eval(p,h)["status"],"AXIS_TRANSFER_SUPPORTED")

    def test_missing_holdout_not_success(self):
        p=self.make();h=cases("dimension-holdout",["C"]);h[0]["trace"][0]=None
        self.assertEqual(self.run_eval(p,h)["status"],"AXIS_TRANSFER_NOT_SUPPORTED")

    def test_single_label_target_not_full_distinction(self):
        p=self.make();h=cases("dimension-holdout",["C"])
        h=[r for r in h if r["label"]==0]
        self.assertEqual(self.run_eval(p,h)["status"],"AXIS_TRANSFER_NOT_SUPPORTED")

    def test_tied_axes_retained(self):
        def edit(t):
            t[:]=[r for r in t if "".join(r["trace"]) in ("aabb","abab")]
        p=self.make(edit)
        self.assertGreater(len(p["record"]["survivors"]),1)
        self.assertIn("CROSSING_RECURRENCE",p["record"]["survivors"])

    def test_no_conflicts_no_axis(self):
        p=self.make(lambda t:[r.update(label=0) for r in t])
        self.assertEqual(p["record"]["status"],"NO_SUPPORTED_AXIS_IN_GRAMMAR")

    def test_identical_trace_conflicts_no_axis(self):
        def edit(t):
            for r in t:r["trace"]=list("aaaa")
        p=self.make(edit)
        self.assertEqual(p["record"]["status"],"NO_SUPPORTED_AXIS_IN_GRAMMAR")

    def test_inventory_unknown_blocks(self):
        with self.assertRaises(ValueError):self.make(inventory="UNKNOWN")

    def test_target_source_domain_rejected(self):
        p=self.make()
        with self.assertRaises(ValueError):self.run_eval(p,cases("dimension-holdout",["A"]))

    def test_reused_evidence_rejected(self):
        p=self.make();h=cases("dimension-holdout",["C"]);h[0]["source_ref"]="dimension-trainingref0"
        with self.assertRaises(ValueError):self.run_eval(p,h)

    def test_full_roster_archive_projection(self):
        p=self.make()
        q=p["record"]["question_ids"][0]
        arc={q:[{"source_ref":"archive-a","trace":list("abab"),"quality":"DECLARED_USABLE"},
                {"source_ref":"archive-b","trace":list("aabb"),"quality":"DECLARED_USABLE"},
                {"source_ref":"archive-c","trace":[None]*4,"quality":"UNKNOWN"}]}
        r=reproject(p,p["sha256"],arc)
        self.assertEqual(len(r["questions"]),len(p["record"]["question_ids"]))
        x=next(x for x in r["questions"] if x["question_id"]==q)
        self.assertEqual(x["possible_coordinates"],{"CROSSING_RECURRENCE":[0,1]})
        self.assertEqual(x["status"],"PARTIAL_COVERAGE")
        self.assertTrue(all(x["status"]=="NO_ARCHIVE_EVIDENCE" for x in r["questions"] if x["question_id"]!=q))
        self.assertEqual(r["use"],"RETROSPECTIVE_NOT_FRESH_VALIDATION")

    def test_tamper(self):
        p=self.make();p["record"]["survivors"]=[]
        with self.assertRaises(ValueError):self.run_eval(p)

if __name__=="__main__":unittest.main()
