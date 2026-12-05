from dataclasses import replace
from copy import deepcopy
from research import ethical_reciprocal_trace_critique as c
from test_ethical_mutual_lens_learning import setup
from test_ethical_difference_inquiry import LENSES

D=(c.Trace("D1","d1",((5,5),(8,4),(4,3))),
   c.Trace("D2","d2",((6,6),(3,3),(4,2))))
C=(c.Critique("HUMAN","ARIO","D1",0,1,"ABOVE_START","human-critique"),
   c.Critique("ARIO","HUMAN","D2",0,2,"STEP_REBOUND","ario-critique"),
   c.Critique("HUMAN","JOINT","D1",1,1,"ABOVE_START","unsupported"))
H=(c.Trace("H1","h1",((4,4),(6,3),(3,2))),
   c.Trace("H2","h2",((8,8),(2,3),(3,1))),
   c.Trace("H3","h3",((7,7),(6,5),(4,3))))


def build(critiques=C,discovery=D):
    p,s,w,d,f=setup()
    kw=dict(expected_difference_sha256=d["record_sha256"],expected_method_sha256=f["record_sha256"])
    proposal=c.prepare(p,s,w,LENSES,f,discovery,critiques,**kw)
    return (p,s,w,LENSES,f,discovery,critiques),kw,proposal


def run(holdout=H,critiques=C):
    args,kw,p=build(critiques)
    return c.validate(*args,p,holdout,expected_proposal_sha256=p["record_sha256"],**kw)


def test_reciprocal_critique_checks_claims_not_identity():
    _,_,p=build()
    assert p["status"]=="TRACE_REVISIONS_PROPOSED"
    assert {x["kind"] for x in p["revisions"]}==set(c.KINDS)
    assert sum(x["result"]=="SUPPORTED_MODEL_COUNTEREXAMPLE" for x in p["critique_results"])==2
    assert any(x["result"]=="CLAIM_NOT_SUPPORTED" for x in p["critique_results"])


def test_shared_endpoint_blind_spot_repaired_on_fresh_traces():
    r=run()
    assert r["status"]=="REVISED_RESEARCH_METHOD_AVAILABLE"
    assert len(r["validated_revision_ids"])==2
    for x in r["results"]:
        assert any(y["endpoint_missed_events"] for y in x["cases"])
        assert any(y["negative_control"] for y in x["cases"])
        assert all(not y["false_events"] and not y["revised_missed_events"] for y in x["cases"])


def test_no_validation_without_negative_control_for_each_probe():
    r=run(H[:2])
    assert {x["kind"]:x["status"] for x in r["results"]}=={
        "ABOVE_START":"BOUNDED_TRACE_IMPROVEMENT",
        "STEP_REBOUND":"NOT_VALIDATED"}


def test_reused_trace_or_ref_cannot_validate():
    assert run((D[0],H[1]))["status"]=="UNKNOWN"
    assert run((replace(H[0],source_ref="human-critique"),H[1]))["status"]=="UNKNOWN"
    copy=c.Trace("copy","copy-ref",((6,6),(9,5),(5,4)))
    assert run((copy,H[1]))["status"]=="UNKNOWN"


def test_optional_practice_preserves_endpoint_and_refusal():
    a=c.practice(H[0],"ABOVE_START",choice="ORIGINAL")
    b=c.practice(H[0],"ABOVE_START",choice="BOTH")
    assert a["endpoint_worsened"]==b["endpoint_worsened"]==[]
    assert b["trace_events"]==[(0,1)]
    assert c.practice(None,"ABOVE_START",choice="DECLINE")["trace_events"]==[]
    assert b["human_learning"]=="NOT_MEASURED"


def test_unfounded_critique_does_not_install_method():
    _,_,p=build(C[-1:])
    assert p["status"]=="NO_SUPPORTED_CRITIQUE"
    assert not p["revisions"]


def test_deterministic_and_tamper_replay():
    args,kw,p=build()
    before=deepcopy((args,p))
    assert run()==run(tuple(reversed(H)),tuple(reversed(C)))
    assert (args,p)==before
    p["revisions"][0]["kind"]="OTHER"
    assert c.validate(*args,p,H,expected_proposal_sha256=p["record_sha256"],**kw)["status"]=="UNKNOWN"
    assert run()["action_authorization"]=="NONE"
    assert not run()["runtime_rule_installed"]
