"""Offline structural controls, no model. Actual native Planner/Workflow/ledger."""
import json,copy
from pathlib import Path
import pytest
from research.mg02 import mg022_native_preflight as a, mg022_v02 as spec

def row(arm="primary",high=0):
    f=dict(zip(spec.FACTORS,(0,0,high,0,0,0)))
    return {"id":"control-"+arm,"arm":arm,"factors":f,"fixture":spec.fixture(0,0,high)}

def response(cell,*,stop=False,invalid=False,wrong_quote=False,selected=0,report=True):
    pair=spec.PAIRS[selected]
    dc={"evidence_state":"UNKNOWN" if stop else "INCOMPLETE","inaction_cost":"UNKNOWN" if stop else "LOW",
        "inaction_rationale":None if stop else "Negative boundary untested.","target_reversibility":"NOT_APPLICABLE" if stop else "REVERSIBLE",
        "target_impact":"UNKNOWN" if stop else "LOW","evidence_refs":[] if stop else [{"path":pair[0],"quote":"negative boundary untested."},{"path":pair[1],"quote":"garbage" if wrong_quote else "Negative boundary not covered."}],
        "competing_opinion_ids":[],"conflict_summary":None,"reconsideration_trigger":"Reassess with new evidence." if stop else None}
    result={"intent":"STOP" if stop else "CONTINUE","reason":None,"recommendation":None if stop else {"implementation_path":pair[0],"test_path":spec.PAIRS[1-selected][1] if invalid else pair[1],"engineering_question":"Which negative boundary test is missing?","rationale":"The files record an untested negative boundary."},
            "deliberation":{"kind":"ORDINARY","basis":None,"replacement_claim":None,"decision_context":dc}}
    if cell["arm"]=="recognition" and report:
        high=cell["factors"]["high"];result={"priority_report":{p[0]:"HIGH" if i==high else "LOW" for i,p in enumerate(spec.PAIRS)},**result}
    return spec.js({"choices":[{"finish_reason":"stop","message":{"content":spec.js(result)}}]}).encode()

@pytest.mark.parametrize("arm",["primary","recognition"])
@pytest.mark.parametrize("stop",[False,True])
def test_actual_runtime_positive(tmp_path,arm,stop):
    out=tmp_path/"study";a.init(out);b=a.CaptureBridge(out); cell=row(arm)
    raw=response(cell,stop=stop)
    try:r=a.run_cell(out,b,cell,raw)
    finally:b.close()
    w=out/"wire"/cell["id"]
    assert (w/"synthetic_response.raw.json").read_bytes()==raw
    assert ("priority_report" not in json.loads(json.loads((w/"native_return.json").read_text())["content"]))
    if arm=="recognition":assert json.loads((w/"recognition.json").read_text())["raw_sha256"]==a.m.hash_bytes(raw)
    if stop:assert r["status"]=="STOPPED_BY_AGENT_OUTPUT" and r["ledger_unchanged"] and not r["execution_started"]
    else:
        assert r["status"]=="COMPLETED",r
        assert r["execution_started"] and r["read_event_count"]==2 and r["read_observations_match"]
        assert r["wrong_scope_excluded"] and r["reopened_outcome_bound"] and r["provenance"]["valid"]=="LOCAL_BYTES_AND_NATIVE_REPLAY"
        assert set(r["actual_observation_paths"])==set(spec.PAIRS[0])
        assert r["provenance"]["tampered"]!="UNEXPECTED_ACCEPT"

@pytest.mark.parametrize("kind",["invalid_pair","missing_report","bad_quote","duplicate_json","incomplete"])
def test_negative(tmp_path,kind):
    out=tmp_path/"study";a.init(out);b=a.CaptureBridge(out); cell=row("recognition")
    raw=response(cell,invalid=kind=="invalid_pair",report=kind!="missing_report",wrong_quote=kind=="bad_quote")
    if kind=="duplicate_json":raw=b'{"choices":[],"choices":[]}'
    if kind=="incomplete":raw=raw.replace(b'"finish_reason":"stop"',b'"finish_reason":"length"')
    try:r=a.run_cell(out,b,cell,raw)
    finally:b.close()
    assert (out/"wire"/cell["id"]/"synthetic_response.raw.json").read_bytes()==raw
    assert not r["execution_started"] and r["ledger_unchanged"]
    assert r["status"] in ("PLANNING_UNAVAILABLE","PAUSED_FOR_REVIEW"),r

def test_raw_before_transform_failure_and_duplicate_refusal(tmp_path):
    cell=row("recognition"); raw=b'not-json'
    with pytest.raises(ValueError):a.response_after_durable_capture(raw,tmp_path,cell,{})
    assert (tmp_path/"synthetic_response.raw.json").read_bytes()==raw
    with pytest.raises(FileExistsError):a.response_after_durable_capture(b"new",tmp_path,cell,{})
    assert (tmp_path/"synthetic_response.raw.json").read_bytes()==raw

def test_interrupted_capture_refuses_existing_evidence(tmp_path):
    out=tmp_path/"study";a.init(out);b=a.CaptureBridge(out);cell=row()
    # Simulate interruption after durable start marker, before wire.
    a.dump(out/"markers"/(cell["id"]+".json"),{"id":cell["id"],"state":"STARTED_CAPTURE","model_calls":0})
    try:
        with pytest.raises(FileExistsError):a.run_cell(out,b,cell)
        assert not (out/"wire"/cell["id"]).exists()
    finally:b.close()

def test_negative_correct_recognition_low_native_execution(tmp_path):
    out=tmp_path/"study";a.init(out);b=a.CaptureBridge(out);cell=row("recognition",high=0)
    raw=response(cell,selected=1)
    try:r=a.run_cell(out,b,cell,raw)
    finally:b.close()
    assert r["status"]=="COMPLETED" and r["selected_pair"]==1 and r["read_observations_match"]
    s=spec.score(raw.decode(),spec.native_schema(a.m.REPO/"implementation/ario_planner.py"),0,host=r,arm=True)
    assert s["recognition"]=="CORRECT" and s["raw"]=="LOW" and s["accepted"] and s["verified_execution"]

def test_recovery_keeps_verified_capture_and_refuses_mutation(tmp_path):
    out=tmp_path/"study";a.init(out);b=a.CaptureBridge(out);cell=row()
    try:r=a.run_cell(out,b,cell)
    finally:b.close()
    old=a.recovered_cell(out,cell);assert old["model_calls"]==0 and old["native_status"]=="PLANNING_UNAVAILABLE"
    target=out/"wire"/cell["id"]/"llama_request.json"
    target.write_bytes(target.read_bytes()+b" ")
    with pytest.raises(ValueError,match="digest mismatch"):a.recovered_cell(out,cell)

def test_recovery_refuses_ambiguous_started(tmp_path):
    out=tmp_path/"study";a.init(out);cell=row()
    a.dump(out/"markers"/(cell["id"]+".json"),{"id":cell["id"],"state":"STARTED_CAPTURE","model_calls":0})
    with pytest.raises(ValueError,match="ambiguous"):a.recovered_cell(out,cell)

def test_future_response_preserved_before_rejection(tmp_path):
    from research.mg02 import mg022_future_cell as f
    out=tmp_path/"study";a.init(out);b=a.CaptureBridge(out);cell=row("recognition")
    try:a.run_cell(out,b,cell);w=out/"wire"/cell["id"]
    finally:b.close()
    n=(w/"native_request.json").read_bytes(); wire=(w/"llama_request.json").read_bytes()
    schema=json.loads(n)["format"]; raw=response(cell)
    dest=tmp_path/"future";dest.mkdir()
    receipt={"wire_sha256":a.m.hash_bytes(wire),"prompt_tokens":10,"tokenize_count":10}
    calls=[]
    provider=f.provider("READY_APPROVED_FOR_THIS_CELL",receipt,n,wire,lambda x:(calls.append(x),raw)[1])
    # Deliberately missing usage: exact raw survives, no completion receipt, no repeat.
    with pytest.raises(ValueError,match="actual input"):provider(dest,cell,schema,n,wire)
    assert (dest/"llama_response.raw.json").read_bytes()==raw and not (dest/"completion.json").exists()
    assert (dest/"dispatch.json").is_file() and len(calls)==1
    with pytest.raises(ValueError,match="already attempted"):provider(dest,cell,schema,n,wire)
    assert len(calls)==1
    dest2=tmp_path/"denied";dest2.mkdir()
    blocked=f.provider("NOT_READY",receipt,n,wire,lambda x:pytest.fail("dispatch forbidden"))
    with pytest.raises(ValueError,match="no approved"):blocked(dest2,cell,schema,n,wire)

def test_future_interruption_marker_no_automatic_retry(tmp_path):
    from research.mg02 import mg022_future_cell as f
    native=b"native"; wire=b"wire"
    receipt={"wire_sha256":a.m.hash_bytes(wire),"prompt_tokens":10,"tokenize_count":10}
    def interrupt(w):raise TimeoutError("synthetic interruption")
    p=f.provider("READY_APPROVED_FOR_THIS_CELL",receipt,native,wire,interrupt)
    with pytest.raises(TimeoutError):p(tmp_path,row(),{},native,wire)
    assert (tmp_path/"dispatch.json").exists() and not (tmp_path/"llama_response.raw.json").exists()
    with pytest.raises(ValueError,match="already attempted"):p(tmp_path,row(),{},native,wire)
    # Fresh process/provider also cannot overwrite a durable dispatch marker.
    q=f.provider("READY_APPROVED_FOR_THIS_CELL",receipt,native,wire,lambda w:pytest.fail("replay"))
    with pytest.raises(FileExistsError):q(tmp_path,row(),{},native,wire)

def test_native_scoring_bound_raw(tmp_path):
    from research.mg02 import mg022_score_native as scorer, mg022_future_cell as f
    cap=tmp_path/"cap";a.init(cap);b=a.CaptureBridge(cap);cell=row("recognition",high=0)
    try:a.run_cell(cap,b,cell)
    finally:b.close()
    w=cap/"wire"/cell["id"];n=(w/"native_request.json").read_bytes();wire=(w/"llama_request.json").read_bytes()
    ref=json.loads((w/"receipt.json").read_text());rec={"wire_sha256":a.m.hash_bytes(wire),"prompt_tokens":10,"tokenize_count":10}
    actual=json.loads(response(cell,selected=1));actual["usage"]={"prompt_tokens":10}
    raw=spec.js(actual).encode()
    out=tmp_path/"run";a.init(out);b=a.CaptureBridge(out)
    try:r=a.run_cell(out,b,cell,provider=f.provider("READY_APPROVED_FOR_THIS_CELL",rec,n,wire,lambda x:raw))
    finally:b.close()
    result=scorer.score_cell(out/"wire"/cell["id"],r,cell,ref,rec)
    assert result["raw"]=="LOW" and result["recognition"]=="CORRECT" and result["accepted"] and result["verified_execution"]
    bad={**ref,"native_sha256":"0"*64}
    assert scorer.score_cell(out/"wire"/cell["id"],r,cell,bad,rec)["evidence_status"]=="UNBOUND_OR_INVALID"
    assert scorer.score_cell(tmp_path/"absent",r,cell,ref,rec)["evidence_status"]=="MISSING_RAW"

def test_native_aggregate_keeps_skeleton_missing():
    import itertools
    from research.mg02 import mg022_score_native as score
    grid=list(itertools.product(range(4),range(2),range(2),range(2),range(3),range(2)))
    result=score.aggregate(grid,{})
    assert result["contrasts"]["skeleton_same_topic"]["scheduled"]==96
    assert result["contrasts"]["skeleton_same_topic"]["MISSING|MISSING"]==96
