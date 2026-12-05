import unittest
from copy import deepcopy
from test_mutual_capacity_v55 import MutualTests,contract
from preference_evolution_v35 import start,append
from predictive_revision import digest
from relational_identity_v58 import assess,revise,proposition,subject,PHASES
def declaration(who,asp,phase,ah,cid,yes,pressure="none_reported",setting="private"):
    h=start(who,subject(asp,phase),proposition_sha256=digest(proposition(ah,cid,who,asp,phase)))
    return add(h,who,asp,phase,yes,pressure,setting,"first")
def add(h,who,asp,phase,yes,pressure,setting,tag):
    eid="identity:"+who+":"+asp["id"]+":"+phase+":"+tag
    e={"id":eid,"kind":"declaration","party":who,"subject":subject(asp,phase),"source_ref":eid,
       "statement":"Synthetic self-description","proposition_sha256":h["record"]["proposition_sha256"],
       "endorsement":"endorsed" if yes else "not_endorsed","origin":"unknown","pressure":pressure,
       "setting":setting,"influence":"interaction" if phase=="encounter" else "unknown","review_binding":None}
    return append(h,h["sha256"],e)
def make(a,cid="mutual",values=(False,True,True,False),pressure=False):
    out={}
    for who in ("A","B"):
        asp={"id":"new-"+who,"statement":"I describe myself as a contributor in a new domain."}
        out[who]=[{"aspect":asp,"histories":{k:declaration(who,asp,k,a["sha256"],cid,v,
                    "reported" if pressure and who=="A" and k=="encounter" else "none_reported") for k,v in zip(PHASES,values)}}]
    return out
class IdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        MutualTests.setUpClass();cls.args=MutualTests.args;cls.a=MutualTests.a;cls.cid=MutualTests.cid
        cls.e=make(cls.a);cls.z=cls.run_a()
    @classmethod
    def run_a(cls,es=None,a=None,cid="mutual"):
        a=cls.a if a is None else a
        return assess(*cls.args,a,a["sha256"],cid,make(a,cid) if es is None else es)
    def status(self,z):return z["record"]["reports"][self.cid]["status"]
    def test_mutual_candidate(self):
        self.assertEqual(self.status(self.z),"MUTUAL_PERSISTENT_DESCRIPTION_AND_CAPACITY_CANDIDATE")
        self.assertFalse(self.z["record"]["identity_modified"])
    def test_temporary_and_solo_controls(self):
        for values,expected in (((False,True,False,False),"ENCOUNTER_ONLY_DESCRIPTION"),((False,True,True,True),"SOLO_ALTERNATIVE_ALSO_ENDORSED")):
            z=self.run_a(make(self.a,values=values))
            self.assertEqual(self.status(z),"NO_MUTUAL_PERSISTENT_PATTERN")
            self.assertEqual(z["record"]["self_descriptions"]["A"][0]["status"],expected)
    def test_prior_revision_not_automatically_identity_loss(self):
        z=self.run_a(make(self.a,values=(True,True,False,True)))
        self.assertEqual(z["record"]["self_descriptions"]["A"][0]["status"],"PRIOR_DESCRIPTION_REVISED")
    def test_reported_pressure_even_after_reaffirmation(self):
        z=self.run_a(make(self.a,pressure=True))
        self.assertEqual(self.status(z),"PRESSURE_OR_EXIT_CONTROL_REVIEW")
    def test_exit_gate(self):
        c=contract();c["terms"]["A"]["exit"]="other_approval";a=MutualTests.run_a(cs=[c])
        self.assertEqual(self.status(self.run_a(a=a)),"PRESSURE_OR_EXIT_CONTROL_REVIEW")
    def test_loan_not_independent_capacity(self):
        self.assertEqual(self.status(self.run_a(cid="loan")),"MUTUAL_DESCRIPTION_PATTERN_WITHOUT_CAPACITY_CERTIFICATE")
    def test_missing_phase_and_coverage(self):
        e=deepcopy(self.e);del e["A"][0]["histories"]["solo_control"]
        self.assertEqual(self.status(self.run_a(e)),"UNRESOLVED_SELF_DESCRIPTION")
        a=MutualTests.run_a(missing=["C"])
        self.assertEqual(self.status(self.run_a(a=a)),"DECLARED_RELATIONAL_CONSTRAINT_OR_COVERAGE_BLOCK")
    def test_binding(self):
        e=deepcopy(self.e);e["A"][0]["histories"]["before"]=e["B"][0]["histories"]["before"]
        with self.assertRaises(ValueError):self.run_a(e)
    def test_append_only_reversal(self):
        e=deepcopy(self.e);x=e["A"][0];h=x["histories"]["after_exit"]
        x["histories"]["after_exit"]=add(h,"A",x["aspect"],"after_exit",False,"none_reported","private","correction")
        z=revise(*self.args,self.a,self.a["sha256"],self.z,self.z["sha256"],e)["record"]
        self.assertEqual(z["prior"],self.z)
        self.assertEqual(self.status(z["updated"]),"NO_MUTUAL_PERSISTENT_PATTERN")
        e["A"][0]["histories"]["after_exit"]=declaration("A",x["aspect"],"after_exit",self.a["sha256"],"mutual",False)
        with self.assertRaises(ValueError):revise(*self.args,self.a,self.a["sha256"],self.z,self.z["sha256"],e)
    def test_parent_tampering_and_determinism(self):
        self.assertEqual(self.z,self.run_a())
        a=deepcopy(self.a);a["record"]["consent"]="VERIFIED";a["sha256"]=digest(a["record"])
        with self.assertRaises(ValueError):self.run_a(a=a)
if __name__=="__main__":unittest.main()
