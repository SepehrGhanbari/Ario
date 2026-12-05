"""Synthetic controls using actual coevolution rounds and shared dependency graphs."""
import copy,unittest
from test_epistemic_coevolution import root,freeze as freeze_eco,advance,observations
from test_contradiction_synthesis import cases
from epistemic_invariants import discover,freeze,evaluate

def agreement(prefix):
    return [r for r in cases(prefix) if r["claims"]["CAUSAL"]==r["claims"]["SEMANTIC"]]

def lineage(shared=True,coverage="DECLARED_COMPLETE"):
    graph={"a":["common"] if shared else [],"b":["common"] if shared else [],
           "s":["a","b"],"common":[],"ref0":[],"ref1":[],"new_sensor":[],"new_ref":[]}
    return {"graph":graph,"root_families":{"CAUSAL":["a"],"SEMANTIC":["b"],"SYNTHESIS":["s"]},
            "stage_references":[["ref0"],["ref1"]],"coverage":coverage}

def setup(shared=True,coverage="DECLARED_COMPLETE"):
    r=root();p=freeze_eco(r)
    s=advance(r,p,observations("inv-fresh")+agreement("inv-agreement"))
    d=discover(r,r["sha256"],s,s["sha256"],lineage(shared,coverage))
    q=next(x for x in d["record"]["candidates"] if x["scope"]=={"CAUSAL":"0","SEMANTIC":"0"})
    return r,s,d,q

def probe(name="independent",instrument="new_sensor",reference="new_ref"):
    return {"id":name,"method":"Declared alternate measurement","instrument":[instrument],
            "reference":[reference],"cost":1,"harm":0,"feasibility":"DECLARED_FEASIBLE"}

def plan(r,s,d,q,probes=None):
    return freeze(r,r["sha256"],s,s["sha256"],d,d["sha256"],q["id"],
                  [probe()] if probes is None else probes,budget=1)

def run(r,s,d,t,h=None,quality=None):
    h=agreement("inv-probe") if h is None else h
    quality={x["id"]:"DECLARED_USABLE" for x in h} if quality is None else quality
    return evaluate(r,r["sha256"],s,s["sha256"],d,d["sha256"],t,t["sha256"],
                    "independent",h,quality)["record"]

class InvariantTests(unittest.TestCase):
    def test_stable_across_actual_changed_populations(self):
        r,s,d,q=setup()
        self.assertEqual(d["record"]["distinct_active_populations"],2)
        self.assertEqual(q["expected"],0)
        self.assertEqual({x["stage"] for x in q["observations"]},{0,1})
        self.assertEqual(d["record"]["dependency_audit"]["status"],"SHARED_DECLARED_DEPENDENCY_RISK")

    def test_shared_teacher_inheritance_not_independent(self):
        r,s,d,q=setup(False)
        self.assertEqual(d["record"]["dependency_audit"]["status"],"SHARED_DECLARED_DEPENDENCY_RISK")

    def test_intrinsic_synthesis_dependency_cannot_be_omitted(self):
        r,s,d,q=setup(False);l=lineage(False);l["graph"]["s"]=[]
        a=discover(r,r["sha256"],s,s["sha256"],l)["record"]["dependency_audit"]
        self.assertEqual(a["status"],"SHARED_DECLARED_DEPENDENCY_RISK")
        self.assertTrue(any("a" in x["shared"] for x in a["stages"][0]["pair_overlap"]))

    def test_independent_probe_survives_not_universal(self):
        r,s,d,q=setup();t=plan(r,s,d,q)
        x=run(r,s,d,t)
        self.assertEqual(x["status"],"STABLE_SCOPE_SURVIVES_DECLARED_PROBE")
        self.assertEqual(x["universal_validity"],"NOT_ESTABLISHED")
        self.assertFalse(x["adoption_authorized"])

    def test_single_fresh_counterexample_refutes(self):
        r,s,d,q=setup();t=plan(r,s,d,q);h=agreement("inv-probe")
        h[0]["label"]=1
        x=run(r,s,d,t,h)
        self.assertEqual(x["status"],"STABLE_SCOPE_REFUTED")
        self.assertEqual(x["counterexamples"],[h[0]["id"]])

    def test_shared_probe_dependency_rejected(self):
        r,s,d,q=setup()
        t=plan(r,s,d,q,[probe("shared","common"),probe()])
        self.assertEqual(t["record"]["selected"],"independent")
        self.assertIn("SHARED_DECLARED_DEPENDENCY",t["record"]["probes"][0]["reasons"])

    def test_unknown_lineage_blocks_independence(self):
        r,s,d,q=setup(coverage="UNKNOWN")
        self.assertIsNone(plan(r,s,d,q)["record"]["selected"])

    def test_same_instrument_reference_rejected(self):
        r,s,d,q=setup()
        self.assertIsNone(plan(r,s,d,q,[probe(reference="new_sensor")])["record"]["selected"])

    def test_unknown_readout_not_support(self):
        r,s,d,q=setup();t=plan(r,s,d,q);h=agreement("inv-probe")
        quality={x["id"]:"DECLARED_USABLE" for x in h};quality[h[0]["id"]]="UNKNOWN"
        self.assertEqual(run(r,s,d,t,h,quality)["status"],"INSUFFICIENT_FALSIFICATION_EVIDENCE")

    def test_reuse_and_tamper(self):
        r,s,d,q=setup();t=plan(r,s,d,q)
        with self.assertRaises(ValueError):run(r,s,d,t,agreement("inv-agreement"))
        bad=copy.deepcopy(t);bad["record"]["candidate"]["expected"]=1
        with self.assertRaises(ValueError):run(r,s,d,bad)

    def test_no_evolution_no_stability_claim(self):
        r=root();l=lineage();l["stage_references"]=[["ref0"]]
        d=discover(r,r["sha256"],r,r["sha256"],l)
        self.assertEqual(d["record"]["candidates"],[])

    def test_cycle_rejected(self):
        r,s,d,q=setup();l=lineage();l["graph"]["common"]=["a"]
        with self.assertRaises(ValueError):discover(r,r["sha256"],s,s["sha256"],l)
