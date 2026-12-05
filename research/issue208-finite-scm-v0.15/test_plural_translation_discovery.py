"""Synthetic conditional translation tests built on the existing v0.43 fixtures."""
import copy
import unittest
from test_plural_frames_v43 import parent,rows
from plural_frames_v43 import VIEWS,freeze as freeze_frames
from plural_translation_discovery import derive,freeze,evaluate

def correlated(prefix):
    r=rows(prefix)
    for x in r:
        x["views"]["TEMPORAL"]=x["views"]["STRUCTURAL"]
    return r

def setup():
    p=parent()
    f=freeze_frames(p,p["sha256"],correlated("td-train"),query="Same declared query",
                    definitions={v:"Synthetic "+v for v in VIEWS})
    h=correlated("td-diagnostic")
    h[0]["claims"].update({"CAUSAL":0,"TEMPORAL":1})
    a=derive(p,p["sha256"],f,f["sha256"],h)
    q=next(x for x in a["record"]["questions"] if
           (x["from"],x["to"],x["context_view"],x["source"],x["context"])==
           ("CAUSAL","TEMPORAL","STRUCTURAL","0","0"))
    return p,f,a,q

def plan(p,f,a,q,**kw):
    return freeze(p,p["sha256"],f,f["sha256"],a,a["sha256"],question_id=q["id"],
                 **dict({"cost":1,"budget":1,"harm":0,"feasibility":"DECLARED_FEASIBLE"},**kw))

def run(p,f,a,t,h):
    return evaluate(p,p["sha256"],f,f["sha256"],a,a["sha256"],t,t["sha256"],h)["record"]

class TranslationDiscoveryTests(unittest.TestCase):
    def test_new_question_and_old_conflict_preserved(self):
        p,f,a,q=setup()
        self.assertEqual(q["direct_targets"],["0","1"])
        self.assertEqual(q["contextual_targets"],["0"])
        self.assertEqual(a["record"]["prior_evaluation"]["conflicts"][0]["claims"],
                         {"CAUSAL":0,"TEMPORAL":1})
        self.assertFalse(a["record"]["action_authorized"])

    def test_fresh_context_narrows_translation(self):
        p,f,a,q=setup();t=plan(p,f,a,q)
        r=run(p,f,a,t,correlated("td-fresh"))
        self.assertEqual(r["status"],"NARROWER_TRANSLATION_COMPATIBLE_ON_DECLARED_CASES")
        self.assertEqual(r["complete_count"],8)
        self.assertEqual((r["direct_set_size"],r["contextual_set_size"]),(2,1))
        self.assertFalse(r["adoption_authorized"])

    def test_contextual_counterexample(self):
        p,f,a,q=setup();t=plan(p,f,a,q)
        h=correlated("td-fresh");h[0]["views"]["TEMPORAL"]="1"
        r=run(p,f,a,t,h)
        self.assertEqual(r["status"],"CONTEXTUAL_TRANSLATION_REFUTED")
        self.assertEqual(r["direct_wrong"],0)

    def test_both_predictions_can_fail(self):
        p,f,a,q=setup();t=plan(p,f,a,q)
        h=correlated("td-fresh");h[0]["views"]["TEMPORAL"]="new"
        self.assertEqual(run(p,f,a,t,h)["status"],"BOTH_TRANSLATIONS_REFUTED")

    def test_missing_not_evidence(self):
        p,f,a,q=setup();t=plan(p,f,a,q)
        h=correlated("td-fresh");h[0]["views"]["TEMPORAL"]=None
        self.assertEqual(run(p,f,a,t,h)["status"],"INSUFFICIENT_MATCHED_OBSERVATIONS")

    def test_no_contextual_gain_no_question(self):
        p=parent()
        f=freeze_frames(p,p["sha256"],rows("td-train"),query="Declared",
                        definitions={v:v for v in VIEWS})
        self.assertEqual(derive(p,p["sha256"],f,f["sha256"],rows("td-diagnostic"))
                         ["record"]["questions"],[])

    def test_ineligible_budget_harm_or_feasibility(self):
        p,f,a,q=setup()
        for kw in ({"budget":0},{"harm":None},{"feasibility":"UNKNOWN"}):
            t=plan(p,f,a,q,**kw)
            self.assertEqual(t["record"]["status"],"QUESTION_NOT_ELIGIBLE")
            with self.assertRaises(ValueError):run(p,f,a,t,correlated("td-fresh"))

    def test_id_and_reference_reuse(self):
        p,f,a,q=setup();t=plan(p,f,a,q)
        for k,v in (("id","td-diagnostic0"),("source_ref","td-trainref0")):
            h=correlated("td-fresh");h[0][k]=v
            with self.assertRaises(ValueError):run(p,f,a,t,h)

    def test_tamper_rejected(self):
        p,f,a,q=setup();t=plan(p,f,a,q)
        bad=copy.deepcopy(t);bad["record"]["question"]["contextual_targets"]=["1"]
        with self.assertRaises(ValueError):run(p,f,a,bad,correlated("td-fresh"))

    def test_no_matching_context_not_success(self):
        p,f,a,q=setup();t=plan(p,f,a,q)
        h=correlated("td-fresh")
        for x in h:x["views"]["CAUSAL"]="1"
        self.assertEqual(run(p,f,a,t,h)["status"],"INSUFFICIENT_MATCHED_OBSERVATIONS")
