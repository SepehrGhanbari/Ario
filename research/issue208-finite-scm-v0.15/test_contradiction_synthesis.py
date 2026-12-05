"""Synthetic controls: scope selection, agreement preservation, and falsification."""
import copy,json,unittest
from itertools import product
from test_plural_frames_v43 import parent
from plural_frames_v43 import VIEWS,freeze as freeze_frames
from contradiction_synthesis import diagnose,freeze,evaluate,propose

def cases(prefix,shift=False):
    out=[]
    for repeat in range(2):
        for x,y,z in product((0,1),repeat=3):
            # Both parents are correct in their own contexts; neither globally.
            label=(x if z==0 else y)
            if shift and x!=y:label=1-label
            i=len(out)
            out.append({"id":prefix+str(i),"source_ref":prefix+"ref"+str(i),
                        "views":{"CAUSAL":str(x),"SEMANTIC":str(y),"STRUCTURAL":str(z),"TEMPORAL":"constant"},
                        "claims":{"CAUSAL":x,"SEMANTIC":y,"STRUCTURAL":None,"TEMPORAL":None},
                        "label":label})
    return out

def setup():
    p=parent()
    f=freeze_frames(p,p["sha256"],cases("cs-train"),query="Declared common binary query",
                    definitions={v:"Synthetic "+v for v in VIEWS})
    d=diagnose(p,p["sha256"],f,f["sha256"],cases("cs-diag"))
    q=next(x for x in d["record"]["questions"] if x["parents"]==["CAUSAL","SEMANTIC"]
           and x["context_view"]=="STRUCTURAL")
    return p,f,d,q

def plan(p,f,d,q,**kw):
    return freeze(p,p["sha256"],f,f["sha256"],d,d["sha256"],q["id"],
                  **dict({"cost":1,"budget":1,"harm":0,"feasibility":"DECLARED_FEASIBLE"},**kw))

def run(p,f,d,t,h):
    return evaluate(p,p["sha256"],f,f["sha256"],d,d["sha256"],t,t["sha256"],h)["record"]

class ContradictionTests(unittest.TestCase):
    def test_synthesis_preserves_both_scopes(self):
        p,f,d,q=setup();t=plan(p,f,d,q)
        r=run(p,f,d,t,cases("cs-fresh"))
        self.assertEqual(r["status"],"CONDITIONAL_RECONCILIATION_SUPPORTED")
        self.assertEqual(r["scores"]["SYNTHESIS"]["correct"],16)
        self.assertEqual(r["scores"]["PARENT_A"]["correct"],12)
        self.assertEqual(r["scores"]["PARENT_B"]["correct"],12)
        self.assertEqual(len(r["preserved_agreements"]),8)
        self.assertFalse(r["strict_advantage_over_pooled_v43"])
        self.assertFalse(r["adoption_authorized"])

    def test_both_parent_witnesses(self):
        p,f,d,q=setup()
        r=run(p,f,d,plan(p,f,d,q),cases("cs-fresh"))
        self.assertEqual({k:len(v) for k,v in r["scope_witnesses"].items()},{"CAUSAL":4,"SEMANTIC":4})

    def test_new_law_refuted(self):
        p,f,d,q=setup()
        r=run(p,f,d,plan(p,f,d,q),cases("cs-fresh",True))
        self.assertEqual(r["status"],"SYNTHESIS_REFUTED")
        self.assertEqual(len(r["counterexamples"]),8)

    def test_missing_context_abstains(self):
        p,f,d,q=setup();h=cases("cs-fresh")
        for x in h:x["views"]["STRUCTURAL"]=None
        r=run(p,f,d,plan(p,f,d,q),h)
        self.assertEqual(r["status"],"NO_DEMONSTRATED_RECONCILIATION")
        self.assertEqual(r["scores"]["SYNTHESIS"]["abstained"],8)

    def test_one_scope_not_enough(self):
        p,f,d,q=setup()
        h=[x for x in cases("cs-fresh") if x["views"]["STRUCTURAL"]=="0"]
        self.assertEqual(run(p,f,d,plan(p,f,d,q),h)["status"],"NO_DEMONSTRATED_RECONCILIATION")

    def test_agreement_can_be_wrong(self):
        p,f,d,q=setup();h=cases("cs-fresh");h[0]["label"]=1
        self.assertEqual(run(p,f,d,plan(p,f,d,q),h)["status"],"SYNTHESIS_REFUTED")

    def test_no_resolving_scope(self):
        p=parent();h=cases("cs-train")
        for x in h:x["views"]["STRUCTURAL"]="constant"
        f=freeze_frames(p,p["sha256"],h,query="Declared",definitions={v:v for v in VIEWS})
        d=diagnose(p,p["sha256"],f,f["sha256"],cases("cs-diag"))
        self.assertEqual(d["record"]["status"],"UNRESOLVED_NEED_ALTERNATE_OBSERVATION_OR_EXPLANATION")

    def test_evidence_reuse_and_tamper(self):
        p,f,d,q=setup();t=plan(p,f,d,q)
        for h in (cases("cs-train"),cases("cs-diag")):
            with self.assertRaises(ValueError):run(p,f,d,t,h)
        bad=copy.deepcopy(t);bad["record"]["question"]["selector"]={}
        with self.assertRaises(ValueError):run(p,f,d,bad,cases("cs-fresh"))

    def test_unknown_harm_blocks(self):
        p,f,d,q=setup();t=plan(p,f,d,q,harm=None)
        with self.assertRaises(ValueError):run(p,f,d,t,cases("cs-fresh"))

    def test_model_receives_conflicts_not_holdout(self):
        p,f,d,q=setup()
        def call(s,c):
            self.assertTrue(c["conflicts"])
            self.assertNotIn("cs-fresh",json.dumps(c))
            return json.dumps({"question_id":q["id"],"explanation":"Context-dependent validity",
                                "falsifier":"Reversed scope","missing_measurement":"Independent context sensor"})
        self.assertEqual(propose(d,d["sha256"],call,model_label="double")["record"]["status"],
                         "MODEL_SCOPE_EXPLANATION_PROPOSED")

    def test_model_abstention_invalid(self):
        p,f,d,q=setup()
        for raw,status in [('{"abstain":"Insufficient evidence"}',"MODEL_ABSTAINED"),
                           ('{}',"INVALID_OR_CALL_FAILED")]:
            self.assertEqual(propose(d,d["sha256"],lambda *_:raw,model_label="double")
                             ["record"]["status"],status)
