import unittest
from copy import deepcopy
from test_noninstrumental_value_v61 import cases,histories
from noninstrumental_value_v61 import freeze as prior_freeze,evaluate as prior_evaluate
from test_shared_principles_v37 import hist
from predictive_revision import digest
from artistic_meaning_v62 import freeze,evaluate,proposition

def archive():
    return [{"id":"a","tokens":["x","y","x","x","y","x"],"source_ref":"archive:a"},
            {"id":"b","tokens":["u","v","v","u","v","v"],"source_ref":"archive:b"}]
def selection():
    return [{"work":"a","half":0},{"work":"b","half":1}]
class ArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=prior_freeze("beauty",["creator"],cases(),unrepresented=[])
        r=prior_evaluate(p,p["sha256"],histories(p))
        cls.args=(p,p["sha256"],r,r["sha256"])
        cls.p=cls.plan()
    @classmethod
    def plan(cls,a=None):
        return freeze(*cls.args,archive() if a is None else a,selection(),
                      {"statement":"A contrast of repetition","source_ref":"creator:intent"},["A","B"])
    def readings(self,p=None):
        p=self.p if p is None else p;out={}
        for who,statement in (("A","Return followed by departure"),("B","Continuity through contrast")):
            z={"statement":statement,"anchors":[{"left":0,"right":2,"relation":"same"},{"left":4,"right":5,"relation":"same"}],
               "source_ref":"reading:"+who};hs={}
            for k,phase in [(k,"blind") for k in p["record"]["artifacts"]]+[("candidate","revealed")]:
                key=k+":"+phase;state="endorsed" if k in ("candidate","renamed") else "not_endorsed"
                hs[key]=hist(who,"art:"+key,digest(proposition(p,who,z,k,phase)),state,"review:"+who+":"+key)
            out[who]={**z,"histories":hs}
        return out
    def run_case(self,p=None,z=None):
        p=self.p if p is None else p
        return evaluate(*self.args,p,p["sha256"],self.readings(p) if z is None else z)["record"]
    def test_composition(self):
        self.assertEqual(self.p["record"]["classification"],"CROSS_SOURCE_COMPOSITION_NEW_TO_ARCHIVE")
        self.assertEqual(self.p["record"]["artifacts"]["candidate"],["x","y","x","u","v","v"])
    def test_multiple_readings(self):
        r=self.run_case();self.assertEqual(r["distinct_supported_statement_count"],2)
        self.assertFalse(r["creator_agreement_required"])
    def test_exact_copy_detected(self):
        a=archive()+[{"id":"c","tokens":["x","y","x","u","v","v"],"source_ref":"archive:c"}]
        self.assertEqual(self.plan(a)["record"]["classification"],"EXACT_ARCHIVE_MATCH")
    def test_renamed_copy_detected(self):
        a=archive()+[{"id":"c","tokens":["j","k","j","l","m","m"],"source_ref":"archive:c"}]
        self.assertEqual(self.plan(a)["record"]["classification"],"RENAMED_STRUCTURE_MATCH")
    def replace(self,z,who,key,state,pressure="none_reported"):
        k,phase=key.rsplit(":",1);q=z[who];i={x:q[x] for x in ("statement","anchors","source_ref")}
        q["histories"][key]=hist(who,"art:"+key,digest(proposition(self.p,who,i,k,phase)),state,"replacement:"+who+":"+key,pressure)
    def test_control_endorsement(self):
        z=self.readings();self.replace(z,"A","source:a:blind","endorsed")
        self.assertEqual(self.run_case(z=z)["reports"]["A"]["status"],"READING_ALSO_ENDORSED_FOR_CONTROL")
    def test_rename_control(self):
        z=self.readings();self.replace(z,"A","renamed:blind","not_endorsed")
        self.assertEqual(self.run_case(z=z)["reports"]["A"]["status"],"READING_NOT_RENAME_STABLE")
    def test_creator_disclosure_change_preserved(self):
        z=self.readings();self.replace(z,"A","candidate:revealed","not_endorsed")
        self.assertTrue(self.run_case(z=z)["reports"]["A"]["changed_after_intent_disclosure"])
    def test_pressure_not_support(self):
        z=self.readings();self.replace(z,"A","candidate:blind","endorsed","reported")
        self.assertEqual(self.run_case(z=z)["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_missing_reader(self):
        z=self.readings();del z["B"]
        self.assertEqual(self.run_case(z=z)["reports"]["B"]["status"],"MISSING_READER")
    def test_missing_history(self):
        z=self.readings();del z["A"]["histories"]["candidate:blind"]
        self.assertEqual(self.run_case(z=z)["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_reused_history_rejected(self):
        z=self.readings();z["A"]["histories"]["renamed:blind"]=z["A"]["histories"]["candidate:blind"]
        with self.assertRaises(ValueError):self.run_case(z=z)
    def test_no_subjective_claim(self):
        r=self.run_case();self.assertEqual(r["semantic_distinctness"],"NOT_ESTABLISHED")
        self.assertFalse(r["action_authorized"])
    def test_resealed_tamper(self):
        p=deepcopy(self.p);p["record"]["classification"]="PROVEN_NOVEL";p["sha256"]=digest(p["record"])
        with self.assertRaises(ValueError):self.run_case(p,z={})
