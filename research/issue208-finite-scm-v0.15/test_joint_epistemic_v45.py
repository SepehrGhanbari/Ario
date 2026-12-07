import unittest
from joint_epistemic_v45 import synthesize,calibrate,evaluate,READOUTS
from reciprocal_perspective_v44 import freeze
from test_reciprocal_perspective_v44 import previous,cases

def parent():
    p=previous()
    return freeze(p,p["sha256"],cases("joint-parent-training"))

def primitives():
    return [
        {"id":"pulse","owner":"ARIO","kind":"PREPARE","interface":"probe-response",
         "description":"Prepare a controlled synthetic test pulse","source_ref":"ario-primitive",
         "cost":1,"harm":0,"availability":"DECLARED_AVAILABLE","share":True},
        {"id":"response","owner":"OTHER","kind":"READ","interface":"probe-response",
         "description":"Read the resulting response rather than the static state","source_ref":"other-primitive",
         "cost":1,"harm":0,"availability":"DECLARED_AVAILABLE","share":True}]

def measurements(proposal_id,prefix,mode="normal"):
    out=[]
    for i in range(16 if mode=="pooled" else 8):
        a,b=(i//4)%2,(i//2)%2
        label=i%2
        reading=label if mode!="reverse" else 1-label
        values={"ARIO_ONLY":str(a),"OTHER_ONLY":str(b),"SHAM":"constant","JOINT":str(reading)}
        if mode=="redundant": values["ARIO_ONLY"]=str(label)
        if mode=="pooled":
            nuisance=i//8
            values["ARIO_ONLY"]=str(nuisance);values["OTHER_ONLY"]=str(nuisance^label)
        out.append({"id":prefix+str(i),"source_ref":prefix+"ref"+str(i),"proposal_id":proposal_id,
                    "context":"both-unknown","old":{"ARIO":str(a),"OTHER":str(b)},"label":label,
                    "readings":values,"quality":dict.fromkeys(READOUTS,"DECLARED_USABLE")})
    return out

class JointTests(unittest.TestCase):
    def plan(self,roster=None,budget=2):
        p=parent()
        return synthesize(p,p["sha256"],cases("joint-prior-evaluation"),
                          primitives() if roster is None else roster,budget=budget)

    def calibration(self,mode="normal"):
        p=self.plan();id=p["record"]["proposals"][0]["id"]
        return calibrate(p,p["sha256"],id,measurements(id,"joint-calibration",mode))

    def run_eval(self,c,mode="normal"):
        return evaluate(c,c["sha256"],measurements(c["record"]["proposal_id"],"joint-fresh",mode))

    def test_new_distinction(self):
        c=self.calibration();r=self.run_eval(c)
        self.assertEqual(r["status"],"JOINT_EPISTEMIC_GAIN_ON_DECLARED_CASES")
        self.assertEqual(r["scores"][-1]["correct"],8)
        self.assertTrue(all(x["abstained"]==8 for x in r["scores"][:-1]))
        self.assertEqual(len(r["old_equivalence_class_witnesses"]),4)
        self.assertFalse(r["action_authorized"])

    def test_shift_refutes(self):
        self.assertEqual(self.run_eval(self.calibration(),"reverse")["status"],"JOINT_PROTOCOL_REFUTED")

    def test_single_tool_already_sufficient(self):
        self.assertEqual(self.run_eval(self.calibration("redundant"),"redundant")["status"],"NO_DEMONSTRATED_JOINT_INVENTION")

    def test_pooled_controls_already_sufficient(self):
        r=self.run_eval(self.calibration("pooled"),"pooled")
        self.assertEqual(r["status"],"NO_DEMONSTRATED_JOINT_INVENTION")
        scores={x["mode"]:x for x in r["scores"]}
        self.assertEqual(scores["ARIO_ONLY"]["abstained"],16)
        self.assertEqual(scores["OTHER_ONLY"]["abstained"],16)
        self.assertEqual(scores["POOLED_CONTROLS"]["correct"],16)

    def test_incomplete_control_blocks(self):
        c=self.calibration();h=measurements(c["record"]["proposal_id"],"joint-fresh")
        h[0]["quality"]["SHAM"]="UNKNOWN"
        self.assertEqual(evaluate(c,c["sha256"],h)["status"],"INCOMPLETE_CONTROL_EVIDENCE")

    def test_budget(self):
        self.assertEqual(self.plan(budget=1)["record"]["status"],"NO_ELIGIBLE_COMPOSITION")

    def test_same_owner_not_joint(self):
        p=primitives();p[1]["owner"]="ARIO"
        self.assertEqual(self.plan(p)["record"]["status"],"NO_ELIGIBLE_COMPOSITION")

    def test_incompatible_interface(self):
        p=primitives();p[1]["interface"]="different"
        self.assertEqual(self.plan(p)["record"]["status"],"NO_ELIGIBLE_COMPOSITION")

    def test_withheld_or_unknown_harm(self):
        for field,value in (("share",False),("harm",None),("availability","UNKNOWN")):
            p=primitives();p[1][field]=value
            self.assertEqual(self.plan(p)["record"]["status"],"NO_ELIGIBLE_COMPOSITION")

    def test_reused_case(self):
        c=self.calibration()
        with self.assertRaises(ValueError):evaluate(c,c["sha256"],measurements(c["record"]["proposal_id"],"joint-calibration"))

    def test_wrong_protocol(self):
        c=self.calibration()
        with self.assertRaises(ValueError):evaluate(c,c["sha256"],measurements("wrong","joint-fresh"))

    def test_wrong_context(self):
        c=self.calibration();h=measurements(c["record"]["proposal_id"],"joint-fresh")
        h[0]["context"]="other"
        with self.assertRaises(ValueError):evaluate(c,c["sha256"],h)

    def test_tamper(self):
        c=self.calibration();c["record"]["proposal_id"]="changed"
        with self.assertRaises(ValueError):self.run_eval(c)




class JointLimitTests(unittest.TestCase):
    def setUp(self):
        t=JointTests();self.p=t.plan();self.ident=self.p["record"]["proposals"][0]["id"]
        self.train=measurements(self.ident,"limits-training")
        self.c=calibrate(self.p,self.p["sha256"],self.ident,self.train)
        self.h=measurements(self.ident,"limits-fresh")
        ns=(*READOUTS,"EXCHANGE","REFERENCE")
        self.lineage={"graph":{n:[] for n in ns},"bindings":{n:[n] for n in ns},"coverage":"DECLARED_COMPLETE"}
    def run_case(self):
        from joint_epistemic_v45 import audit_limits
        return audit_limits(self.p,self.p["sha256"],self.c,self.c["sha256"],self.h,self.lineage)["record"]
    def test_joint_gain_not_truth(self):
        r=self.run_case();self.assertEqual(r["status"],"NO_JOINT_LIMIT_WITNESS_IN_DECLARED_CASES")
        self.assertEqual(r["joint_result"]["scores"][-1]["correct"],8)
        self.assertEqual(r["reference_truth"],"NOT_AUTHENTICATED")
    def test_joint_collision(self):
        self.h[1]["readings"]["JOINT"]=self.h[0]["readings"]["JOINT"]
        r=self.run_case();self.assertEqual(r["status"],"DECLARED_JOINT_REFERENCE_COLLISION")
        self.assertEqual([x["status"] for x in r["rows"][:2]],["JOINT_REFERENCE_COLLISION"]*2)
        self.assertEqual(r["joint_result"]["scores"][-1]["wrong"],1)
    def test_unseen_signature_not_false(self):
        self.h[0]["readings"]["JOINT"]="new"
        r=self.run_case();self.assertEqual(r["rows"][0]["status"],"UNSEEN_JOINT_SIGNATURE")
        self.assertIsNone(r["rows"][0]["predictions"]["JOINT"])
    def test_unusable_not_zero(self):
        self.h[0]["quality"]["JOINT"]="UNKNOWN"
        self.assertEqual(self.run_case()["rows"][0]["status"],"JOINT_READOUT_UNUSABLE")
    def test_calibration_collision(self):
        self.train[1]["readings"]["JOINT"]=self.train[0]["readings"]["JOINT"]
        self.c=calibrate(self.p,self.p["sha256"],self.ident,self.train)
        r=self.run_case();self.assertEqual(r["rows"][0]["status"],"CALIBRATION_COLLISION")
    def test_reference_disagreement(self):
        for x in self.h:x["readings"]["JOINT"]=str(1-int(x["readings"]["JOINT"]))
        r=self.run_case();self.assertEqual(r["joint_result"]["scores"][-1]["wrong"],8)
        self.assertTrue(all(x["status"]=="JOINT_REFERENCE_DISAGREEMENT" for x in r["rows"]))
    def test_reference_overlap(self):
        self.lineage["graph"]["REFERENCE"]=["EXCHANGE"]
        r=self.run_case();self.assertEqual(r["status"],"REFERENCE_DEPENDENCY_REVIEW")
        self.assertIn("EXCHANGE",r["reference_overlap"]["JOINT"])
    def test_shared_standalone_root(self):
        self.lineage["graph"]["ARIO_ONLY"]=["SHAM"];self.lineage["graph"]["OTHER_ONLY"]=["SHAM"]
        r=self.run_case();self.assertIn("SHAM",r["standalone_overlap"])
    def test_unknown_coverage(self):
        self.lineage["coverage"]="UNKNOWN"
        self.assertEqual(self.run_case()["status"],"DECLARED_LINEAGE_COVERAGE_UNRESOLVED")
    def test_cycle_rejected(self):
        self.lineage["graph"]["REFERENCE"]=["JOINT"];self.lineage["graph"]["JOINT"]=["REFERENCE"]
        with self.assertRaises(ValueError):self.run_case()
    def test_resealed_calibration_tamper(self):
        from unknown_variable_v29 import digest
        self.c["record"]["used_refs"]=[];self.c["sha256"]=digest(self.c["record"])
        with self.assertRaises(ValueError):self.run_case()
    def test_no_adoption_or_authority(self):
        r=self.run_case();self.assertFalse(r["adoption_authorized"]);self.assertFalse(r["action_authorized"])
        self.assertEqual(r["independence"],"NOT_AUTHENTICATED")

if __name__=="__main__":unittest.main()
