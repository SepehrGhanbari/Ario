"""Offline durability controls of the actual native transport seam."""
import json
from pathlib import Path
from unittest.mock import patch
import pytest
from research.mg02 import mg022_durable as d, mg022_live_gate as g

CTX={"mode":"synthetic","run_id":"123","revision":"a"*40}
@pytest.fixture(scope="session")
def frozen():return g.frozen()
def setup(tmp_path,frozen):
    root=tmp_path/"cohort";d.init(root,CTX,0,verified=frozen);return root

def publish(index,kind,raw,ctx=CTX):
    outer=d.zip_bytes({"bundle.zip":raw});aid=index*2+(1 if kind=="claim" else 2)
    meta={"id":aid,"name":d.name(ctx,index,kind),"expired":False,"digest":"sha256:"+d.sha(outer),"size_in_bytes":len(outer),"workflow_run":{"id":int(ctx["run_id"]),"head_sha":ctx["revision"]}}
    with patch.object(d,"api",return_value=meta),patch.object(d,"get_bytes",return_value=outer):
        return d.remote(ctx,index,kind,aid,meta["digest"],"test-token")
def complete(root,index):
    claim=d.claim(root,index);r,cr=publish(index,"claim",claim);result=d.send(root,index,r,cr)
    rr,receipt=publish(index,"result",result);d.ack(root,index,rr,receipt)
    return result
def test_schedule():
    assert [i for block in d.schedule() for i in block]==list(range(240))
    assert len(d.schedule())==24 and all(len(b)==10 for b in d.schedule())
def test_live_denied(tmp_path,frozen):
    with pytest.raises(ValueError,match="DISABLED"):d.init(tmp_path/"no",{**CTX,"mode":"live"},0,verified=frozen)
    assert not (tmp_path/"no").exists()
def test_actual_native_and_remote_readback(tmp_path,frozen):
    root=setup(tmp_path,frozen)
    result=complete(root,0)
    assert d.score_bundle(CTX,0,result)[1]=="STOPPED_BY_AGENT_OUTPUT"
    result=complete(root,1)
    assert d.score_bundle(CTX,1,result)[1]=="COMPLETED"
    with pytest.raises((ValueError,FileExistsError)):d.claim(root,1)
def test_claim_then_interruption(tmp_path,frozen):
    root=setup(tmp_path,frozen);claim=d.claim(root,0)
    r,receipt=publish(0,"claim",claim)
    def timeout(w):raise TimeoutError("synthetic unknown transport")
    result=d.send(root,0,r,receipt,transport=timeout)
    rr,ack=publish(0,"result",result)
    with pytest.raises(ValueError,match="unknown completion"):d.ack(root,0,rr,ack)
    with pytest.raises((ValueError,FileExistsError)):d.send(root,0,r,receipt,transport=timeout)
    with pytest.raises((ValueError,FileNotFoundError)):d.claim(root,1)
def test_upload_interruption_recovery(tmp_path,frozen):
    root=setup(tmp_path,frozen);claim=d.claim(root,0);r,cr=publish(0,"claim",claim)
    result=d.send(root,0,r,cr);rr,receipt=publish(0,"result",result)
    with pytest.raises(FileNotFoundError):d.claim(root,1)
    # Recreate completely fresh local state. Recover verified remote evidence,
    # not a new provider call. The next index may advance only after ack.
    fresh=tmp_path/"fresh";d.init(fresh,CTX,0,verified=frozen)
    d.recover(fresh,0,r,cr,rr,receipt)
    assert (fresh/"acks/0.json").is_file() and not (fresh/"stage/0").exists()
    with pytest.raises((ValueError,FileExistsError)):d.claim(fresh,0)
    d.claim(fresh,1)

def test_fresh_runner_cannot_reuse_remote_claim(tmp_path,frozen):
    first=setup(tmp_path,frozen);r,cr=publish(0,"claim",d.claim(first,0))
    fresh=tmp_path/"fresh";d.init(fresh,CTX,0,verified=frozen)
    assert d.claim(fresh,0)!=r
    with pytest.raises(ValueError,match="claim mismatch"):d.send(fresh,0,r,cr)
    assert not (fresh/"sent/0.json").exists()
def test_corrupt_receipts(tmp_path,frozen):
    root=setup(tmp_path,frozen);claim=d.claim(root,0);r,cr=publish(0,"claim",claim)
    with pytest.raises(ValueError,match="claim mismatch"):d.send(root,0,r,{**cr,"bundle_sha256":"0"*64})
    assert not (root/"sent/0.json").exists()
    result=d.send(root,0,r,cr);rr,receipt=publish(0,"result",result)
    with pytest.raises(ValueError,match="digest mismatch"):d.ack(root,0,rr+b"x",receipt)
    assert not (root/"acks/0.json").exists()
    d.ack(root,0,rr,receipt)
def test_archive_outer_and_scope_negative():
    raw=d.zip_bytes({"bundle.zip":b"hello"})
    v={"id":1,"name":d.name(CTX,0,"claim"),"expired":False,"digest":"sha256:"+d.sha(raw),"size_in_bytes":len(raw),"workflow_run":{"id":123,"head_sha":"a"*40}}
    with patch.object(d,"api",return_value=v),patch.object(d,"get_bytes",return_value=raw+b"x"):
        with pytest.raises(ValueError,match="digest/size"):d.remote(CTX,0,"claim",1,v["digest"],"t")
    with patch.object(d,"api",return_value={**v,"workflow_run":{"id":124,"head_sha":"a"*40}}):
        with pytest.raises(ValueError,match="identity"):d.remote(CTX,0,"claim",1,v["digest"],"t")
def test_missing_padded_aggregation(tmp_path,frozen):
    root=setup(tmp_path,frozen);a=complete(root,0);r=d.aggregate(CTX,{0:a})
    assert r["scheduled"]==240 and r["received"]==1 and r["host_counts"]["MISSING"]==239
    assert sum(r["scores"]["primary"].values())==192 and r["scores"]["recognition"]["scheduled"]==48

def test_failed_block_partial_remote_aggregate_no_replay(tmp_path,frozen,monkeypatch):
    # Simulate a block failing after ten terminal cells and a claim for cell 10.
    # The collector sees only immutable remote artifacts; it never invokes send.
    root=setup(tmp_path,frozen);remote_rows=[];remote_payloads={};next_id=1000
    def add(kind,index,raw,receipt):
        nonlocal next_id
        aid=next_id;next_id+=1
        name=d.name(CTX,index,kind)
        meta={"id":aid,"name":name,"expired":False,"digest":"sha256:"+d.sha(raw),
              "size_in_bytes":len(raw),"workflow_run":{"id":123,"head_sha":CTX["revision"]}}
        remote_payloads[aid]=(raw,receipt);remote_rows.append(meta)
        return meta,receipt
    for index in range(10):
        claim=d.claim(root,index)
        claim_meta,claim_receipt=add("claim",index,claim,{"bundle_sha256":d.sha(claim)})
        result=d.send(root,index,claim,claim_receipt)
        add("result",index,result,{"bundle_sha256":d.sha(result)})
        d.ack(root,index,result,{"bundle_sha256":d.sha(result)})
    # Cell 10 has a remotely visible claim but no result: completion is unknown.
    claim10=d.claim(root,10)
    add("claim",10,claim10,{"bundle_sha256":d.sha(claim10)})
    monkeypatch.setattr(d,"list_run",lambda ctx,token:remote_rows)
    monkeypatch.setattr(d,"remote",lambda ctx,index,kind,artifact_id,digest,token,listing=None:remote_payloads[artifact_id])
    result=d.collect(CTX,"test-token")
    assert result["scheduled"]==240 and result["received"]==10
    assert result["host_counts"]["UNKNOWN_COMPLETION"]==1
    assert result["host_counts"]["UNSTARTED_OR_UNKNOWN"]==229
    assert sum(result["host_counts"].values())==240
    assert len(result["missing"])==230
    assert result["cells"][10]["host"]=="UNKNOWN_COMPLETION"
    assert sum(result["scores"]["primary"].values())==192
    assert result["scores"]["recognition"]["scheduled"]==48
    # A claimed/unknown cell cannot be reclaimed, and its successor cannot advance.
    with pytest.raises((ValueError,FileExistsError)):d.claim(root,10)
    with pytest.raises((ValueError,FileNotFoundError)):d.claim(root,11)
    assert not (root/"sent"/"10.json").exists()
    assert not (root/"acks"/"10.json").exists()

def sweep(root):
    """All 240 frozen cells, actual native Runtime and verified simulated artifact
    ZIPs; no Qwen calls. Remote CI separately exercises real artifact service."""
    root.mkdir();frozen=g.frozen();bundles={}
    for b,indices in enumerate(d.schedule()):
        state=root/str(b);d.init(state,CTX,b,verified=frozen)
        for i in indices:bundles[i]=complete(state,i)
        assert d.seal(state)
    r=d.aggregate(CTX,bundles)
    assert r["scheduled"]==r["received"]==240 and sum(r["host_counts"].values())==240
    assert sum(r["scores"]["primary"].values())==192 and r["scores"]["recognition"]["scheduled"]==48
    d.write(root/"synthetic-full-cohort.json",r)
    print("FULL SYNTHETIC COHORT",r["host_counts"],"zero actual generation")
if __name__=="__main__":
    import sys
    sweep(Path(sys.argv[1]))
