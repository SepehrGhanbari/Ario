"""Typed critique producer/consumer contract and actual retained native cycle.

No live model inference. The optional pinned producer test invokes its actual
export_opinion, not a second critic.
"""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from research import ario_mci_archive_v01 as a
from research import ario_mci_critique as c
from research import ario_mci_cycle as cycle
from test_ario_mci_cycle import environment, records
from test_planner_deliberation import payload
from test_planner_result_revision import responses


def fixture(workspace, argument, run=1):
    source = workspace/"principles"/"README.md"
    source.parent.mkdir(exist_ok=True)
    if not source.exists():
        source.write_bytes(b"Memory is not truth.\n")
    p = {"schema":c.SCHEMA,"repository":"SepehrGhanbari/Ario","model":"fixture",
         "source":{"head":"a"*40,"path":"principles/README.md","start":1,"line":1,
                   "anchor":"Memory is not truth.","source_hash":a.sha(source.read_bytes())},
         "kind":"PHILOSOPHICAL","argument":argument,
         "counterargument":"Consider the strongest competing interpretation.",
         "proposal":"Distinguish observed evidence and truth claims.",
         "routing_status":"RELATED_UNVERIFIED","run_id":run,
         "coverage":"BOUNDED_SOURCE_WINDOW","publication_status":"NOT_ASSERTED"}
    p["subject"]=a.sha(b"principles/README.md\0"+b"1")
    values=[p["kind"],p["source"]["anchor"],p["argument"],p["counterargument"],p["proposal"]]
    p["fingerprint"]=a.sha(json.dumps([" ".join(v.split()) for v in values],
        ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode())
    return {"payload":p,"sha256":a.sha(a.canonical(p))}


def prepare(tmp_path):
    workspace, ledger, directory, args = environment(tmp_path)
    root = tmp_path/"critiques"
    root.mkdir()
    store=a.Archive(root.resolve(),"critiques")
    first=fixture(workspace,"Memory cannot justify a belief without verification.",1)
    second=fixture(workspace,"Memory can be defeasible evidence without certainty.",2)
    snapshot=c.retain(store,store.open_snapshot(None),first)
    old=snapshot
    snapshot=c.retain(store,snapshot,second)
    snapshot=c.retain(store,snapshot,first)
    return workspace,ledger,directory,args,store,old,snapshot,first,second


def item(ident, stance, reason, replacement=None, basis=None):
    return dict(id=ident,stance=stance,reason=reason,replacement=replacement,basis=basis)


def test_distinct_opinions_not_overwritten_or_ranked_by_recency(tmp_path):
    workspace,_,_,_,store,old,s,first,second=prepare(tmp_path)
    subject=first["payload"]["subject"]
    ctx=c.context(store,s,subject,workspace)["record"]
    assert ctx["matched_count"]==2 and ctx["omitted_count"]==0
    assert ctx["coverage"]=="COMPLETE_DECLARED_SCAN"
    assert [x["id"] for x in ctx["opinions"]]==sorted([first["payload"]["fingerprint"],second["payload"]["fingerprint"]])
    assert all(x["source_status"]=="CURRENT_BYTES_AND_ANCHOR_MATCH" for x in ctx["opinions"])
    assert len(c.context(store,old,subject,workspace)["record"]["opinions"])==1
    assert len(store.open_snapshot(s.head).segments)==3
    assert c.discover(store,s,subject,max_records=1)["coverage"]=="INCOMPLETE"
    (workspace/"principles/README.md").write_bytes(b"Changed.\n")
    assert all(x["source_status"]=="CURRENT_SOURCE_CHANGED"
               for x in c.context(store,s,subject,workspace)["record"]["opinions"])
    third=fixture(workspace,"An additional distinct argument requires deliberation.",3)
    new=c.retain(store,s,third)
    with pytest.raises(ValueError,match="more distinct"):
        c.context(store,new,subject,workspace)
    selected=c.discover(store,new,subject)["refs"][:2]
    assert c.context(store,new,subject,workspace,selected=selected)["record"]["omitted_count"]==1


def test_invalid_envelope_and_missing_coverage(tmp_path):
    workspace,_,_,_,store,_,s,first,second=prepare(tmp_path)
    bad=json.loads(json.dumps(first))
    bad["payload"]["argument"]="Changed without original digest."
    with pytest.raises(ValueError):
        c.retain(store,s,bad)
    bad["sha256"]=a.sha(a.canonical(bad["payload"]))
    with pytest.raises(ValueError,match="identity"):
        c.retain(store,s,bad)
    store._path("segment",s.segments[1].segment_sha256).unlink()
    ctx=c.context(store,s,first["payload"]["subject"],workspace)["record"]
    assert ctx["coverage"]=="INCOMPLETE" and len(ctx["opinions"])==1


def test_assessment_invalid_batch_never_overrides_choice(tmp_path):
    workspace,_,_,_,store,_,s,first,second=prepare(tmp_path)
    body=c.context(store,s,first["payload"]["subject"],workspace)["record"]
    one=first["payload"]["fingerprint"]
    two=second["payload"]["fingerprint"]
    assert c.assess(body,[item(one,"AGREE","A considered argument"),item(one,"DISAGREE","Other argument")],{})["items"]==[]
    assert c.assess(body,[item(two,"REVISE","A changed view","New view",{"path":"x","quote":"Invented quote"})],{})["status"]=="INVALID_ASSESSMENT"
    report=c.assess(body,[item(two,"REVISE","A changed view","New view")],{})
    assert report["items"][0]["basis_status"]=="ARGUMENT_ONLY" and report["claim_truth"]=="UNKNOWN"


def test_cycle_retains_and_reconsiders_prior_assessment(tmp_path,monkeypatch):
    workspace,ledger,directory,args,store,old,s,first,second=prepare(tmp_path)
    one,two=first["payload"]["fingerprint"],second["payload"]["fingerprint"]
    kwargs=dict(critique_store=store,critique_snapshot=s,critique_subject=first["payload"]["subject"])
    proposed=payload("ORDINARY",basis=None)
    proposed["critique_assessment"]=[item(one,"AGREE","Verification matters."),item(two,"UNRESOLVED","Need a distinction.")]
    transport=responses(monkeypatch,proposed)
    first_result=cycle.run_step(**args,**kwargs)
    assert first_result["status"]=="COMPLETED"
    original=records(directory)
    initial_bytes=ledger.read_bytes()
    first_record=original[first_result["decision"]]["choice"]
    assert first_record["critique_assessment"]["items"][0]["stance"]=="AGREE"
    assert len(first_record["critique_source_refs"])==2
    sent=json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    assert len(sent["critique_context"]["opinions"])==2
    assert first_record["advisory_request_sha256"]==a.sha(transport.call_args.args[0].data)
    # Explicit next invocation retains past evaluation while allowing new reasoning.
    proposed=payload("ORDINARY","STOP",None)
    proposed["critique_assessment"]=[item(one,"REVISE","My earlier view conflated justification with certainty.",
              "Memory is defeasible evidence, not final proof."),item(two,"AGREE","The distinction is useful.")]
    transport=responses(monkeypatch,proposed)
    later=cycle.run_step(**args,**kwargs,prior_outcome=first_result["outcome"])
    assert not later["execution_started"] and later["choice_record"]
    saved=records(directory)
    revised=saved[later["choice_record"]]["choice"]["critique_assessment"]
    assert revised["items"][0]["stance"]=="REVISE"
    assert revised["items"][0]["replacement"]=="Memory is defeasible evidence, not final proof."
    sent=json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    assert sent["prior_critique_assessment"][0]["stance"]=="AGREE"
    assert sent["prior_critique_assessment"][0]["prior_choice_sha256"]==first_result["decision"]
    assert all(saved[k]==v for k,v in original.items())
    assert ledger.read_bytes()==initial_bytes
    assert len(c.context(store,s,first["payload"]["subject"],workspace)["record"]["opinions"])==2
    transport=responses(monkeypatch,payload("ORDINARY","STOP",None))
    third=cycle.run_step(**args,**kwargs,prior_critique_choice=later["choice_record"])
    assert third["choice_record"] and not third["execution_started"]
    sent=json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    assert sent["prior_critique_assessment"][0]["stance"]=="REVISE"
    assert sent["prior_critique_assessment"][0]["prior_choice_sha256"]==later["choice_record"]
    assert ledger.read_bytes()==initial_bytes


def test_pinned_producer_exports_compatible_opinion(tmp_path):
    checkout=os.environ.get("ARIO_MCI_CRITIQUE_CHECKOUT")
    if not checkout:
        pytest.skip("dedicated cross-PR checkout required")
    root=Path(checkout).resolve()
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"]).decode().strip()=="e1b60540b04dcd8bcdf370786204dbd343c240a2"
    script=r'''
import json
from research import ario_semantic_critique as s
context={"head":"a"*40,"path":"principles/README.md","start":1,"source_hash":"c"*64,
         "lines":[{"line":1,"text":"Memory is not truth."}]}
opinion={"decision":"CRITIQUE","kind":"PHILOSOPHICAL","line":1,
         "argument":"Memory can be defeasible evidence, not proof.",
         "counterargument":"Historical memory can carry errors.",
         "proposal":"Distinguish retained evidence and truth."}
print(json.dumps(s.export_opinion(context,opinion,[],1),ensure_ascii=True))
'''
    raw=subprocess.check_output([sys.executable,"-B","-c",script],cwd=root/"implementation",timeout=30)
    record=json.loads(raw)
    assert c.validate(record)["argument"]=="Memory can be defeasible evidence, not proof."
    store=a.Archive(tmp_path.resolve(),"critic")
    snap=c.retain(store,store.open_snapshot(None),record)
    assert c.context(store,snap,record["payload"]["subject"],tmp_path)["record"]["matched_count"]==1

def test_live_probe_opinion_tracks_actual_changed_source(tmp_path):
    from ario_mci_live_critique_acceptance import opinion, SOURCE_PATH

    workspace, _, _, _ = environment(tmp_path)
    source = workspace / SOURCE_PATH
    source.write_bytes(b"# bounded planner fixture\ndef accepts_missing(value):\n    return True\n")
    e = opinion(workspace, "The fixture always accepts missing input.", 1)
    p = c.validate(e)
    assert p["source"]["path"] == SOURCE_PATH
    assert p["source"]["anchor"] == "    return True"
    assert p["source"]["source_hash"] == a.sha(source.read_bytes())
    assert not (workspace / "principles/README.md").exists()
    archive_root = tmp_path / "live-critique"
    archive_root.mkdir()
    store = a.Archive(archive_root.resolve(), "live-critique")
    snap = c.retain(store, store.open_snapshot(None), e)
    def status():
        return c.context(store, snap, p["subject"], workspace)["record"]["opinions"][0]["source_status"]
    assert status() == "CURRENT_BYTES_AND_ANCHOR_MATCH"
    source.write_bytes(b"# bounded planner fixture\ndef accepts_missing(value):\n    return value is not None\n")
    assert status() == "CURRENT_SOURCE_CHANGED"
    assert status() == "CURRENT_SOURCE_CHANGED"


@pytest.mark.parametrize("length, accepted", [(7, False), (8, True), (512, True), (513, False)])
def test_assessment_quote_schema_agrees_with_validator(length, accepted):
    body = {"opinions": [{"id": "opinion"}]}
    schema = c.assessment_schema(body)["items"]["properties"]["basis"]["anyOf"][1]["properties"]["quote"]
    assert (schema["minLength"] <= length <= schema["maxLength"]) is accepted
    quote = "x" * length
    result = c.assess(body, [item("opinion", "AGREE", "A reason", basis={"path": "x", "quote": quote})],
                      {"planning_context": [{"path": "x", "content": quote}]})
    assert (result["status"] == "REPORTED_EVALUATION") is accepted


def test_live_probe_rejects_assessed_invalid_choice(tmp_path, monkeypatch):
    from ario_mci_live_critique_acceptance import valid_phase_choice

    workspace, ledger, _, args, store, _, snap, first, second = prepare(tmp_path)
    kwargs = dict(critique_store=store, critique_snapshot=snap,
                  critique_subject=first["payload"]["subject"])
    proposed = payload("ORDINARY", basis=None)
    proposed["recommendation"] = {}
    proposed["critique_assessment"] = [item(first["payload"]["fingerprint"], "AGREE", "A reason")]
    responses(monkeypatch, proposed)
    invalid = cycle.run_step(**args, **kwargs)
    assert invalid["status"] == "PAUSED_FOR_REVIEW"
    assert invalid["choice"]["critique_assessment"]["status"] == "REPORTED_EVALUATION"
    assert not valid_phase_choice(invalid)
    assert not ledger.exists()
    responses(monkeypatch, payload("ORDINARY", "STOP", None))
    stopped = cycle.run_step(**args, **kwargs)
    assert valid_phase_choice(stopped)
    responses(monkeypatch, payload("ORDINARY", basis=None))
    completed = cycle.run_step(**args, **kwargs)
    assert valid_phase_choice(completed)
    for status in ("PLANNING_UNAVAILABLE", "RETAINED_FAILURE_SAME_CONDITIONS",
                   "EXECUTION_OR_RETENTION_UNRESOLVED", "STOPPED"):
        assert not valid_phase_choice({**completed, "status": status})

def test_partial_assessment_keeps_valid_sibling_and_path_schema(tmp_path):
    workspace,_,_,_,store,_,snap,first,second=prepare(tmp_path)
    body=c.context(store,snap,first["payload"]["subject"],workspace)["record"]
    one,two=first["payload"]["fingerprint"],second["payload"]["fingerprint"]
    observation={"planning_context":[{"path":"actual.py","content":"return True",
                                      "source_sha256":"a"*64}]}
    schema=c.assessment_schema(body,observation)
    assert schema["items"]["properties"]["basis"]["anyOf"][1]["properties"]["path"]=={"enum":["actual.py"]}
    assert c.assessment_schema(body,{"planning_context":[]})["items"]["properties"]["basis"]["anyOf"]==[{"type":"null"}]
    good=item(one,"AGREE","Grounded reason",basis={"path":"actual.py","quote":"return True"})
    bad=item(two,"DISAGREE","Wrong path",basis={"path":"other.py","quote":"return True"})
    for batch in ([good,bad],[bad,good]):
        report=c.assess(body,batch,observation)
        assert report["status"]=="PARTIAL_ASSESSMENT"
        assert [x["id"] for x in report["items"]]==[one]
        assert report["items"][0]["basis"]["source_sha256"]=="a"*64
        assert report["unassessed_ids"]==[two]
        assert report["rejected_items"][0]["reason"]=="BASIS_NOT_IN_SENT_CONTEXT"


def test_historical_quotes_and_multiple_explicit_choices(tmp_path,monkeypatch):
    workspace,ledger,directory,args,store,_,snap,first,second=prepare(tmp_path)
    one=first["payload"]["fingerprint"]
    kwargs=dict(critique_store=store,critique_snapshot=snap,
                critique_subject=first["payload"]["subject"])
    source=workspace/"implementation/ario_planner.py"
    digest=a.sha(source.read_bytes())
    first_reply=payload("ORDINARY","STOP",None)
    first_reply["critique_assessment"]=[item(one,"AGREE","Original evidence",
        basis={"path":"implementation/ario_planner.py","quote":"# bounded planner fixture"})]
    responses(monkeypatch,first_reply)
    first_result=cycle.run_step(**args,**kwargs)
    first_id=first_result["choice_record"]
    original=records(directory)[first_id]
    source.write_text("# modified planner fixture\n",encoding="utf-8")
    second_reply=payload("ORDINARY","STOP",None)
    second_reply["critique_assessment"]=[item(one,"REVISE","Source changed","A new interpretation",
        {"path":"implementation/ario_planner.py","quote":"# modified planner fixture"})]
    responses(monkeypatch,second_reply)
    second_result=cycle.run_step(**args,**kwargs,prior_critique_choice=first_id)
    second_id=second_result["choice_record"]
    transport=responses(monkeypatch,payload("ORDINARY","STOP",None))
    cycle.run_step(**args,**kwargs,prior_critique_choices=(first_id,second_id))
    sent=json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    history=sent["prior_critique_assessment"]
    assert [x["stance"] for x in history]==["AGREE","REVISE"]
    assert [x["prior_choice_sha256"] for x in history]==[first_id,second_id]
    assert all(x["basis_status"]=="HISTORICAL_SENT_QUOTE" for x in history)
    assert history[0]["basis"]["source_sha256"]==digest
    assert history[1]["basis"]["source_sha256"]==a.sha(source.read_bytes())
    assert records(directory)[first_id]==original
    assert original["choice"]["critique_assessment"]["items"][0]["basis_status"]=="EXACT_SENT_QUOTE"
    assert not ledger.exists()
    legacy={**history[0],"basis_status":"EXACT_SENT_QUOTE"}
    legacy["basis"]={k:v for k,v in legacy["basis"].items() if k!="source_sha256"}
    body=c.context(store,snap,first["payload"]["subject"],workspace)["record"]
    old=c.historical_assessment(body,[legacy])
    assert old[0]["basis_status"]=="HISTORICAL_SENT_QUOTE"
    assert old[0]["basis"]["source_sha256"] is None
    assert c.historical_assessment(body,old)==old

def test_control_runs_fresh_scope_with_or_without_critique(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from ario_mci_live_critique_acceptance import run_control, ARGUMENTS, CHANGED_SOURCE
    opt=SimpleNamespace(model="fixture",ollama_url="http://127.0.0.1:11600",timeout=30)
    transport=responses(monkeypatch,payload("ORDINARY","STOP",None),
                        payload("ORDINARY","STOP",None))
    baseline=run_control(tmp_path/"baseline",opt,"baseline",True)
    advice=run_control(tmp_path/"advice",opt,"advice",True,ARGUMENTS)
    sent=[json.loads(json.loads(call.args[0].data)["messages"][1]["content"])
          for call in transport.call_args_list]
    assert baseline["valid_choice"] and advice["valid_choice"]
    assert not baseline["execution_started"] and not advice["execution_started"]
    assert baseline["source_sha256"]==advice["source_sha256"]==a.sha(CHANGED_SOURCE)
    assert "critique_context" not in sent[0]
    assert len(sent[1]["critique_context"]["opinions"])==2
    assert all("prior_critique_assessment" not in x for x in sent)

def test_subject_free_related_retrieval_ranks_original_opinions_without_recency(tmp_path):
    workspace,_,_,_,store,_,snap,first,second=prepare(tmp_path)
    third=fixture(workspace,"Crash consistency requires atomic writes and recovery after interruption.",3)
    snap=c.retain(store,snap,third)
    query="atomic writes crash recovery after interruption"
    found=c.discover_related(store,snap,query)
    assert found["status"]=="CANDIDATES_FOUND"
    assert found["coverage"]=="COMPLETE_DECLARED_SCAN"
    assert found["negative_authoritative"] is False
    assert found["candidates"][0]["id"]==third["payload"]["fingerprint"]
    assert "atomic" in found["candidates"][0]["matched_terms"]
    again=c.discover_related(store,snap,query)
    assert [(x["id"],x["score"]) for x in found["candidates"]]==[
        (x["id"],x["score"]) for x in again["candidates"]]
    related=c.related_context(store,snap,query,workspace)
    body=c.view(related)
    assert body["schema"]=="ARIO-MCI/CRITIQUE-RELATED-CONTEXT/1"
    assert body["candidate_count"]==1 and body["omitted_count"]==0
    assert body["opinions"][0]["id"]==third["payload"]["fingerprint"]
    assert body["opinions"][0]["retrieval_method"]=="BM25_LEXICAL_CANDIDATES_ONLY"
    assert "subject" not in body


def test_subject_free_retrieval_reports_omissions_and_non_authoritative_negative(tmp_path):
    workspace,_,_,_,store,_,snap,first,second=prepare(tmp_path)
    third=fixture(workspace,"Planner should compare conflicting evidence and preserve dissent.",3)
    snap=c.retain(store,snap,third)
    related=c.related_context(store,snap,"memory evidence belief verification",workspace)
    body=c.view(related)
    assert body["candidate_count"]>=2
    assert len(body["opinions"])==2
    assert body["omitted_count"]==body["candidate_count"]-2
    assert body["negative_authoritative"] is False
    no_match=c.discover_related(store,snap,"quasars nucleosynthesis")
    assert no_match["status"]=="SEARCHED_NO_LEXICAL_MATCH"
    assert no_match["candidate_count"]==0
    assert no_match["negative_authoritative"] is False


def test_subject_free_retrieval_never_claims_complete_coverage_with_archive_gap(tmp_path):
    workspace,_,_,_,store,_,snap,first,second=prepare(tmp_path)
    store._path("segment",snap.segments[0].segment_sha256).unlink()
    result=c.discover_related(store,snap,"memory evidence belief")
    assert result["status"]=="SEARCH_INCOMPLETE"
    assert result["coverage"]=="INCOMPLETE"
    assert result["gaps"]>0
    assert result["negative_authoritative"] is False


def test_cycle_automatically_recalls_related_critiques_without_subject_id(tmp_path,monkeypatch):
    workspace,ledger,directory,args=environment(tmp_path)
    root=tmp_path/"critique-archive"
    root.mkdir()
    store=a.Archive(root.resolve(),"critique-archive")
    first=fixture(workspace,"The Planner should compare evidence and preserve conflicting critiques.",1)
    second=fixture(workspace,"The Planner should consider uncertainty before selecting a reversible review.",2)
    snap=c.retain(store,store.open_snapshot(None),first)
    snap=c.retain(store,snap,second)
    transport=responses(monkeypatch,payload("ORDINARY","STOP",None))
    result=cycle.run_step(**args,critique_store=store,critique_snapshot=snap)
    assert result["choice_record"] and not result["execution_started"]
    sent=json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    context=sent["critique_context"]
    assert context["schema"]=="ARIO-MCI/CRITIQUE-RELATED-CONTEXT/1"
    assert context["query_sha256"]
    assert len(context["opinions"])==2
    assert context["candidate_count"]==2
    assert "subject" not in context
    assert result["choice"]["critique_retrieval"]["retrieval_method"]=="BM25_LEXICAL_CANDIDATES_ONLY"
    assert result["choice"]["critique_retrieval"]["negative_authoritative"] is False
    assert result["choice"]["deliberation"]["decision_context"]["native_action_scope"] == "NOT_AUTHORIZED"
    assert not ledger.exists()

def test_related_tokenizer_normalizes_persian_and_preserves_negation():
    tokens=c._tokens("حافظهٔ آریو، عدمِ قطعیت و not verified")
    assert "حافظه" in tokens and "آریو" in tokens and "قطعیت" in tokens
    assert "not" in tokens and "verified" in tokens
    assert "و" not in tokens and "the" not in c._tokens("the planner")

def test_real_review_handoff_preserves_originals_and_distinct_decisions(tmp_path):
    import base64
    from collections import Counter
    from research import ario_mci_review_handoff as h
    from research.ario_mci_archive_v02 import ScanSession, decode
    root=Path(__file__).resolve().parents[2]
    archive=tmp_path/"archive"
    archive.mkdir()
    store=a.Archive(archive,"handoff")
    empty=store.open_snapshot(None)
    rows=h.build_records(root)
    assert Counter(x["payload"]["record_type"] for x in rows)=={
        "ORIGINAL_DOCUMENT":2,"ORIGINAL_OPINION":7,"REVIEW_DECISION":7,
        "EXTERNAL_REPAIR_REPORT":1,"EXTERNAL_CI_OBSERVATION":2}
    snap,n=h.intake(store,empty,root)
    assert n==19
    repeat,n=h.intake(store,snap,root)
    assert repeat==snap and n==0
    page=ScanSession(store,snap.head).page()
    retained=[decode(raw) for _,raw in page["records"]]
    assert retained==rows and page["done"]
    originals={x["payload"]["path"]:base64.b64decode(x["payload"]["raw_base64"])
               for x in rows if x["payload"]["record_type"]=="ORIGINAL_DOCUMENT"}
    assert originals[h.HANDOFF]==(root/h.HANDOFF).read_bytes()
    assert originals[h.OBS]==(root/h.OBS).read_bytes()
    original_keys={x["payload"]["key"] for x in rows if x["payload"]["record_type"]=="ORIGINAL_OPINION"}
    decisions=[x["payload"] for x in rows if x["payload"]["record_type"]=="REVIEW_DECISION"]
    assert {x["metadata"]["related_opinion_key"] for x in decisions}==original_keys
    assert all(x["claim_support"]=="NOT_ESTABLISHED" and x["admission"]=="NOT_EVALUATED" for x in decisions)
    assert len({x["sha256"] for x in rows})==19
    assert store.open_snapshot(None)==empty
    query="duplicate literal dictionary entry normalized AST equivalence reapplying repair"
    ctx=c.related_context(store,snap,query,root)
    result=c.view(ctx)
    assert result["coverage"]=="COMPLETE_DECLARED_SCAN"
    assert any(x.get("review_handoff",{}).get("record_type")=="EXTERNAL_REPAIR_REPORT" for x in result["opinions"])
    assert all(x["claim_truth"]=="UNKNOWN" for x in result["opinions"])
    assert c.discover(store,snap,"a"*64)["coverage"]=="COMPLETE_DECLARED_SCAN"


def test_real_handoff_partial_and_ci_limitations_reach_existing_planner(tmp_path,monkeypatch):
    from research import ario_mci_review_handoff as h
    root=Path(__file__).resolve().parents[2]
    workspace,ledger,directory,args=environment(tmp_path)
    for path in (h.HANDOFF,h.OBS):
        target=workspace/path
        target.parent.mkdir(exist_ok=True)
        target.write_bytes((root/path).read_bytes())
    archive=tmp_path/"archive"
    archive.mkdir()
    store=a.Archive(archive,"handoff")
    snap,_=h.intake(store,store.open_snapshot(None),root)
    query="partial evidence UNKNOWN assessable per-role diagnostic separation"
    ctx=c.view(c.related_context(store,snap,query,workspace))
    assert any(x.get("review_handoff",{}).get("key")=="CRIT-180-partial" for x in ctx["opinions"])
    target=next(x for x in ctx["opinions"] if x["review_handoff"]["key"]=="CRIT-180-partial")
    reply=payload("ORDINARY","STOP",None)
    reply["critique_assessment"]=[item(target["id"],"DISAGREE","The earlier decision needs new evidence before applying it.")]
    transport=responses(monkeypatch,reply)
    first=cycle.run_step(**args,critique_store=store,critique_snapshot=snap,critique_query=query)
    sent=json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    assert sent["critique_context"]==ctx
    assert first["status"]=="STOPPED_BY_AGENT_OUTPUT"
    assert first["choice"]["critique_assessment"]["items"][0]["stance"]=="DISAGREE"
    previous=records(directory)[first["choice_record"]]
    transport=responses(monkeypatch,payload("ORDINARY",basis=None))
    later=cycle.run_step(**args,critique_store=store,critique_snapshot=snap,
        critique_query=query,prior_critique_choice=first["choice_record"])
    sent=json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    assert sent["prior_critique_assessment"][0]["stance"]=="DISAGREE"
    assert later["status"]=="COMPLETED" and later["execution_started"]
    assert records(directory)[first["choice_record"]]==previous
    assert ledger.exists()
    assert c.view(c.related_context(store,snap,query,workspace))==ctx
    ci=c.view(c.related_context(store,snap,"PR180 3058 3037 PR_NOT_READY_OR_BASE_CHANGED",workspace))
    obs=next(x["review_handoff"] for x in ci["opinions"] if x["review_handoff"]["key"]=="pr180-ci-20261130")
    assert any(x["conclusion"]=="failure" and x["status"]=="UNKNOWN" for x in obs["metadata"]["observation"]["runs"])
    assert obs["admission"]=="NOT_EVALUATED"
