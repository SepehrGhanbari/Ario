import sys,unittest
from pathlib import Path
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.7","0.8"))
from blind_protocol import SCHEMA,METHODS,digest,receipt
from private_scoring import verify_key,score,aggregate


def control(a=F(1,6),b=F(1,6),budget="3/32",harm=2):
    public={"schema":SCHEMA,"case_id":"SMOKE_ONLY","observed":{"00":"1/2","01":"0","10":"0","11":"1/2"},
            "cost_budget":budget,"harm_budget":harm}
    mass={"".join(map(str,r)):"0" for r in product((0,1),repeat=3)}
    mass.update({"000":str(F(1,2)-b),"001":str(b),"101":str(F(1,2)-a),"111":str(a)})
    key={"schema":SCHEMA,"case_id":public["case_id"],"public_digest":digest(public),
         "salt":"0"*64,"response_types":mass}
    return {**public,"commitment":digest(key)},key


def collect(c,k):
    means=verify_key(c,k)
    rs=[]
    for method in METHODS:
        t=[]
        while True:
            r=receipt(c,method,t)
            if r["record"]["status"]=="TERMINAL":
                rs.append(r);break
            q=r["record"]["query"]
            t.append({"query":q,"p_y1":str(means[q])})
    return rs


class BlindTests(unittest.TestCase):
    def test_outside_grammar_scored_and_simple_selected(self):
        c,k=control()
        s=score(c,k,collect(c,k))
        self.assertEqual(s["truth"],"1/2")
        self.assertEqual(s["methods"]["integrated"]["wrong_strict"],0)
        self.assertEqual(aggregate([s])["preferred_for_this_roster"],"bounds_only")

    def test_initial_truth_not_passed(self):
        c,k=control()
        c2,k2=control(F(1,2),F(0))
        for m in METHODS:
            a,b=receipt(c,m,[])["record"],receipt(c2,m,[])["record"]
            a.pop("case_digest");b.pop("case_digest")
            self.assertEqual(a,b)

    def test_extra_public_fields_rejected(self):
        c,k=control()
        with self.assertRaises(ValueError):
            receipt({**c,"answer":k},"integrated",[])

    def test_changed_answer_rejected(self):
        c,k=control()
        k["salt"]="1"*64
        with self.assertRaises(ValueError):
            verify_key(c,k)

    def test_changed_public_budget_rejected(self):
        c,k=control()
        c["cost_budget"]="0"
        with self.assertRaises(ValueError):
            verify_key(c,k)

    def test_inconsistent_response_type_law_rejected_even_with_valid_commitment(self):
        c,k=control()
        k["response_types"]["000"]="0"
        k["response_types"]["010"]="1/3"
        c["commitment"]=digest(k)
        with self.assertRaises(ValueError):
            verify_key(c,k)

    def test_wrong_query_rejected(self):
        c,k=control()
        with self.assertRaises(ValueError):
            receipt(c,"integrated",[{"query":"x1","p_y1":"1/2"}])

    def test_wrong_measurement_rejected_even_with_recomputed_receipt(self):
        c,k=control()
        rs=collect(c,k)
        i=next(i for i,r in enumerate(rs) if r["record"]["method"]=="integrated")
        rs[i]=receipt(c,"integrated",[{"query":"x0","p_y1":"0"}])
        with self.assertRaises(ValueError):
            score(c,k,rs)

    def test_tampered_receipt_rejected(self):
        c,k=control()
        rs=collect(c,k)
        rs[0]["record"]["preference"]="NO_ACT"
        rs[0]["sha256"]=digest(rs[0]["record"])
        with self.assertRaises(ValueError):
            score(c,k,rs)

    def test_missing_baseline_rejected(self):
        c,k=control()
        with self.assertRaises(ValueError):
            score(c,k,collect(c,k)[:-1])

    def test_zero_budget_never_queries(self):
        c,k=control(budget="0",harm=0)
        for m in METHODS:
            r=receipt(c,m,[])["record"]
            self.assertEqual(r["status"],"TERMINAL")
            self.assertEqual(r["cost"],"0")

    def test_restricted_budget_does_not_force_decision(self):
        c,k=control(budget="1/16",harm=1)
        s=score(c,k,collect(c,k))
        self.assertEqual(s["methods"]["integrated"]["unresolved"],1)

    def test_duplicate_roster_rejected(self):
        c,k=control()
        s=score(c,k,collect(c,k))
        with self.assertRaises(ValueError):
            aggregate([s,s])

    def test_noncanonical_fraction_rejected(self):
        c,k=control()
        c["cost_budget"]="6/64"
        with self.assertRaises(ValueError):
            receipt(c,"integrated",[])

    def test_scoring_does_not_assert_independence(self):
        c,k=control()
        s=score(c,k,collect(c,k))
        self.assertEqual(s["external_independence"],"NOT_ESTABLISHED_BY_CODE")
        self.assertEqual(s["pre_reveal_receipt_order"],"REQUIRES_EXTERNAL_RECORD")
        self.assertFalse(s["action_authorized"])

if __name__=="__main__":
    unittest.main()
