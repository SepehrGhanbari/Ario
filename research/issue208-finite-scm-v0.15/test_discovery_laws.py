"""Synthetic learning of a search preference, not a universal discovery law."""
import copy
import unittest
from test_cross_lineage_abstraction import data,history,A,B,FULL
from discovery_laws import learn,agenda,benchmark,execute_readout

def flip(patterns,negative):
    return [((b[0],b[1]^int(negative)),y) for b,y in patterns]

def opportunity(name,negative=False,cost=1,harm=0,feasibility="DECLARED_FEASIBLE"):
    h=[history(data(name+"-a",["input","enable"],flip(A,negative))),
       history(data(name+"-b",["substrate","gate"],flip(B,negative)))]
    return {"id":name,"histories":h,"digests":[x["sha256"] for x in h],
            "alignment":{"name":"Joint conditions","rationale":"Declared aligned events",
              "roles":["input","enable"],"bindings":[{"input":"input","enable":"enable"},
                                                   {"input":"substrate","enable":"gate"}]},
            "target_task":name+"-target","mapping":{"input":"beam","enable":"gate"},
            "cost":cost,"harm":harm,"feasibility":feasibility}

def target(name,negative=False,success=True,partial=False):
    rows=flip(A if partial else FULL,negative)
    if not success:rows=[(b,0) for b,_ in rows]
    return data(name+"-target",["beam","gate"],rows)

def case(name,negative,success,partial=False):
    return {"candidate":opportunity(name,negative),"target":target(name,negative,success,partial)}

def cases():
    return [case("train-1",False,True),case("train-2",False,True),
            case("train-3",True,False),case("train-4",True,False)]

def memory():return learn(cases())
def choices():return [opportunity("a-negative",True),opportunity("z-positive")]
def plan(m=None,c=None,**kw):
    m=memory() if m is None else m
    return agenda(m,m["sha256"],choices() if c is None else c,**dict({"budget":1},**kw))

def targets(success=True):
    return {"a-negative":target("a-negative",True,False),
            "z-positive":target("z-positive",False,success)}

class DiscoveryLawsTests(unittest.TestCase):
    def test_replays_success_and_failure(self):
        m=memory()["record"]
        self.assertEqual(m["support"],[2,2])
        self.assertEqual(m["rules"],[[0,None,None,None]])
        self.assertEqual(m["status"],"CONDITIONAL_DISCOVERY_LAW")

    def test_frozen_active_search_beats_baselines(self):
        m=memory();p=plan(m)
        self.assertEqual(p["record"]["selected"],"z-positive")
        self.assertEqual(p["record"]["cheapest_baseline"],"a-negative")
        r=benchmark(m,m["sha256"],p,p["sha256"],targets())["record"]
        self.assertTrue(r["strict_advantage_on_roster"])
        self.assertEqual(r["uniform_expected_success"],"1/2")
        self.assertEqual(r["total_benchmark_cost"],2)

    def test_failed_prediction_becomes_experience(self):
        m=memory();p=plan(m)
        r=execute_readout(m,m["sha256"],p,p["sha256"],targets(False)["z-positive"])["record"]
        u=r["updated_memory"]["record"]
        self.assertEqual(u["support"],[3,2])
        self.assertEqual(u["status"],"NO_LAW_IN_GRAMMAR")
        self.assertFalse(r["action_authorized"])

    def test_negative_result_not_advantage(self):
        m=memory();p=plan(m)
        r=benchmark(m,m["sha256"],p,p["sha256"],targets(False))["record"]
        self.assertFalse(r["strict_advantage_on_roster"])

    def test_incomplete_case_not_negative_label(self):
        m=learn(cases()+[case("partial",False,True,partial=True)])["record"]
        self.assertEqual(m["support"],[2,2])
        self.assertIsNone(m["archive"][-1]["label"])

    def test_insufficient_support_fallback(self):
        m=learn(cases()[:2]);p=plan(m)
        self.assertEqual(p["record"]["selected"],"a-negative")
        self.assertEqual(p["record"]["selection_status"],"NO_LEARNED_RULE_COST_FALLBACK")

    def test_exploration_can_choose_unfavored(self):
        m=memory();p=plan(m,mode="explore")
        self.assertEqual(p["record"]["selected"],"a-negative")

    def test_budget_and_harm_and_feasibility(self):
        m=memory()
        for c in ([opportunity("x",cost=2)],[opportunity("x",harm=None)],
                  [opportunity("x",feasibility="UNKNOWN")]):
            self.assertIsNone(plan(m,c)["record"]["selected"])

    def test_identity_reuse(self):
        m=memory()
        with self.assertRaises(ValueError):plan(m,[opportunity("train-1")])
        with self.assertRaises(ValueError):plan(m,[choices()[0],choices()[0]])
        p=plan(m);d=targets()["z-positive"];d["episodes"][0]["id"]="train-1-a0"
        with self.assertRaises(ValueError):execute_readout(m,m["sha256"],p,p["sha256"],d)

    def test_tampering_and_incomplete_benchmark(self):
        m=memory();p=plan(m);bad=copy.deepcopy(p);bad["record"]["selected"]="a-negative"
        with self.assertRaises(ValueError):benchmark(m,m["sha256"],bad,p["sha256"],targets())
        ts=targets();ts["z-positive"]=target("z-positive",partial=True)
        with self.assertRaises(ValueError):benchmark(m,m["sha256"],p,p["sha256"],ts)

    def test_target_not_in_selection_context(self):
        m=memory();p=plan(m)
        self.assertTrue(all("target" not in x["prepared"]["candidate"] for x in p["record"]["rows"]))
        self.assertTrue(all(x["prepared"]["transfer"]["record"]["task_id"].endswith("-target")
                            for x in p["record"]["rows"]))
