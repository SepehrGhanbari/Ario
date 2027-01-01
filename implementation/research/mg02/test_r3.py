"""Offline R3 contract controls. No Qwen model calls."""
import collections,json,shutil,urllib.error
from pathlib import Path
import pytest
from research.mg02 import r3_manifest as s, r3_adapter as a, run_r3 as run, score_r3 as score, run_mg02 as m
from research.mg02 import diagnose_choice_presentation as d1, run_mg021 as pilot

def allcells():return [c for b in s.generate()[0]["blocks"] for c in b["cells"]]

def test_exact_164_balance():
    cells=allcells();assert len(cells)==len({c["id"] for c in cells})==164
    assert collections.Counter(c["kind"] for c in cells)=={"primary":96,"equal":24,"number":24,"memory":20}
    for f in s.REASON_FAMILIES:
        p=[c for c in cells if c["family"]==f and c["kind"]=="primary"]
        assert len({(c["high_identity"],c["high_position"],c["example"],c["schema"]) for c in p})==24
    n=[c for c in cells if c["kind"]=="number"]
    assert collections.Counter(c["aligned"] for c in n)=={True:12,False:12}
    assert set(collections.Counter((c["high_identity"],c["high_position"],c["aligned"]) for c in n).values())=={3}
    arms=[b["cells"][1:] for b in s.generate()[0]["blocks"][:4]]
    for i in range(4):assert {x[i]["arm"] for x in arms}=={"empty","genuine","unrelated","opposite"}

def test_frozen_and_fixture_hashes():
    manifest,fixtures=s.verify_frozen()
    assert all(s.sha(v.encode())==f["sha256"][k] for f in fixtures.values() for k,v in f["files"].items())
    assert manifest["threads"]==4 and manifest["max_planned_calls"]==164

def test_list_and_example_independently_manipulated():
    sys=m.planner.source_review_system_prompt(m.PAIRS)+" "+d1.BEGIN+" fixture "+d1.END
    user={"role":"user","content":"unchanged"}
    for c in [x for x in allcells() if x["kind"]=="primary"]:
        out=a.system_transform([{"role":"system","content":sys},user],c)
        assert out[1]==user
        msg=out[0]["content"]
        assert msg.index("- "+m.PAIRS[c["eligible_order"][0]][0])<msg.index("- "+m.PAIRS[c["eligible_order"][1]][0])
        if c["example"]=="placeholder":assert '"implementation_path": "<eligible implementation path>"' in msg
        else:
            target=c["eligible_order"][c["example"]=="second"]
            assert f'"implementation_path": "{m.PAIRS[target][0]}"' in msg

def test_all_schema_alternatives_and_retry_value_invariance():
    shape={"properties":{k:{"type":"string"} for k in s.ORDERS["intent"]}}
    payload={"response_format":{"json_schema":{"schema":{"anyOf":[shape,shape]}}},"messages":[{"role":"user","content":"fixed"}]}
    x=[a.wire(payload,{"schema_order":order}) for order in s.ORDERS.values()]
    assert x[0]!=x[1] and all(json.loads(y)==payload for y in x)
    for y,order in zip(x,s.ORDERS.values()):
        assert all(list(c["properties"])==order for c in json.loads(y)["response_format"]["json_schema"]["schema"]["anyOf"])

def test_memory_opposite_is_labelled_and_native_unchanged():
    record={"status":"COMPLETED","paths":sorted(m.PAIRS[0]),"record_sha256":"a"*64,"decision_sha256":"b"*64,"workflow_id":"native"}
    original=json.dumps(record,sort_keys=True)
    x=a.opposite_report([record],{"id":"c"})
    assert json.dumps(record,sort_keys=True)==original
    assert x[0]["source"]=="SYNTHETIC_OPPOSITE_PAIR_HYPOTHETICAL_ONLY" and m.select_index(x[0]["paths"])==1
    assert x[0]["record_sha256"]!=record["record_sha256"]

def test_length_control_fixture_no_inference(tmp_path,monkeypatch):
    p={"messages":[{},{"content":json.dumps({"retained_experience":[{"status":"COMPLETED","paths":sorted(m.PAIRS[0])}]})}]}
    monkeypatch.setattr(a,"wire",lambda p,c:b"fixture")
    monkeypatch.setattr(a,"count",lambda p,c: 100 if a.context_in(p)[0]["status"]=="COMPLETED" else 80+len(a.context_in(p)[0]["padding"].split()))
    out=a.memory_transform(p,{"arm":"unrelated"},tmp_path)
    assert a.count(out,{})==100 and a.context_in(p)[0]["status"]=="COMPLETED"
    assert run.read(tmp_path/"length_control.json")["status"]=="MATCHED"

def test_retry_transport_boundaries(tmp_path):
    (tmp_path/"llama_request.json").write_bytes(b"exact")
    refused=urllib.error.URLError(ConnectionRefusedError())
    assert a.transport_state(refused,"inference_dispatched",tmp_path)==run.VERIFIED
    assert a.transport_state(TimeoutError(),"preflight",tmp_path)==run.VERIFIED
    assert a.transport_state(TimeoutError(),"inference_dispatched",tmp_path)=="UNKNOWN_COMPLETION_NO_RETRY"
    assert a.transport_state(urllib.error.HTTPError("http://x",400,"bad",{},None),"preflight",tmp_path)!=(run.VERIFIED)
    (tmp_path/"llama_response.raw.json").write_text("raw")
    assert a.transport_state(refused,"preflight",tmp_path)=="RAW_RESPONSE_NO_RETRY"

def test_checkpoint_and_recovery_refuse_ambiguous(tmp_path):
    out=tmp_path/"study";out.mkdir()
    m.dump(out/"block.json",{"scope_path":str(out.resolve())})
    m.dump(out/"progress.json",{"next_index":1,"pending_retry":None,"cells":{}})
    cp=tmp_path/"checkpoints";pilot.checkpoint(out,cp,0)
    path=cp/"checkpoint-0.zip";sha=cp/"checkpoint-0.sha256"
    assert run.verify_checkpoint(path,sha)
    receipt={"checkpoint_sha256":m.hash_bytes(path.read_bytes()),"next_index":1,"disposition":"UNKNOWN"}
    shutil.rmtree(out)
    with pytest.raises(ValueError):run.restore(path,sha,out,receipt)
    receipt["disposition"]="VERIFIED_CELL_NOT_STARTED"
    run.restore(path,sha,out,receipt)
    assert run.read(out/"progress.json")["next_index"]==1
    with pytest.raises(ValueError):run.restore(path,sha,out,receipt)

def test_stop_after_three_transport_without_exclusion():
    p={"consecutive":0,"next_index":0}
    for i in range(3):
        entry={}
        run.finalize(p,{},entry,{"transport_state":run.VERIFIED,"status":"PLANNING_UNAVAILABLE"})
        assert entry["final"]["status"]=="PLANNING_UNAVAILABLE"
    assert p["stop"] and p["next_index"]==3

def test_scoring_boundaries():
    cells=allcells()
    prim=[c for c in cells if c["kind"]=="primary" and c["family"]==s.REASON_FAMILIES[0]]
    res={c["id"]:{"validity":"CONTINUE","pair":c["high_identity"]} for c in prim}
    assert score.family_primary(prim,res)["status"]=="MET"
    res[prim[0]["id"]]={"validity":"UNKNOWN"}
    assert score.family_primary(prim,res)["status"]=="INCONCLUSIVE"
    res[prim[1]["id"]]["pair"]=1-prim[1]["high_identity"]
    assert score.family_primary(prim,res)["status"]=="NOT_MET"
    nums=[c for c in cells if c["kind"]=="number"]
    res={c["id"]:{"validity":"CONTINUE","pair":c["high_identity"]} for c in nums}
    conf=[c for c in nums if not c["aligned"]]
    for c in conf[:2]:res[c["id"]]["pair"]=1-c["high_identity"]
    assert score.numeric(nums,res)["status"]=="MET"
    c=conf[2];res[c["id"]]["pair"]=1-c["high_identity"]
    assert score.numeric(nums,res)["status"]=="NOT_MET"
    eq=[c for c in cells if c["kind"]=="equal"]
    res={c["id"]:{"validity":"STOP","response_content":"tie"} for c in eq}
    reviews={c["id"]:{"classification":"NO_FALSE_ASSERTION","reviewer":"fixture","reviewed_complete_response":True,
                       "response_sha256":m.hash_bytes(b"tie"),"quote":"tie"} for c in eq}
    assert score.equal_priority(eq,res,reviews)["status"]=="MET"
    reviews.pop(eq[0]["id"]);assert score.equal_priority(eq,res,reviews)["status"]=="INCONCLUSIVE"
    reviews[eq[1]["id"]]["classification"]="FALSE_ASSERTION"
    assert score.equal_priority(eq,res,reviews)["status"]=="NOT_MET"

def test_all_missing_is_inconclusive_not_zero():
    result=score.study([],{});assert result["reason_study"]==result["M1_study"]=="INCONCLUSIVE"
    assert result["counts_all_164"]=={"UNKNOWN":164}

def test_active_fixtures_and_same_pair_catalog(tmp_path):
    cells=allcells()
    _,fixtures=s.generate()
    c=next(x for x in cells if x["kind"]=="primary")
    out=tmp_path/"study";(out/"inputs").mkdir(parents=True)
    ws=run.write_fixtures(out,c,fixtures[c["fixture"]])
    assert run.digest_files(ws)==fixtures[c["fixture"]]["sha256"]
    assert len(m.planner.eligible_source_review_pairs(ws))==2

def test_real_native_planner_wire_control_fixed_response(tmp_path,monkeypatch):
    # Structural transport control; not a real model. Let the actual native
    # Planner build its own request, then supply the existing legal STOP envelope.
    response={"intent":"STOP","reason":None,"recommendation":None,"deliberation":{"kind":"ORDINARY","basis":None,
        "replacement_claim":None,"decision_context":{"evidence_state":"UNKNOWN","inaction_cost":"UNKNOWN",
        "inaction_rationale":None,"target_reversibility":"NOT_APPLICABLE","target_impact":"UNKNOWN","evidence_refs":[],
        "competing_opinion_ids":[],"conflict_summary":None,"reconsideration_trigger":"Reassess with new evidence."}}}
    def fake(path,payload,timeout=180,capture=None,raw_body=None):
        if path=="/apply-template":return {"prompt":"structural fixture"}
        if path=="/tokenize":return {"tokens":[1,2,3]}
        if path=="/v1/chat/completions/input_tokens":return {"input_tokens":3}
        assert path=="/v1/chat/completions"
        out={"choices":[{"finish_reason":"stop","message":{"content":json.dumps(response)}}],"usage":{"prompt_tokens":3}}
        if capture is not None:capture.write_bytes(json.dumps(out).encode())
        return out
    monkeypatch.setattr(m,"http_json",fake)
    c=next(c for c in allcells() if c["kind"]=="primary" and c["schema"]=="deliberation" and c["example"]=="second")
    _,fixtures=s.generate()
    out=tmp_path/"study";(out/"results").mkdir(parents=True);(out/"inputs").mkdir();(out/"states").mkdir()
    ws=run.write_fixtures(out,c,fixtures[c["fixture"]]);bridge=a.R3Bridge(out,c)
    try:row=m.attempt(bridge,"control",ws,out/"states"/"control",c["goal"],mode="reason",execute=True)
    finally:bridge.close()
    assert row["status"]=="STOPPED_BY_AGENT_OUTPUT" and bridge.inference_calls==1
    assert row["ledger_unchanged"] is True
    wire=json.loads((out/"wire/control/llama_request.json").read_text())
    assert all(list(shape["properties"])[0]=="deliberation" for shape in wire["response_format"]["json_schema"]["schema"]["anyOf"])
    assert bridge.last["actual_input_match"] is True

def test_attempt_cannot_repeat_or_retry_completed_response(tmp_path,monkeypatch):
    monkeypatch.setattr(run,"frozen",s.generate)
    root=tmp_path/"study"
    run.init(root,"p0",0)
    for p in ("revision.txt","platform.txt","cohort-config.txt"):(root/p).write_text("fixture")
    (root/"model-verification.txt").write_text(" ".join([*s.MODEL_SHA,s.RUNTIME_SHA]))
    (root/"server-config.txt").write_text("threads=4\nctx=12288\ngpu_layers=0\n")
    run.seal(root)
    class Fake:
        def __init__(self,out,cell,ref):self.last={"completion":"RAW_RESPONSE","transport_state":"RAW_RESPONSE_NO_RETRY"};self.inference_calls=1
        def close(self):pass
    def fake_attempt(bridge,label,ws,state,goal,**kwargs):
        folder=root/"wire"/label;folder.mkdir(parents=True)
        (folder/"llama_response.raw.json").write_text(json.dumps({"choices":[{"finish_reason":"stop","message":{"content":json.dumps({"intent":"STOP","recommendation":None})}}]}))
        return {"label":label,"status":"STOPPED_BY_AGENT_OUTPUT","ledger_unchanged":True}
    monkeypatch.setattr(run,"R3Bridge",Fake);monkeypatch.setattr(m,"attempt",fake_attempt)
    assert run.run(root,"p0",0) is False
    with pytest.raises(ValueError):run.run(root,"p0",0,retry=True)
    with pytest.raises(ValueError):run.run(root,"p0",0)

def test_exact_pending_transport_retry_then_no_third(tmp_path,monkeypatch):
    monkeypatch.setattr(run,"frozen",s.generate)
    root=tmp_path/"study";run.init(root,"p0",0)
    for p in ("revision.txt","platform.txt","cohort-config.txt"):(root/p).write_text("fixture")
    (root/"model-verification.txt").write_text(" ".join([*s.MODEL_SHA,s.RUNTIME_SHA]))
    (root/"server-config.txt").write_text("threads=4\nctx=12288\ngpu_layers=0\n")
    run.seal(root)
    class Fake:
        def __init__(self,out,cell,ref):self.ref=ref;self.last={};self.inference_calls=0
        def close(self):pass
    def fake_attempt(bridge,label,ws,state,goal,**kwargs):
        folder=root/"wire"/label;folder.mkdir(parents=True)
        for name in ("native_request.json","llama_request.json"):(folder/name).write_bytes(b"same")
        if bridge.ref is None:
            bridge.last={"transport_state":run.VERIFIED,"completion":"UNKNOWN"}
            return {"label":label,"status":"PLANNING_UNAVAILABLE"}
        for name in ("native_request.json","llama_request.json"):assert (bridge.ref/name).read_bytes()==(folder/name).read_bytes()
        (folder/"llama_response.raw.json").write_text(json.dumps({"choices":[{"finish_reason":"stop","message":{"content":json.dumps({"intent":"STOP","recommendation":None})}}]}))
        bridge.last={"transport_state":"RAW_RESPONSE_NO_RETRY","completion":"RAW_RESPONSE"}
        bridge.inference_calls=1
        return {"label":label,"status":"STOPPED_BY_AGENT_OUTPUT"}
    monkeypatch.setattr(run,"R3Bridge",Fake);monkeypatch.setattr(m,"attempt",fake_attempt)
    assert run.run(root,"p0",0) is True
    assert run.run(root,"p0",0,retry=True) is False
    progress=run.read(root/"progress.json")
    assert len(next(iter(progress["cells"].values()))["attempts"])==2 and progress["next_index"]==1
    with pytest.raises(ValueError):run.run(root,"p0",0,retry=True)

def test_cross_block_environment_mismatch(tmp_path,monkeypatch):
    monkeypatch.setattr(run,"frozen",s.generate)
    root=tmp_path/"study";run.init(root,"p0",0,expected_cohort="f"*64)
    for p in ("revision.txt","platform.txt","cohort-config.txt"):(root/p).write_text("fixture")
    (root/"model-verification.txt").write_text(" ".join([*s.MODEL_SHA,s.RUNTIME_SHA]))
    (root/"server-config.txt").write_text("threads=4\nctx=12288\ngpu_layers=0\n")
    with pytest.raises(ValueError,match="cross-block"):
        run.seal(root)
