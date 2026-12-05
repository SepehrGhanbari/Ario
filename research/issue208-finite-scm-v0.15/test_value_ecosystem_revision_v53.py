import unittest
from copy import deepcopy
from itertools import product
from test_value_relations_v51 import initial
from value_ecosystem_v52 import prepare,STATES
from value_ecosystem_revision_v53 import freeze,evaluate,review
from test_shared_principles_v37 import hist
from predictive_revision import digest
ROLES=["freedom","knowledge","growth"]
REGIME="declared-interaction"
def step(a,b):
    f,k,g=b
    return (g if a[0]^a[1] else 1-g,f,k)
def make(tag,prior_knowledge):
    rows=[]
    for i,(a,b) in enumerate(product([s for s in STATES if s[1]==prior_knowledge],STATES)):
        eid=tag+str(i)
        rows.append({"id":eid,"source_ref":eid+":next","history_ref":eid+":history","regime":REGIME,
                     "previous":list(a),"state":list(b),"next_state":list(step(a,b)),
                     "mode":"synthetic_pair_clamp","alignment":"DECLARED_CONSECUTIVE_PAIR"})
    return rows
def fixture():
    ms,_,p=initial(budget=0);tr=make("train",0)
    oldrows=[{k:e[k] for k in ("id","source_ref","regime","state","next_state","mode")} for e in tr]
    # v0.52 only knows the current state, not the pair intervention.
    for e in oldrows:e["mode"]="synthetic_clamp"
    old=prepare(ms,p,p["sha256"],ROLES,[REGIME],oldrows,allowed=[],budget=0)
    ann=[{"episode_id":e["id"],"previous":e["previous"],"history_ref":e["history_ref"],"alignment":e["alignment"]} for e in tr]
    plan=freeze(ms,p,p["sha256"],old,old["sha256"],REGIME,ann)
    return ms,p,old,plan,make("fresh",1)
class RevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ms,cls.p,cls.old,cls.plan,cls.es=fixture()
        cls.result=cls.eval(cls.es)
    @classmethod
    def eval(cls,es):
        return evaluate(cls.ms,cls.p,cls.p["sha256"],cls.old,cls.old["sha256"],cls.plan,cls.plan["sha256"],es)
    def test_collision_triggers_revision(self):
        r=self.plan["record"]
        self.assertEqual(len(r["parent_collisions"]),8)
        self.assertEqual({(x["feature"]["op"],tuple(x["feature"]["roles"])) for x in r["candidates"]},
                         {("LAG_BIT",("freedom",)),("LAG_XOR",("freedom","knowledge")),("CHANGE",("freedom",))})
        self.assertTrue(r["questions"])
    def test_fresh_combinations_discriminate(self):
        r=self.result["record"];self.assertEqual(r["baseline"]["abstained"],32)
        self.assertEqual(len(r["survivors"]),1)
        win=next(x for x in r["results"] if x["id"] in r["survivors"])
        self.assertEqual(win["feature"],{"op":"LAG_XOR","roles":["freedom","knowledge"]})
        self.assertEqual(win["score"]["correct"],32)
        self.assertEqual(win["novel_pair_cells"],16)
    def test_endogenous_switches_and_closed_graph(self):
        w=next(x for x in self.result["record"]["results"] if x["dynamics"])["dynamics"]
        self.assertEqual(w["states"],64)
        self.assertGreater(w["mode_switch_edges"],0)
        self.assertEqual(sum(x["basin_size"] for x in w["attractors"]),64)
    def test_reversed_evidence_rejects_original_candidate(self):
        es=deepcopy(self.es)
        for e in es:e["next_state"][0]^=1
        z=self.eval(es)["record"];cid=self.result["record"]["survivors"][0]
        self.assertEqual(next(x for x in z["results"] if x["id"]==cid)["status"],"COUNTEREXAMPLE")
    def test_no_novel_combinations_no_support(self):
        z=self.eval(make("repeated-context",0))["record"];self.assertFalse(z["survivors"])
    def test_missing_cell_no_support(self):
        es=[e for e in self.es if e["state"]!=[0,0,0]]
        self.assertFalse(self.eval(es)["record"]["survivors"])
    def test_reused_evidence_rejected(self):
        e=deepcopy(self.es);e[0]["id"]=self.plan["record"]["used_ids"][0]
        with self.assertRaises(ValueError):self.eval(e)
    def test_history_alignment_required(self):
        ann=deepcopy(self.plan["record"]["annotations"]);ann.pop()
        with self.assertRaises(ValueError):freeze(self.ms,self.p,self.p["sha256"],self.old,self.old["sha256"],REGIME,ann)
    def test_tamper_and_no_authority(self):
        bad=deepcopy(self.plan);bad["record"]["status"]="VERIFIED";bad["sha256"]=digest(bad["record"])
        with self.assertRaises(ValueError):evaluate(self.ms,self.p,self.p["sha256"],self.old,self.old["sha256"],bad,bad["sha256"],self.es)
        self.assertFalse(self.result["record"]["operational_values_modified"])
    def test_review_preserves_dissent(self):
        cid=self.result["record"]["survivors"][0];ps=["A","B"]
        prop={"plan_sha256":self.plan["sha256"],"result_sha256":self.result["sha256"],"candidate_id":cid,
              "meaning":"REVIEW_TEMPORAL_RESEARCH_REPRESENTATION_ONLY"}
        def call(states,missing=[]):
            hs={p:hist(p,"ecosystem-revision:"+cid,digest(prop),s,"review:"+p) for p,s in zip(ps,states)}
            return review(self.ms,self.p,self.p["sha256"],self.old,self.old["sha256"],self.plan,self.plan["sha256"],self.result,self.result["sha256"],cid,ps,hs,unrepresented=missing)["record"]
        self.assertEqual(call(["endorsed","endorsed"])["status"],"DECLARED_RESEARCH_ENDORSEMENT")
        self.assertEqual(call(["endorsed","not_endorsed"])["status"],"DISSENT_RETAINED")
        self.assertEqual(call(["endorsed","endorsed"],["C"])["status"],"UNRESOLVED")
    def test_deterministic(self):
        self.assertEqual(self.result,self.eval(self.es))
if __name__=="__main__":unittest.main()
