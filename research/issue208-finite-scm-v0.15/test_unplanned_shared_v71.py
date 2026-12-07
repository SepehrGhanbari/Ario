import unittest
from copy import deepcopy
import test_shared_future_v70 as prev
from unplanned_shared_v71 import freeze,evaluate
from predictive_revision import digest

def contract():
    c=prev.contract();c["recipes"][0]["produces"]["unplanned"]=1
    return c

def forecasts():
    return {q:{"anticipated":["joint-result"],"excluded":[],"coverage":"declared_complete",
        "source_ref":"forecast:"+q} for q in ("A","B","__joint__")}

class UnplannedSharedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prev.SharedFutureTests.setUpClass()
        t=prev.SharedFutureTests;cls.args=(*t.args,t.p,t.p["sha256"])
    def run_case(self,c=None,fs=None):
        f=freeze(*self.args,contract() if c is None else c,forecasts() if fs is None else fs)
        return evaluate(*self.args,f,f["sha256"])["record"]
    def row(self,r,t="unplanned"):
        return next(x for x in r["rows"] if x["token"]==t)
    def test_unplanned_joint(self):
        z=self.row(self.run_case());self.assertTrue(z["conditional_unplanned_complementarity"])
        self.assertEqual(z["classification"],"UNRECORDED_IN_DECLARED_FORECASTS")
        self.assertEqual(z["joint_witness"]["necessary_contributors"],["A","B"])
    def test_planned(self):
        self.assertEqual(self.row(self.run_case(),"joint-result")["classification"],"PLANNED_OUTPUT")
    def test_foreseen_by_one(self):
        f=forecasts();f["B"]["anticipated"].append("unplanned")
        z=self.row(self.run_case(fs=f));self.assertEqual(z["classification"],"ANTICIPATED_BY_AT_LEAST_ONE")
        self.assertFalse(z["conditional_unplanned_complementarity"])
    def test_counterforecast(self):
        f=forecasts();f["A"]["excluded"].append("unplanned")
        z=self.row(self.run_case(fs=f));self.assertEqual(z["classification"],"COUNTERFORECAST_OUTPUT_IN_DECLARED_SCOPE")
        self.assertEqual(z["negative_forecasts"],["A"])
    def test_partial_forecast(self):
        f=forecasts();f["B"]["coverage"]="partial"
        z=self.row(self.run_case(fs=f));self.assertEqual(z["classification"],"FORECAST_COVERAGE_UNRESOLVED")
        self.assertFalse(z["conditional_unplanned_complementarity"])
    def test_joint_forecast(self):
        f=forecasts();f["__joint__"]["anticipated"].append("unplanned")
        self.assertEqual(self.row(self.run_case(fs=f))["classification"],"ANTICIPATED_BY_AT_LEAST_ONE")
    def test_solo_not_emergent(self):
        c=contract();c["recipes"][0]["requires"].pop("input-B")
        self.assertFalse(self.row(self.run_case(c=c))["conditional_unplanned_complementarity"])
    def test_declined_offer(self):
        c=contract();c["offers"]["B"]["release"]="denied"
        self.assertEqual(self.row(self.run_case(c=c))["classification"],"NO_REACHABILITY_WITNESS")
    def test_constraints_visible(self):
        c=contract();c["procedures"]["B"]["personal_authority"]="other"
        self.assertEqual(self.run_case(c=c)["inherited_status"],"DECLARED_PROCEDURAL_CONSTRAINT")
    def test_unmodeled_preserved(self):
        r=self.run_case();self.assertTrue(r["unmodeled"]);self.assertIsNone(r["selected_goal"])
        self.assertFalse(r["action_authorized"])
    def test_missing_forecast_rejected(self):
        f=forecasts();del f["A"]
        with self.assertRaises(ValueError):self.run_case(fs=f)
    def test_contradictory_forecast_rejected(self):
        f=forecasts();f["A"]["excluded"].append("joint-result")
        with self.assertRaises(ValueError):self.run_case(fs=f)
    def test_reused_ref_rejected(self):
        f=forecasts();f["A"]["source_ref"]="shared:contract"
        with self.assertRaises(ValueError):self.run_case(fs=f)
    def test_resealed_used_refs_tamper(self):
        f=freeze(*self.args,contract(),forecasts());f["record"]["used_refs"]=[];f["sha256"]=digest(f["record"])
        with self.assertRaises(ValueError):evaluate(*self.args,f,f["sha256"])
