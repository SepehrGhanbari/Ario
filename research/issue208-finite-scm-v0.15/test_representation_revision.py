"""Synthetic controls for representation loss vs missing raw observations."""
import copy,json,unittest
from unknown_variable_v29 import SCHEMA
from representation_revision import audit,freeze,propose,evaluate

def data(task="train",reverse=False,raw_collision=False,coverage="COMPLETE"):
    rows=[]
    for i in range(8):
        y=i%2
        first=(y==1)^reverse
        if raw_collision:first=True
        a,b=(0,2) if first else (2,0)
        rows.append({"id":task+str(i),"outcome":y,"known":{"route":"same"},
                     "events":[{"kind":"prepare","start":a,"end":a+1},
                               {"kind":"commit","start":b,"end":b+1}]})
    return {"schema":SCHEMA,"task_id":task,"known_variables":["route"],
            "trace_fields":["kind","start","end"],"trace_coverage":coverage,"episodes":rows}

def question():
    return {"name":"Temporal precedence","rationale":"Old encoding retains presence but loses order",
            "limitations":"Not causal","features":[{"op":"BEFORE","left":"prepare","right":"commit"}]}

def setup():
    a=audit(data());p=freeze(a,a["sha256"],question())
    return a,p

def score(a,p,d):
    return evaluate(a,a["sha256"],p,p["sha256"],d)["record"]

class RepresentationTests(unittest.TestCase):
    def test_old_collision_raw_distinct(self):
        a,p=setup()
        self.assertEqual(a["record"]["status"],"REPRESENTATION_COLLISION")
        self.assertEqual(len(a["record"]["old_collisions"]),1)
        self.assertEqual(a["record"]["raw_collisions"],[])
        self.assertEqual(p["record"]["status"],"ALTERNATE_REPRESENTATION_FROZEN")

    def test_fresh_matched_comparison(self):
        a,p=setup();r=score(a,p,data("holdout"))
        self.assertEqual(r["status"],"REPRESENTATION_ADVANTAGE_ON_DECLARED_HOLDOUT")
        self.assertEqual(r["scores"]["new"]["correct"],8)
        self.assertEqual(r["scores"]["old"]["abstained"],8)
        self.assertFalse(r["adoption_authorized"])

    def test_reversed_outcome_refutes(self):
        a,p=setup();r=score(a,p,data("holdout",reverse=True))
        self.assertEqual(r["status"],"ALTERNATE_REPRESENTATION_REFUTED")
        self.assertEqual(r["scores"]["new"]["wrong"],8)

    def test_raw_collision_not_solved_by_reencoding(self):
        a=audit(data(raw_collision=True))
        self.assertEqual(a["record"]["status"],"RAW_OBSERVATION_COLLISION")
        p=freeze(a,a["sha256"],question())
        self.assertEqual(p["record"]["status"],"PARTIAL_OBSERVATION_LIMIT")
        with self.assertRaises(ValueError):score(a,p,data("holdout"))

    def test_missing_sensor_is_not_observed(self):
        a=audit(data());q=question()
        q["features"][0]["op"]="SAME_RESOURCE"
        p=freeze(a,a["sha256"],q)
        self.assertEqual(p["record"]["status"],"NEW_OBSERVATION_REQUIRED")
        self.assertEqual(p["record"]["missing_fields"],["resource"])
        self.assertIsNone(p["record"]["new_model"])

    def test_incomplete_data_unresolved(self):
        a=audit(data(coverage="UNKNOWN"))
        self.assertEqual(a["record"]["status"],"OBSERVATION_COVERAGE_UNRESOLVED")
        with self.assertRaises(ValueError):freeze(a,a["sha256"],question())

    def test_no_new_information(self):
        a=audit(data());q=question()
        q["features"]=[{"op":"COUNT_EXACT","left":"prepare","threshold":1}]
        self.assertEqual(freeze(a,a["sha256"],q)["record"]["status"],"NO_RESOLVED_COLLISION")

    def test_list_order_not_evidence(self):
        d=data(raw_collision=True)
        for r in d["episodes"][::2]:r["events"].reverse()
        self.assertEqual(audit(d)["record"]["status"],"RAW_OBSERVATION_COLLISION")

    def test_model_receives_no_holdout(self):
        a=audit(data())
        def call(s,o):
            self.assertNotIn("holdout",json.dumps(o));return json.dumps(question())
        p=propose(a,a["sha256"],call,model_label="double")["record"]
        self.assertEqual(p["status"],"ALTERNATE_REPRESENTATION_FROZEN")

    def test_model_invalid_or_abstention(self):
        a=audit(data())
        for raw,status in [('{"abstain":"Insufficient observations"}',"MODEL_ABSTAINED"),
                           ('{"features":[{"op":"execute"}]}',"INVALID_OR_CALL_FAILED")]:
            self.assertEqual(propose(a,a["sha256"],lambda *_:raw,model_label="double")
                             ["record"]["status"],status)

    def test_holdout_reuse_tamper_and_incomplete(self):
        a,p=setup();bad=copy.deepcopy(p);bad["record"]["new_model"]={}
        for d in (data(),data("holdout",coverage="UNKNOWN")):
            with self.assertRaises(ValueError):score(a,p,d)
        with self.assertRaises(ValueError):score(a,bad,data("holdout"))

    def test_one_sided_holdout_cannot_claim_recovery(self):
        a,p=setup();d=data("holdout")
        d["episodes"]=[r for r in d["episodes"] if r["outcome"]==1]
        self.assertEqual(score(a,p,d)["status"],"NO_DEMONSTRATED_ADVANTAGE")
