import unittest
from copy import deepcopy
from test_capability_invention_v42 import inputs,obs
from capability_invention_v42 import synthesize,qualify
from opportunity_closure_v43 import discover,evaluate
from predictive_revision import digest

def source(tag,interface):
    p,n,k=inputs()
    for x in k:
        x["id"]+=tag;x["source_ref"]+=tag;x["interface"]=interface
    m=synthesize(p,n,k);q=qualify(m,m["sha256"],m["record"]["selected_id"],obs(m))
    return {"model":m,"qualification":q,"token":"headroom:"+interface,"deployment_ref":"synthetic:deployment:"+tag}
def recipe(id,domain,req,out,cost=1):
    return {"id":id,"domain":domain,"requires":req,"produces":out,"cost":cost,"source_ref":"synthetic:recipe:"+id}
def fixture():
    return [source("a","stream"),source("b","buffer")],{},[
        recipe("sample","measurement",{"headroom:stream":1},{"sample":1}),
        recipe("retain","archiving",{"headroom:buffer":1},{"retained":1}),
        recipe("compare","scientific audit",{"sample":1,"retained":1},{"comparison":1}),
        recipe("replicate","research",{"comparison":1},{"replication":1})]
def run(s=None,i=None,r=None,budget=4):
    a,b,c=fixture()
    return discover(a if s is None else s,b if i is None else i,c if r is None else r,budget=budget,independence_ref="synthetic:distinct stocks")
def find(m,name):return next(x for x in m["record"]["opportunities"] if x["output"]==name)
def observations(m,op):
    recipes={x["id"]:x for x in m["record"]["recipes"]}
    return {"opportunity_id":op["id"],"model_sha256":m["sha256"],"steps":[{"recipe_id":i,"produced":recipes[i]["produces"],"cost":recipes[i]["cost"]} for i in op["trace"]],
            "original_service_preserved":True,"independence_preserved":True,"source_ref":"synthetic:independent-trace"}
class OpportunityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m=run()
    def test_discovery_without_target_list(self):
        r=self.m["record"];self.assertEqual({x["output"] for x in r["opportunities"]},{"sample","retained","comparison","replication"})
        self.assertEqual(r["baseline"]["outputs"],{})
        self.assertEqual(find(self.m,"replication")["cost"],4)
    def test_composition_and_transfer(self):
        x=find(self.m,"replication")
        self.assertTrue(x["joint_invention_gain"])
        self.assertEqual(len(x["indispensable_sources"]),2)
        self.assertIn("scientific audit",x["new_domains"])
        self.assertEqual(len(x["trace"]),4)
    def test_single_source_cannot_replicate(self):
        s,_,_=fixture();r=run(s=s[:1])["record"]
        self.assertEqual({x["output"] for x in r["opportunities"]},{"sample"})
    def test_old_application_not_claimed_as_new(self):
        r=run(i={"sample":1})["record"]
        self.assertEqual(next(x for x in r["opportunities"] if x["output"]=="sample")["before_units"],1)
    def test_consumption_prevents_double_spending(self):
        s,i,r=fixture();r.append(recipe("second","other",{"headroom:stream":1},{"other":1}))
        r.append(recipe("impossible","other",{"sample":1,"other":1},{"impossible":1}))
        self.assertNotIn("impossible",run(s,i,r,budget=10)["record"]["expanded"]["outputs"])
    def test_budget_limits_recursive_discovery(self):
        self.assertNotIn("replication",run(budget=3)["record"]["expanded"]["outputs"])
    def test_empty_knowledge(self):
        self.assertEqual(run(r=[])["record"]["status"],"NO_GAIN_IN_DECLARED_GRAMMAR")
    def test_cannot_mint_headroom_or_duplicate_source(self):
        s,i,r=fixture();r[0]["produces"]={"headroom:stream":2}
        with self.assertRaises(ValueError):run(s,i,r)
        with self.assertRaises(ValueError):run(s=[s[0],s[0]])
        with self.assertRaises(ValueError):run(i={"headroom:stream":1})
    def test_interface_mismatch(self):
        s,i,r=fixture();s[0]["token"]="headroom:invented"
        with self.assertRaises(ValueError):run(s,i,r)
    def test_failed_qualification_rejected(self):
        s,i,r=fixture();m=s[0]["model"]
        s[0]["qualification"]=qualify(m,m["sha256"],m["record"]["selected_id"],obs(m,independent=False))
        with self.assertRaises(ValueError):run(s,i,r)
    def test_frozen_trace_support_and_falsification(self):
        m=self.m;op=find(m,"replication");o=observations(m,op)
        self.assertEqual(evaluate(m,m["sha256"],op["id"],o)["record"]["status"],"DECLARED_TRACE_MATCHES_OPPORTUNITY")
        for key in ("original_service_preserved","independence_preserved"):
            z=deepcopy(o);z[key]=False
            self.assertEqual(evaluate(m,m["sha256"],op["id"],z)["record"]["status"],"DECLARED_TRACE_FALSIFIES_OPPORTUNITY")
        z=deepcopy(o);z["steps"][0]["produced"]={}
        self.assertEqual(evaluate(m,m["sha256"],op["id"],z)["record"]["failure"],"CONTRACT_OUTPUT_MISMATCH")
    def test_forged_record_and_trace_binding(self):
        m=self.m;op=find(m,"replication");o=observations(m,op)
        bad=deepcopy(m);bad["record"]["status"]="VERIFIED";bad["sha256"]=digest(bad["record"])
        with self.assertRaises(ValueError):evaluate(bad,bad["sha256"],op["id"],o)
        o["model_sha256"]="0"*64
        with self.assertRaises(ValueError):evaluate(m,m["sha256"],op["id"],o)
    def test_deterministic(self):
        self.assertEqual(self.m,run())
        self.assertFalse(self.m["record"]["action_authorized"])
if __name__=="__main__":unittest.main()
