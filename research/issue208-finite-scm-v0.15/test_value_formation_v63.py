import unittest
from copy import deepcopy
from itertools import product
from test_artistic_meaning_v62 import ArtTests
from artistic_meaning_v62 import evaluate as art_eval
from test_shared_principles_v37 import hist
from predictive_revision import digest
from value_formation_v63 import freeze,evaluate,proposition,PHASES

def cases():
    return [{"id":phase+str(i),"phase":phase,"bits":list(b),"source_ref":"formation:case:"+phase+str(i),
             "comparison":"Optional declared value contrast","admissibility":"allowed"}
            for phase in PHASES for i,b in enumerate(product((0,1),repeat=2))]
def candidate():
    return {"old_dimension":"utility","candidate_dimension":"respect for contrast","source_ref":"formation:candidate"}
def new_rule(c):
    return c["bits"][0] if c["phase"] in ("before","control") else c["bits"][1]
class FormationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ArtTests.setUpClass()
        t=ArtTests();p=t.p
        r=art_eval(*t.args,p,p["sha256"],t.readings())
        cls.args=(t.args,p,p["sha256"],r,r["sha256"])
        cls.p=freeze(*cls.args,candidate(),cases(),unrepresented=[])
    def histories(self,p=None,rule=new_rule,pressure="none_reported"):
        p=self.p if p is None else p
        return {w:{c["id"]:hist(w,"formation:"+c["id"],digest(proposition(p,w,c["id"])),
            "endorsed" if rule(c) else "not_endorsed","formation:read:"+w+":"+c["id"],pressure)
            for c in p["record"]["cases"]} for w in p["record"]["readers"]}
    def run_case(self,p=None,hs=None,rule=new_rule):
        p=self.p if p is None else p
        return evaluate(*self.args,p,p["sha256"],self.histories(p,rule) if hs is None else hs)["record"]
    def status(self,rule):return self.run_case(rule=rule)["reports"]["A"]["status"]
    def test_new_recorded_dimension(self):
        self.assertEqual(self.status(new_rule),"NEW_RECORDED_DIMENSION_PATTERN")
    def test_preexisting_recorded(self):
        self.assertEqual(self.status(lambda c:c["bits"][1]),"PRIOR_CANDIDATE_PATTERN_RECORDED")
    def test_old_dimension_revision(self):
        self.assertEqual(self.status(lambda c:c["bits"][0] if c["phase"] in ("before","control") else 1-c["bits"][0]),"OLD_DIMENSION_PATTERN_REVISED")
    def test_prior_candidate_revision(self):
        self.assertEqual(self.status(lambda c:c["bits"][1] if c["phase"] in ("before","control") else 1-c["bits"][1]),"PRIOR_CANDIDATE_PATTERN_REVISED")
    def test_control_shift(self):
        self.assertEqual(self.status(lambda c:c["bits"][0] if c["phase"]=="before" else c["bits"][1]),"CONTROL_SHIFT")
    def test_delayed_loss(self):
        self.assertEqual(self.status(lambda c:c["bits"][1] if c["phase"]=="after" else c["bits"][0]),"DELAYED_PATTERN_CHANGED")
    def test_no_change(self):
        self.assertEqual(self.status(lambda c:c["bits"][0]),"NO_RECORDED_CHANGE")
    def test_pressure(self):
        self.assertEqual(self.run_case(hs=self.histories(pressure="reported"))["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_missing(self):
        hs=self.histories();del hs["A"]["before0"]
        self.assertEqual(self.run_case(hs=hs)["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_independent_dissent(self):
        hs=self.histories();hs["B"]=self.histories(rule=lambda c:0)["B"]
        r=self.run_case(hs=hs);self.assertEqual(r["reports"]["A"]["status"],"NEW_RECORDED_DIMENSION_PATTERN")
        self.assertEqual(r["reports"]["B"]["status"],"NO_RECORDED_CHANGE")
    def test_incomplete_grid(self):
        with self.assertRaises(ValueError):freeze(*self.args,candidate(),cases()[:-1],unrepresented=[])
    def test_missing_party(self):
        p=freeze(*self.args,candidate(),cases(),unrepresented=["C"])
        self.assertEqual(self.run_case(p)["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_conflicting_replicates(self):
        cs=cases();z=deepcopy(cs[0]);z.update(id="duplicate",source_ref="formation:case:duplicate");cs.append(z)
        p=freeze(*self.args,candidate(),cs,unrepresented=[])
        r=self.run_case(p,rule=lambda c:1 if c["id"]=="duplicate" else new_rule(c))
        self.assertEqual(r["reports"]["A"]["status"],"CONFLICTING_DECLARATIONS")
    def test_no_origin_or_adoption_claim(self):
        r=self.run_case();self.assertEqual(r["causal_origin"],"NOT_IDENTIFIED")
        self.assertEqual(r["new_value"],"NOT_ESTABLISHED");self.assertEqual(r["adoption"],"NONE")
        self.assertFalse(r["action_authorized"])
    def test_resealed_tamper(self):
        p=deepcopy(self.p);p["record"]["art_status"]={};p["sha256"]=digest(p["record"])
        with self.assertRaises(ValueError):self.run_case(p,hs={})
