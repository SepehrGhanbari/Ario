"""Failure-boundary regression around the frozen MG-02.2 remote collector."""
from research.mg02 import mg022_durable as d, mg022_live_gate as g
from research.mg02.mg022_partial_aggregate import collect

CTX={"mode":"synthetic","run_id":"123","revision":"a"*40}

def test_partial_remote_aggregate_after_ten_terminal_cells_and_unknown_claim(tmp_path,monkeypatch):
    frozen=g.frozen()
    # This test isolates synthetic aggregation. The separate live-driver freeze
    # gate is intentionally not exercised here; its drift remains a separate blocker.
    monkeypatch.setattr(d,"verify_driver_freeze",lambda:None)
    root0=tmp_path/"block0";d.init(root0,CTX,0,verified=frozen)
    root1=tmp_path/"block1";d.init(root1,CTX,1,verified=frozen)
    remote_rows=[];payloads={};next_id=1000
    def publish(kind,index,raw):
        nonlocal next_id
        aid=next_id;next_id+=1
        receipt={"bundle_sha256":d.sha(raw)}
        meta={"id":aid,"name":d.name(CTX,index,kind),"expired":False,
              "digest":"sha256:"+d.sha(raw),"size_in_bytes":len(raw),
              "workflow_run":{"id":123,"head_sha":CTX["revision"]}}
        payloads[aid]=(raw,receipt);remote_rows.append(meta)
        return receipt
    for index in range(10):
        claim=d.claim(root0,index);cr=publish("claim",index,claim)
        result=d.send(root0,index,claim,cr);publish("result",index,result)
        d.ack(root0,index,result,{"bundle_sha256":d.sha(result)})
    # The next block has a durable remote claim, but no result artifact.
    claim10=d.claim(root1,10);publish("claim",10,claim)
    monkeypatch.setattr(d,"list_run",lambda ctx,token:remote_rows)
    monkeypatch.setattr(d,"remote",lambda ctx,index,kind,artifact_id,digest,token,listing=None:payloads[artifact_id])
    def forbidden_reexecution(*args,**kwargs):
        raise AssertionError("collector attempted provider dispatch/re-execution")
    monkeypatch.setattr(d,"send",forbidden_reexecution)
    result=collect(CTX,"test-token")
    assert result["scheduled"]==240 and result["received"]==10
    assert result["host_counts"]["UNKNOWN_COMPLETION"]==1
    assert result["host_counts"]["UNSTARTED_OR_UNKNOWN"]==229
    assert sum(result["host_counts"].values())==240
    assert len(result["missing"])==230
    assert result["cells"][10]["host"]=="UNKNOWN_COMPLETION"
    assert sum(result["scores"]["primary"].values())==192
    assert result["scores"]["recognition"]["scheduled"]==48
    assert not (root1/"sent/10.json").exists()
    assert not (root1/"acks/10.json").exists()
