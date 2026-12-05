import unittest
from blind_spot_v38 import audit,read_probe
from instrument_fusion_v36 import freeze_competition
from test_concept_proposal_v31 import plan
from test_instrument_fusion_v36 import instruments

def rows(prefix, flipped=False):
    return [{"id":prefix+str(i),"source_ref":prefix+"ref"+str(i),
             "label":(i%2)^int(flipped),"readings":{"A":str(i%2),"B":str(i%2)}}
            for i in range(8)]

def setup():
    p=plan()
    return freeze_competition(p,p["sha256"],instruments(),rows("fusion-train"),budget=2)

def lineage():
    return {"graph":{"a":["shared"],"b":["shared"],"shared":["clock"],"clock":[],
                     "ref":[],"independent":[],"renamed":["clock"]},
            "instruments":{"A":["a"],"B":["b"]},"reference":["ref"],"coverage":"DECLARED_COMPLETE"}

def probe(name="alternate",deps=None):
    return {"id":name,"method":"Use a separate measurement principle",
            "dependencies":["independent"] if deps is None else deps,
            "cost":1,"harm":0,"feasibility":"DECLARED_FEASIBLE",
            "predictions":{"CONSENSUS_VALID":["A"],"COMMON_ERROR":["B"],"REFERENCE_ERROR":["C"]}}

class BlindSpotTests(unittest.TestCase):
    def run_audit(self,flipped=True,ln=None,probes=None,budget=2):
        f=setup()
        return audit(f,f["sha256"],rows("fresh",flipped),lineage() if ln is None else ln,
                     [probe()] if probes is None else probes,budget=budget)

    def test_unanimous_but_wrong(self):
        r=self.run_audit()["record"]
        self.assertEqual(r["status"],"UNANIMOUS_REFERENCE_CONTRADICTION")
        self.assertEqual(len(r["contradicted_cases"]),8)
        self.assertEqual(r["common_dependencies"],["clock","shared"])
        self.assertEqual(r["selected_probe"],"alternate")
        self.assertEqual(r["cause"],"NOT_ESTABLISHED")

    def test_correct_agreement_still_risky(self):
        self.assertEqual(self.run_audit(False)["record"]["status"],"COMMON_DEPENDENCY_RISK")

    def test_renamed_shared_dependency_rejected(self):
        r=self.run_audit(probes=[probe("fake",["renamed"]),probe()])["record"]
        self.assertEqual(r["selected_probe"],"alternate")
        self.assertEqual(r["rejected_probes"][0]["overlap"],["clock"])

    def test_reference_can_be_dependent(self):
        ln=lineage();ln["reference"]=["shared"]
        r=self.run_audit(ln=ln)["record"]
        self.assertEqual(r["reference_overlap"],["clock","shared"])
        self.assertEqual(r["cause"],"NOT_ESTABLISHED")

    def test_unknown_coverage_not_independence(self):
        ln=lineage();ln["graph"]["a"]=[];ln["graph"]["b"]=[];ln["coverage"]="UNKNOWN"
        r=self.run_audit(False,ln)["record"]
        self.assertEqual(r["status"],"DEPENDENCY_COVERAGE_UNKNOWN")
        self.assertEqual(r["independence"],"NOT_ESTABLISHED")

    def test_no_signal_not_proof(self):
        ln=lineage();ln["graph"]["a"]=[];ln["graph"]["b"]=[]
        r=self.run_audit(False,ln)["record"]
        self.assertEqual(r["status"],"NO_OBSERVED_COMMON_MODE_SIGNAL")
        self.assertEqual(r["independence"],"NOT_ESTABLISHED")

    def test_cycle_rejected(self):
        ln=lineage();ln["graph"]["clock"]=["a"]
        with self.assertRaises(ValueError): self.run_audit(ln=ln)

    def test_unknown_dependency_rejected(self):
        ln=lineage();ln["graph"]["a"]=["missing"]
        with self.assertRaises(ValueError): self.run_audit(ln=ln)

    def test_budget_or_unknown_harm(self):
        self.assertIsNone(self.run_audit(budget=0)["record"]["selected_probe"])
        p=probe();p["harm"]=None
        self.assertIsNone(self.run_audit(probes=[p])["record"]["selected_probe"])

    def test_no_discrimination(self):
        p=probe();p["predictions"]={k:["A","B"] for k in p["predictions"]}
        self.assertIsNone(self.run_audit(probes=[p])["record"]["selected_probe"])

    def read(self,outcome,quality="DECLARED_USABLE",**kw):
        p=self.run_audit()
        r=dict({"probe_id":"alternate","evidence_id":"probe-new","source_ref":"probe-ref",
                "outcome":outcome,"quality":quality},**kw)
        return read_probe(p,p["sha256"],r)

    def test_competing_explanations(self):
        for result,rival in (("A","CONSENSUS_VALID"),("B","COMMON_ERROR"),("C","REFERENCE_ERROR")):
            self.assertEqual(self.read(result)["survivors"],[rival])

    def test_all_rivals_can_fail(self):
        self.assertEqual(self.read("OTHER")["status"],"ALL_DECLARED_RIVALS_CONTRADICTED")

    def test_unknown_readout_not_elimination(self):
        self.assertEqual(len(self.read("B","UNKNOWN")["survivors"]),3)

    def test_reuse_rejected(self):
        with self.assertRaises(ValueError): self.read("B",evidence_id="fresh0")
        with self.assertRaises(ValueError): self.read("B",source_ref="freshref0")

    def test_tampering_rejected(self):
        p=self.run_audit();p["record"]["selected_probe"]="changed"
        with self.assertRaises(ValueError): read_probe(p,p["sha256"],{})

if __name__=="__main__": unittest.main()
