import unittest
from copy import deepcopy
from test_value_formation_v63 import FormationTests
from value_formation_v63 import evaluate as form_eval
from test_shared_principles_v37 import hist
from predictive_revision import digest
from value_method_v64 import protocol,freeze,evaluate,proposal,GRID

def cases():
    return [{"id":"method:"+t+str(i),"task":t,"bits":list(b),"source_ref":"method:case:"+t+str(i),
        "comparison":"Declared optional contrast","admissibility":"allowed"}
        for t in ("training","target1","target2") for i,b in enumerate(GRID)]
def rule(c):
    a,b,z=c["bits"];v=a&b
    return v if c["task"]=="training" else v^z if c["task"]=="target1" else 1-v
class ValueMethodTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        FormationTests.setUpClass();t=FormationTests();p=t.p
        r=form_eval(*t.args,p,p["sha256"],t.histories())
        cls.args=(t.args,p,p["sha256"],r,r["sha256"])
        cls.p=protocol(*cls.args,cases(),[0,1,2,4,6])
    def histories(self,training,fn=rule,pressure="none_reported"):
        return {w:{c["id"]:hist(w,"value-method:"+c["id"],digest(proposal(self.p,w,c)),
            "endorsed" if fn(c) else "not_endorsed","method:read:"+w+":"+c["id"],pressure)
            for c in self.p["record"]["cases"] if (c["task"]=="training")==training} for w in self.p["record"]["readers"]}
    def run_case(self,train=None,hold=None):
        f=freeze(*self.args,self.p,self.p["sha256"],self.histories(True) if train is None else train)
        return evaluate(*self.args,self.p,self.p["sha256"],f,f["sha256"],self.histories(False) if hold is None else hold)["record"]
    def test_residual_and_gain(self):
        r=self.run_case()["reports"]["A"];self.assertEqual(r["status"],"CONDITIONAL_METHOD_GAIN")
        self.assertEqual(r["totals"]["child"],{"correct":6,"wrong":0,"unknown":0})
    def test_parent_not_falsified(self):
        self.assertEqual(self.run_case(train=self.histories(True,lambda c:c["bits"][0]))["reports"]["A"]["status"],"PARENT_NOT_FALSIFIED")
    def test_outside_child(self):
        r=self.run_case(hold=self.histories(False,lambda c:c["bits"][0]&c["bits"][1]&c["bits"][2]))
        self.assertEqual(r["reports"]["A"]["status"],"CHILD_REFUTED_OR_INCOMPLETE")
    def test_lookup_tie(self):
        r=self.run_case(hold=self.histories(False,lambda c:c["bits"][0]&c["bits"][1]))
        self.assertEqual(r["reports"]["A"]["status"],"NO_STRICT_GAIN_OVER_CONTROLS")
    def test_missing_training(self):
        h=self.histories(True);h["A"].pop(next(iter(h["A"])))
        self.assertEqual(self.run_case(train=h)["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_missing_holdout(self):
        h=self.histories(False);h["A"].pop(next(iter(h["A"])))
        self.assertEqual(self.run_case(hold=h)["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_pressure(self):
        self.assertEqual(self.run_case(hold=self.histories(False,pressure="reported"))["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_per_reader(self):
        h=self.histories(True);h["B"]=self.histories(True,lambda c:0)["B"]
        r=self.run_case(train=h)["reports"];self.assertEqual(r["A"]["status"],"CONDITIONAL_METHOD_GAIN")
        self.assertEqual(r["B"]["status"],"PARENT_NOT_FALSIFIED")
    def test_no_extra_probe(self):
        with self.assertRaises(ValueError):protocol(*self.args,cases(),list(range(8)))
    def test_reused_scope(self):
        h=self.histories(False);keys=list(h["A"]);h["A"][keys[1]]=h["A"][keys[0]]
        with self.assertRaises(ValueError):self.run_case(hold=h)
    def test_tamper(self):
        f=freeze(*self.args,self.p,self.p["sha256"],self.histories(True))
        f["record"]["reports"]["A"]["child_basis"]=[]
        f["sha256"]=digest(f["record"])
        with self.assertRaises(ValueError):evaluate(*self.args,self.p,self.p["sha256"],f,f["sha256"],{})
    def test_no_adoption(self):
        r=self.run_case();self.assertEqual(r["adoption"],"NONE");self.assertFalse(r["action_authorized"])
