"""Synthetic transfer; role semantics supplied, no claim of real scientific discovery."""
import json
import unittest
from unknown_variable_v29 import SCHEMA
from concept_proposal_v31 import freeze
from concept_lineage import start
from test_concept_proposal_v31 import proposal
from cross_lineage_abstraction import freeze_kinship,freeze_transfer,evaluate_transfer,propose_alignment

def data(name,events,patterns):
    return {"schema":SCHEMA,"task_id":name,"known_variables":["route"],
            "trace_fields":["kind"],"trace_coverage":"COMPLETE",
            "episodes":[{"id":name+str(i),"known":{"route":"constant"},"outcome":y,
                         "events":[{"kind":k} for k,v in zip(events,b) if v]}
                        for i,(b,y) in enumerate(patterns*2)]}

def history(d):
    p=freeze(d,proposal(),budget=2,permitted_instruments=["debt","pressure"])
    return start(d,p,p["sha256"])

A=[((0,0),0),((1,0),0),((1,1),1)]
B=[((0,0),0),((0,1),0),((1,1),1)]
FULL=[((0,0),0),((1,0),0),((0,1),0),((1,1),1)]
def sources():
    hs=[history(data("network",["queue","permit"],A)),
        history(data("biology",["substrate","catalyst"],B))]
    return hs,[h["sha256"] for h in hs]
def alignment():
    return {"name":"Joint enablement","rationale":"Two hypothetical prerequisite roles",
            "roles":["input","enable"],"bindings":[{"input":"queue","enable":"permit"},
                                                {"input":"substrate","enable":"catalyst"}]}
def kin():
    return freeze_kinship(*sources(),alignment())
def transfer(q):
    return freeze_transfer(q,q["sha256"],"optics",{"input":"beam","enable":"gate"})
def target(patterns=FULL):
    return data("optics",["beam","gate"],patterns)
def score(q,t,d):
    return evaluate_transfer(q,q["sha256"],t,t["sha256"],d)["record"]

class CrossLineageTests(unittest.TestCase):
    def test_shared_structure_and_blind_transfer(self):
        q=kin();r=q["record"]
        self.assertEqual(r["status"],"SHARED_RULE_FROZEN")
        self.assertEqual(r["parent_rules"],[[[None,1]],[[1,None]]])
        self.assertEqual(r["shared_rules"],[[1,1]])
        t=transfer(q)
        self.assertNotIn("outcome",json.dumps(t))
        e=score(q,t,target())
        self.assertEqual(e["status"],"JOINT_TRANSFER_BEATS_BOTH_PARENT_BASELINES")
        self.assertEqual(e["errors"],{"shared":0,"parent_a":2,"parent_b":2})
        self.assertEqual(e["both_parents_wrong_same_case"],[])
        self.assertFalse(e["action_authorized"])

    def test_counterexample(self):
        q=kin();t=transfer(q)
        e=score(q,t,target([*FULL[:-1],((1,1),0)]))
        self.assertEqual(e["status"],"SHARED_RULE_REFUTED")

    def test_partial_grid_not_superiority(self):
        q=kin()
        self.assertEqual(score(q,transfer(q),target(A))["status"],"INCOMPLETE_TARGET_GRID")

    def test_false_alignment_no_novelty(self):
        a=alignment();a["bindings"][1]={"input":"catalyst","enable":"substrate"}
        q=freeze_kinship(*sources(),a)
        self.assertEqual(q["record"]["status"],"NO_NEW_SHARED_STRUCTURE")

    def test_conflicting_training_rules(self):
        hs,ds=sources()
        hs[1]=history(data("biology",["substrate","catalyst"],
                           [((0,0),1),((0,1),0),((1,1),0)]))
        ds[1]=hs[1]["sha256"]
        self.assertEqual(freeze_kinship(hs,ds,alignment())["record"]["status"],"NO_SHARED_RULE")

    def test_wrong_or_duplicate_role_rejected(self):
        a=alignment();a["bindings"][0]["input"]="permit"
        with self.assertRaises(ValueError): freeze_kinship(*sources(),a)
        a=alignment();a["bindings"][0]["input"]="invented"
        with self.assertRaises(ValueError): freeze_kinship(*sources(),a)

    def test_source_reuse_rejected(self):
        hs,ds=sources()
        with self.assertRaises(ValueError): freeze_kinship([hs[0],hs[0]],[ds[0],ds[0]],alignment())
        q=kin()
        with self.assertRaises(ValueError):
            freeze_transfer(q,q["sha256"],"network",{"input":"queue","enable":"permit"})
        d=target();d["episodes"][0]["id"]="network0"
        with self.assertRaises(ValueError): score(q,transfer(q),d)

    def test_incomplete_trace_rejected(self):
        q=kin();d=target();d["trace_coverage"]="UNKNOWN"
        with self.assertRaises(ValueError): score(q,transfer(q),d)

    def test_tampered_transfer_rejected(self):
        q=kin();t=transfer(q);t["record"]["grid"][0]["predictions"]=[1,1,1]
        with self.assertRaises(ValueError): score(q,t,target())

    def test_model_alignment_receives_sources_not_target(self):
        def call(system,context):
            self.assertEqual(len(context["histories"]),2)
            self.assertNotIn("optics",json.dumps(context))
            return json.dumps(alignment())
        r=propose_alignment(*sources(),call,model_label="scripted-double")["record"]
        self.assertEqual(r["status"],"SHARED_RULE_FROZEN")
        self.assertIn("raw_response",r)

    def test_abstention_and_invalid_model_retained(self):
        for raw,status in [('{"abstain":"Unclear semantics"}',"MODEL_ABSTAINED"),
                           ('{}',"ALIGNMENT_INVALID_OR_CALL_FAILED")]:
            r=propose_alignment(*sources(),lambda *_:raw,model_label="double")["record"]
            self.assertEqual(r["status"],status)
            self.assertEqual(r["raw_response"],raw)
