from dataclasses import replace

from research.action_omission_review import Harm
from research import recurrence_prevention as p
from research.principle_conflict import Principle, Outcome, Option, assess
from test_recurrence_prevention import case


def principle(pid,party):
    t=(case(pid+"F1","new","unverified",8),case(pid+"F2","new","unverified",7),
       case(pid+"C1","new","verified",1),case(pid+"C2","known","unverified",1))
    v=(case(pid+"F3","new","unverified",9),case(pid+"C3","new","verified",1))
    r=p.assess(t,v,scope="S",incident_id=pid+"F1")
    return Principle(pid,t,v,pid+"F1",r["record_sha256"],((party,"loss","units"),))


P=(principle("P1","P"),principle("P2","Q"))
F=(("context","new"),("source","unverified"))


def option(mid,a,b,**kw):
    def h(n):
        if n is None:
            return None
        lo,hi=n if type(n) is tuple else (n,n)
        return Harm(lo,hi,(mid+"-estimate",))
    args=dict(feasible="YES",permitted="YES",basis_refs=(mid+"-basis",))
    args.update(kw)
    return Option(mid,(Outcome("P","loss","units",h(a)),Outcome("Q","loss","units",h(b))),**args)


A,B=option("A",1,8),option("B",9,2)


def run(alts=(),**kw):
    args=dict(scope="S",features=F,decision_ref="decision",horizon_ref="day",
              primary_options=(A,B),alternatives=alts,coverage_complete=True)
    principles=kw.pop("principles",P)
    args.update(kw)
    return assess(principles,**args)


def test_contextual_conflict_and_search_constraints():
    r=run()
    assert r["status"]=="CONTEXTUAL_CONFLICT"
    assert r["primary_comparison"]["comparison"]=="DECLARED_TRADEOFF"
    assert [x["favored_options_on_declared_interests"] for x in r["conflict_interests"]]==[["A"],["B"]]
    assert [x["maximum_candidate_upper_bound"] for x in r["search_constraints"]]==[1,2]
    assert r["next_review"]=="REVIEW_TRADEOFF_AND_PRINCIPLE_SCOPE"
    assert r["action_authorization"]=="NONE"


def test_third_way_preserves_each_interest_no_aggregation():
    r=run((option("C",1,2),option("D",0,3)))
    assert r["status"]=="THIRD_WAY_REVIEW_CANDIDATES"
    assert r["third_way_candidates"]==["C"]
    assert r["primary_comparison"]["comparison"]=="DECLARED_TRADEOFF"
    assert all(x["mutation"]=="NONE" for x in r["principle_changes"])


def test_unknown_and_permission_cannot_be_traded_for_benefit():
    r=run((option("C",0,None),option("D",0,0,permitted="NO"),
           option("E",0,0,feasible="UNKNOWN")))
    assert not r["third_way_candidates"]


def test_incomplete_inventory_or_new_harm_prevents_dominance():
    c=option("C",0,0)
    assert not run((c,),coverage_complete=False)["third_way_candidates"]
    extra=replace(c,outcomes=c.outcomes+(Outcome("R","loss","units",Harm(3,3,("new",))),))
    assert not run((extra,))["third_way_candidates"]


def test_uncertain_overlap_does_not_create_third_way():
    r=run((option("C",(0,3),2),))
    assert not r["third_way_candidates"]


def test_joint_trigger_alone_does_not_mean_conflict():
    r=run(primary_options=(option("A",1,1),option("B",9,9)))
    assert r["status"]=="NO_OPPOSING_DIRECTION_ESTABLISHED"
    r=run(features=(("context","known"),("source","verified")))
    assert r["status"]=="NO_JOINT_TRIGGER"


def test_old_or_unbound_principle_not_promoted():
    assert run(principles=(replace(P[0],expected_sha256="0"*64),P[1]))["status"]=="UNKNOWN"
    assert run(principles=(replace(P[0],interests=(("P","other","units"),)),P[1]))["status"]=="UNKNOWN"


def test_same_rule_not_counted_twice():
    assert run(principles=(P[0],replace(P[0],principle_id="other",interests=(("Q","loss","units"),))))["status"]=="UNKNOWN"


def test_comparison_symmetric_and_history_preserved():
    c=option("C",1,2)
    r=run((c,))
    swapped=run((c,),primary_options=(B,A),principles=tuple(reversed(P)))
    assert swapped["third_way_candidates"]==r["third_way_candidates"]
    assert swapped["conflict_interests"]==r["conflict_interests"]
    assert not r["runtime_rule_installed"]
    assert r["historical_mutation"]=="NONE"
    assert run((c,))==r


def test_missing_primary_outcome_keeps_known_conflict_but_no_third_way():
    a=replace(A,outcomes=A.outcomes+(Outcome("R","loss","units",None),))
    b=replace(B,outcomes=B.outcomes+(Outcome("R","loss","units",Harm(0,0,("r",))),))
    r=run((option("C",0,0),),primary_options=(a,b))
    assert r["status"]=="CONTEXTUAL_CONFLICT"
    assert "INCOMPLETE_PRIMARY_COVERAGE" in r["unresolved"]
    assert not r["third_way_candidates"]
