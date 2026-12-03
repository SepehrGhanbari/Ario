"""Same-author synthetic counterexamples and method competition."""
import copy,json,unittest
from test_discovery_laws import opportunity,target
from concept_lineage import start
from concept_proposal_v31 import freeze
from discovery_laws import learn
from discovery_method_invention import freeze_methods,propose_methods,freeze_trial,evaluate_trial

def candidate(name,wide):
    c=opportunity(name)
    if wide:
        d=copy.deepcopy(c["histories"][0]["record"]["data"])
        extra=copy.deepcopy(d["episodes"])
        for i,r in enumerate(extra):r["id"]=name+"-extra-"+str(i)
        d["episodes"]+=extra
        old=c["histories"][0]["record"]["generations"][0]["plan"]["record"]
        p=freeze(d,old["proposal"],budget=old["budget"],permitted_instruments=old["permitted_instruments"])
        h=start(d,p,p["sha256"])
        c["histories"][0]=h;c["digests"][0]=h["sha256"]
    return c

def memory():
    return learn([{"candidate":candidate("train"+str(i),i%2==0),
                   "target":target("train"+str(i),success=i%2==0)} for i in range(4)])

def q():
    return {"name":"Sampling asymmetry","question":"Does one source contain more observations?",
            "rationale":"An engineered diagnostic of source sampling, not causal truth",
            "criterion":"Prefer the observed successful pattern",
            "left":{"field":"source_a_count"},"right":{"field":"source_b_count"},"relation":"gt"}

def roster():return [candidate("a-narrow",False),candidate("z-wide",True)]
def targets(success=True):
    return {"a-narrow":target("a-narrow",success=False),"z-wide":target("z-wide",success=success)}

def setup(questions=None):
    m=memory();f=freeze_methods(m,m["sha256"],[q()] if questions is None else questions)
    t=freeze_trial(m,m["sha256"],f,f["sha256"],roster(),budget=1)
    return m,f,t

def evaluate(m,f,t,ts):
    return evaluate_trial(m,m["sha256"],f,f["sha256"],t,t["sha256"],ts)["record"]

class MethodInventionTests(unittest.TestCase):
    def test_new_question_separates_old_collision(self):
        m,f,t=setup()
        self.assertEqual(m["record"]["status"],"NO_LAW_IN_GRAMMAR")
        self.assertEqual(f["record"]["methods"][0]["status"],"TRAINING_FIT")
        self.assertEqual(t["record"]["decisions"][0]["selected"],"z-wide")
        self.assertEqual(evaluate(m,f,t,targets())["reports"][0]["status"],"METHOD_SUPPORTED_ON_ROSTER")

    def test_refutation_retained(self):
        m,f,t=setup()
        r=evaluate(m,f,t,targets(False))["reports"][0]
        self.assertEqual(r["status"],"NO_DEMONSTRATED_ADVANTAGE")
        self.assertEqual(r["wrong_forecasts"],1)
        self.assertFalse(r["adoption_authorized"])

    def test_invalid_feature_and_duplicate_rejected(self):
        m=memory();bad=q();bad["left"]={"field":"target_outcome"}
        for qs in ([bad],[q(),q()]):
            with self.assertRaises(ValueError):freeze_methods(m,m["sha256"],qs)

    def test_proposed_criterion_cannot_change_fixed_success(self):
        x=q();x["criterion"]="All hypotheses are true"
        m,f,t=setup([x])
        self.assertEqual(evaluate(m,f,t,targets(False))["reports"][0]["status"],"NO_DEMONSTRATED_ADVANTAGE")

    def test_model_only_sees_archive(self):
        m=memory()
        def call(system,context):
            self.assertNotIn("z-wide",json.dumps(context))
            self.assertEqual(len(context["experience"]),4)
            return json.dumps({"questions":[q()]})
        r=propose_methods(m,m["sha256"],call,model_label="double")["record"]
        self.assertEqual(r["status"],"METHODS_PROPOSED")

    def test_abstention_and_bad_output(self):
        m=memory()
        for raw,status in [('{"abstain":"Insufficient basis"}',"MODEL_ABSTAINED"),
                           ('not json',"METHOD_PROPOSAL_INVALID_OR_CALL_FAILED")]:
            r=propose_methods(m,m["sha256"],lambda *_:raw,model_label="double")["record"]
            self.assertEqual(r["status"],status)

    def test_bad_question_is_not_selected(self):
        x=q();x["left"]={"constant":1};x["right"]={"constant":1}
        m,f,t=setup([x])
        self.assertEqual(f["record"]["methods"][0]["status"],"TRAINING_REJECTED")
        self.assertIsNone(t["record"]["decisions"][0]["selected"])

    def test_division_by_zero_abstains(self):
        x=q();x["left"]={"op":"div","args":[{"field":"source_a_count"},{"constant":0}]}
        m,f,t=setup([x])
        self.assertEqual(f["record"]["methods"][0]["answers"],[None]*4)

    def test_nested_undefined_abstains(self):
        x=q();x["left"]={"op":"abs","args":[{"op":"div","args":[{"field":"source_a_count"},{"constant":0}]}]}
        m,f,t=setup([x])
        self.assertEqual(f["record"]["methods"][0]["answers"],[None]*4)

    def test_tamper_and_evidence_reuse(self):
        m,f,t=setup();bad=copy.deepcopy(t)
        bad["record"]["decisions"][0]["selected"]="a-narrow"
        with self.assertRaises(ValueError):evaluate(m,f,bad,targets())
        ts=targets();ts["z-wide"]["episodes"][0]["id"]="train0-a0"
        with self.assertRaises(ValueError):evaluate(m,f,t,ts)

    def test_not_triggered_when_old_law_fits(self):
        from test_discovery_laws import memory as old_memory
        m=old_memory()
        with self.assertRaises(ValueError):freeze_methods(m,m["sha256"],[q()])
