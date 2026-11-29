"""Causal bridge acceptance: real pinned CLI when provided, otherwise transport tests."""
from dataclasses import replace
import json
import os
from pathlib import Path

import pytest

import ario_planner
from core.planner_experience import Experience
from research import ario_mci_archive_v01 as a
from research import ario_mci_causal_bridge as m
from test_planner_deliberation import payload
from test_planner_result_revision import prepare_both, responses


def fixture(kind, payload):
    return a.canonical({"schema":"ARIO-MCI/CAUSAL-FIXTURE/1","kind":kind,
        "domain":"SYNTHETIC_BINARY_XY","evidence_type":"DECLARED_EXACT_POPULATION_LAW",
        "payload":payload})+b"\n"


def public_case():
    return {"schema":m.ENGINE_SCHEMA,"case_id":"LOCAL_SYNTHETIC_ONLY",
            "observed":{"00":"1/2","01":"0","10":"0","11":"1/2"},
            "cost_budget":"3/32","harm_budget":2,"commitment":"1"*64}


def setup(tmp_path, case=None):
    root=tmp_path/"original"
    root.mkdir()
    store=a.Archive(root.resolve(),"original")
    case=public_case() if case is None else case
    snapshot=store.append_batch(store.open_snapshot(None),fixture("PUBLIC_CASE",case))
    ref=store.scan_original(snapshot)["records"][0][0]
    return store,snapshot,ref,case


def append_measure(store,snapshot,case,query,p):
    raw=fixture("MEASUREMENT",{"case_digest":a.sha(a.canonical(case)),
                              "query":query,"p_y1":p})
    newer=store.append_batch(snapshot,raw)
    page=store.scan_original(newer,a.Cursor(newer.source_id,newer.head,len(snapshot.segments)))
    return newer,page["records"][0][0]


def stub(case,method,transcript):
    # Explicit transport-only fixture. Not a second causal engine.
    n=len(transcript)
    row={"schema":m.ENGINE_SCHEMA,"case_digest":a.sha(a.canonical(case)),
         "method":method,"transcript":transcript,"cost":("0","1/32","3/32")[n],
         "harm":str(n),"bounds":["0","1"] if n<2 else ["1/2","1/2"],
         "preference":"UNRESOLVED" if n<2 else "ACT","revision_trace":[],
         "action_authorized":False,"status":"QUERY" if n<2 else "TERMINAL"}
    if n<2:
        row["query"]=("x0","x1")[n]
    return {"record":row,"sha256":a.sha(a.canonical(row))}


def test_original_sources_bind_exact_snapshot_and_reject_logs(tmp_path):
    store,s,ref,case=setup(tmp_path)
    first=m.consult(store,s,ref,engine=stub)
    assert first["request"]["method"]=="bounds_only"
    assert m.planner_view(first)["proposed_synthetic_query"]=="x0"
    newer,measure=append_measure(store,s,case,"x0","1/4")
    with pytest.raises(ValueError,match="outside snapshot"):
        m.consult(store,s,ref,(measure,),engine=stub)
    second=m.consult(store,newer,ref,(measure,),engine=stub)
    assert second["request_sha256"]!=first["request_sha256"]
    assert m.planner_view(second)["proposed_synthetic_query"]=="x1"
    with pytest.raises(ValueError,match="duplicate"):
        m.request(store,newer,ref,(measure,measure))
    log=store.append_batch(newer,b'{"event":"WORKFLOW_FINISHED","status":"COMPLETED"}\n')
    logref=store.scan_original(log,a.Cursor(log.source_id,log.head,2))["records"][0][0]
    with pytest.raises(ValueError):
        m.request(store,log,logref)
    with pytest.raises(ValueError):
        m.request(store,newer,ref,method="association")


def test_private_fields_wrong_case_and_invalid_rationals_rejected(tmp_path):
    store,s,ref,case=setup(tmp_path,dict(public_case(),answer={"private":True}))
    with pytest.raises(ValueError,match="unexpected"):
        m.request(store,s,ref)
    raw=fixture("PUBLIC_CASE",dict(public_case(),cost_budget="6/64"))
    bad=store.append_batch(s,raw)
    badref=store.scan_original(bad,a.Cursor(bad.source_id,bad.head,1))["records"][0][0]
    with pytest.raises(ValueError,match="noncanonical"):
        m.request(store,bad,badref)
    good=store.append_batch(bad,fixture("PUBLIC_CASE",public_case()))
    goodref=store.scan_original(good,a.Cursor(good.source_id,good.head,2))["records"][0][0]
    other=dict(public_case(),case_id="other")
    new,measure=append_measure(store,good,other,"x0","1/4")
    with pytest.raises(ValueError,match="case mismatch"):
        m.request(store,new,goodref,(measure,))


@pytest.mark.parametrize("field,value", [("action_authorized",True),("cost","1/32"),
    ("preference","ACT"),("query","unknown"),("case_digest","0"*64)])
def test_invalid_receipt_not_retained(tmp_path,field,value):
    store,s,ref,_=setup(tmp_path)
    def fake(*args):
        r=stub(*args)
        r["record"][field]=value
        r["sha256"]=a.sha(a.canonical(r["record"]))
        return r
    with pytest.raises(ValueError):
        m.consult(store,s,ref,engine=fake)


def test_consultation_recall_is_separate_from_originals_and_planner_choice(tmp_path,monkeypatch):
    store,s,ref,case=setup(tmp_path)
    value=m.consult(store,s,ref,engine=stub)
    report_root=tmp_path/"reports"
    report_root.mkdir()
    reports=a.Archive(report_root.resolve(),"reports")
    rs=m.retain_consultation(reports,reports.open_snapshot(None),value)
    saved=reports.scan_original(rs)["records"][0][1]
    assert json.loads(saved)==value
    with pytest.raises(ValueError,match="differ"):
        m.retain_consultation(store,s,value)
    workspace=tmp_path/"workspace"
    workspace.mkdir()
    ledger=prepare_both(workspace)
    transport=responses(monkeypatch,payload("ORDINARY",basis=None))
    choice={}
    workflow=m.plan_with_consultation(store,s,json.loads(saved),"Review the planner",workspace,
        choice_report=choice)
    sent=json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    assert sent["causal_consultation"]==m.planner_view(value)
    assert choice["causal_context_status"]=="INCLUDED_IN_REQUEST_NOT_PROVEN_USED"
    exp_dir=workspace/"experience"
    exp=Experience(exp_dir,workspace,ledger,"Review the planner")
    try:
        key=exp.begin(workflow,choice,list(ario_planner._source_review_paths(workflow)))
    finally:
        exp.close()
    row=json.loads((exp_dir/(key+".experience.json")).read_bytes())["payload"]
    assert row["choice"]["causal_consultation_sha256"]==m.planner_view(value)["consultation_sha256"]
    assert not ledger.exists()
    assert store.read_original(s,ref)==fixture("PUBLIC_CASE",case)


def test_optional_advice_does_not_override_stop_or_ordinary_path(tmp_path,monkeypatch):
    store,s,ref,_=setup(tmp_path)
    value=m.consult(store,s,ref,engine=stub)
    workspace=tmp_path/"workspace"
    workspace.mkdir()
    prepare_both(workspace)
    with pytest.raises(ValueError,match="requires deliberation"):
        ario_planner.request_plan("Review the planner",workspace,causal_consultation=value)
    transport=responses(monkeypatch,payload("ORDINARY","STOP",None))
    with pytest.raises(ario_planner.PlannerChoiceEnded):
        ario_planner.request_plan("Review the planner",workspace,deliberate=True,
                                  causal_consultation=value)
    assert transport.call_count==1
    transport=responses(monkeypatch,payload("ORDINARY",basis=None))
    ario_planner.request_plan("Review the planner",workspace,deliberate=True)
    sent=json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    assert "causal_consultation" not in sent


def test_pinned_real_engine_end_to_end(tmp_path):
    checkout=os.environ.get("ARIO_MCI_SCM_CHECKOUT")
    if not checkout:
        pytest.skip("real engine checkout provided by dedicated cross-PR CI")
    engine=m.PinnedPublicEngine(checkout)
    store,s,ref,case=setup(tmp_path)
    for method in m.METHODS:
        snap=s
        refs=()
        for _ in range(3):
            result=m.consult(store,snap,ref,refs,engine=engine,method=method)
            view=m.planner_view(result)
            assert view["engine_execution"]=="PINNED_PUBLIC_CLI"
            assert view["action_authorized"] is False
            if view["status"]=="TERMINAL":
                assert view["bounds"]==["1/2","1/2"]
                assert view["preference_within_declared_fixture"]=="ACT"
                break
            q=view["proposed_synthetic_query"]
            snap,newref=append_measure(store,snap,case,q,{"x0":"1/4","x1":"3/4"}[q])
            refs+=(newref,)
        else:
            pytest.fail("bounded public engine did not terminate")


def test_rebind_refuses_stale_snapshot_and_corrupted_original(tmp_path):
    store,s,ref,case=setup(tmp_path)
    value=m.consult(store,s,ref,engine=stub)
    newer,_=append_measure(store,s,case,"x0","1/4")
    with pytest.raises(ValueError,match="stale consultation"):
        m.rebind_consultation(store,newer,value)
    assert m.rebind_consultation(store,s,value)==value
    store._path("segment",ref.segment_sha256).write_bytes(b"changed\n")
    with pytest.raises(ValueError,match="digest"):
        m.rebind_consultation(store,s,value)
