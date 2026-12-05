import unittest
from copy import deepcopy
from test_opportunity_value_v47 import scenarios,PARTIES,interval
from test_opportunity_closure_v43 import run,find
from opportunity_value_v47 import assess,AXES
from test_shared_principles_v37 import hist
from predictive_revision import digest
from unknown_value_dimensions_v50 import prepare,replicate,review,proposition

def fixture():
    m=run();s=scenarios(m)
    for o in s[0]["options"].values():o["effects"]={p:{a:interval(0) for a in AXES} for p in PARTIES}
    return m,assess(m,m["sha256"],PARTIES,s,unrepresented=[])

def episodes(m,a,tag,shift=False,reverse=False,parties=PARTIES):
    out=[]
    for p in parties:
        for i in range(8):
            v=i%2==0
            ev=([{"kind":"return_to_contribution"}] if v else [])+([{"kind":"display_badge"}] if (not v if shift else v) else [])
            eid=tag+":"+p+":"+str(i)
            e={"id":eid,"option_id":find(m,"sample" if i//2%2==0 else "retained")["id"],"party":p,
                "context":"matched-experience","events":ev,"trace_ref":eid+":trace","coverage":"COMPLETE","history":None}
            state="endorsed" if (not v if reverse else v) else "not_endorsed"
            e["history"]=hist(p,"value-experience:"+eid,digest(proposition(a["sha256"],e)),state,eid+":declaration")
            out.append(e)
    return out

class UnknownValueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m,cls.a=fixture();cls.train=episodes(cls.m,cls.a,"train");cls.fresh=episodes(cls.m,cls.a,"fresh",shift=True)
        cls.p=cls.prep(cls.train);cls.z=cls.rep(cls.fresh)
    @classmethod
    def prep(cls,es):return prepare(cls.m,cls.m["sha256"],cls.a,cls.a["sha256"],es)
    @classmethod
    def rep(cls,es):return replicate(cls.m,cls.m["sha256"],cls.a,cls.a["sha256"],cls.p,cls.p["sha256"],es)
    def ids(self):return {x["predicate"]["id"]:x["id"] for x in self.p["record"]["candidates"]}
    def statuses(self,z):return {x["candidate_id"]:x["status"] for x in z["record"]["results"]}
    def test_residual_and_rivals(self):
        self.assertEqual(len(self.p["record"]["residual_strata"]),2)
        self.assertEqual(set(self.ids()),{"EVENT_PRESENT:return_to_contribution","EVENT_PRESENT:display_badge"})
    def test_holdout_breaks_proxy(self):
        ids=self.ids();st=self.statuses(self.z)
        self.assertEqual(st[ids["EVENT_PRESENT:return_to_contribution"]],"REPLICATED_IN_TESTED_SCOPE")
        self.assertEqual(st[ids["EVENT_PRESENT:display_badge"]],"COUNTEREXAMPLE")
    def test_reversal(self):
        z=self.rep(episodes(self.m,self.a,"reverse",shift=True,reverse=True))
        self.assertEqual(self.statuses(z)[self.ids()["EVENT_PRESENT:return_to_contribution"]],"COUNTEREXAMPLE")
    def test_missing_declaration(self):
        e=deepcopy(self.fresh);e[0]["history"]=None
        self.assertEqual(self.statuses(self.rep(e))[self.ids()["EVENT_PRESENT:return_to_contribution"]],"UNRESOLVED")
    def test_no_residual(self):
        es=deepcopy(self.train)
        for e in es:e["history"]=hist(e["party"],"value-experience:"+e["id"],digest(proposition(self.a["sha256"],e)),"endorsed",e["id"]+":decl")
        self.assertFalse(self.prep(es)["record"]["candidates"])
    def test_no_cross_party_pooling(self):
        z=self.rep(episodes(self.m,self.a,"one",shift=True,parties=PARTIES[:1]))
        self.assertEqual(self.statuses(z)[self.ids()["EVENT_PRESENT:return_to_contribution"]],"UNRESOLVED")
    def test_reuse(self):
        with self.assertRaises(ValueError):self.rep(self.train)
        e=deepcopy(self.fresh);e[0]["trace_ref"]=self.train[0]["trace_ref"]
        e[0]["history"]=hist(e[0]["party"],"value-experience:"+e[0]["id"],digest(proposition(self.a["sha256"],e[0])),"endorsed","new:decl")
        with self.assertRaises(ValueError):self.rep(e)
    def test_trace_binding(self):
        e=deepcopy(self.train);e[0]["events"]=[]
        with self.assertRaises(ValueError):self.prep(e)
    def test_review_and_dissent(self):
        cid=self.ids()["EVENT_PRESENT:return_to_contribution"]
        prop={"plan_sha256":self.p["sha256"],"holdout_sha256":self.z["sha256"],"candidate_id":cid,"meaning":"REVIEW_PROPOSED_VALUE_DIMENSION"}
        def call(states):
            hs={p:hist(p,"value-dimension:"+cid,digest(prop),state,"review:"+p) for p,state in zip(PARTIES,states)}
            return review(self.m,self.m["sha256"],self.a,self.a["sha256"],self.p,self.p["sha256"],self.z,self.z["sha256"],cid,hs)["record"]
        z=call(["endorsed","endorsed"]);self.assertEqual(z["status"],"DECLARED_SHARED_RESEARCH_CANDIDATE")
        self.assertFalse(z["existing_axes_modified"])
        self.assertEqual(call(["endorsed","not_endorsed"])["status"],"DISSENT_RETAINED")
    def test_tamper(self):
        p=deepcopy(self.p);p["record"]["status"]="VERIFIED";p["sha256"]=digest(p["record"])
        with self.assertRaises(ValueError):replicate(self.m,self.m["sha256"],self.a,self.a["sha256"],p,p["sha256"],self.fresh)
    def test_deterministic(self):
        self.assertEqual(self.prep(self.train),self.p);self.assertFalse(self.z["record"]["action_authorized"])
if __name__=="__main__":unittest.main()
