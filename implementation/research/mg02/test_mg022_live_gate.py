"""Readiness and driver negative controls; no Qwen calls, no remote transport."""
import json
from pathlib import Path
import pytest
from research.mg02 import mg022_live_gate as g, mg022_cohort as c, mg022_native_preflight as a, mg022_v02 as spec
from research.mg02.test_mg022_native_preflight import response

@pytest.fixture(scope="module")
def freeze():
    return g.frozen()

def test_frozen_archive_complete(freeze):
    manifest, rows, data=freeze
    assert len(rows)==240 and len({r["model_request_sha256"] for r in manifest["cells"]})==240
    assert len({r["native_request_sha256"] for r in manifest["cells"]})==16
    assert manifest["execution_authorized"] is False

@pytest.mark.parametrize("path",["/v1/chat/completions","/completion","/completions","http://example.com","/props?x=1"])
def test_readiness_routes_closed(path):
    with pytest.raises(ValueError,match="forbidden"):g.request(path,b"{}")

def token_fixture():
    wire=b'{"hello":"world"}'
    prompt="fixture";ids=[1,2,3]
    receipt={"id":"cell","wire_sha256":g.sha(wire),"rendered_prompt_sha256":g.sha(prompt.encode()),"token_ids_sha256":g.sha(spec.js(ids).encode()),"prompt_tokens":3,"tokenize_count":3}
    cell={"id":"cell","model_request_sha256":g.sha(wire),"token_receipt":receipt}
    def get(path,body):
        if path=="/apply-template":
            assert body==wire;return {"prompt":prompt}
        if path=="/tokenize":
            assert json.loads(body)=={"content":prompt,"add_special":True,"parse_special":True};return {"tokens":ids}
        assert path=="/v1/chat/completions/input_tokens" and body==wire
        return {"input_tokens":3}
    return cell,wire,get,receipt

def test_token_parity_and_drift():
    cell,wire,get,expected=token_fixture()
    assert g.measure(cell,wire,get)==expected
    with pytest.raises(ValueError,match="wire mismatch"):g.measure(cell,wire+b" ",get)
    for path,change in [("/apply-template",{"prompt":"different"}),("/tokenize",{"tokens":[3,2,1]}),("/v1/chat/completions/input_tokens",{"input_tokens":4})]:
        with pytest.raises((ValueError,AssertionError)):g.measure(cell,wire,lambda p,b:change if p==path else get(p,b))

def test_server_context_control(freeze):
    manifest,*_=freeze
    props={"model_alias":manifest["model"]["alias"],"total_slots":1,"default_generation_settings":{"n_ctx":12288},"chat_template":g.lexer_template((g.ROOT/"evidence/MG022_GGUF_CHAT_TEMPLATE.txt").read_bytes()).decode()}
    def get(p):return {"status":"ok"} if p=="/health" else props
    assert g.check_props(manifest,get)[1]==props
    props["chat_template"]+="x"
    with pytest.raises(ValueError,match="template differs"):g.check_props(manifest,get)
    props["chat_template"]=props["chat_template"][:-1]
    props["default_generation_settings"]["n_ctx"]=4096
    with pytest.raises(ValueError,match="context drift"):g.check_props(manifest,get)

def test_pinned_lexer_transform():
    assert g.lexer_template(b"a\r\nb\r c\n\n")==b"a\nb\n c\n"
    assert g.lexer_template(b"a\n ")==b"a\n "
    assert g.lexer_template(b"a\r")==b"a\n"


def setup_cohort(tmp_path,freeze,monkeypatch,*,interrupt=False,bad_usage=False,deny=False,ack=True,recognition=False):
    manifest,rows,data=freeze
    # Full frozen cohort, exercise the first two cells only (primary and recognition).
    receipts=[{k:v for k,v in r["token_receipt"].items() if k!="measurement"} for r in manifest["cells"]]
    live={"status":g.BLOCKED,"manifest_sha256":g.FROZEN_SHA,"inference_calls":0,"matched":240,"receipts":receipts}
    calls=[];public=[]
    monkeypatch.setattr(c,"AUTHORIZATION",None if deny else "SYNTHETIC_CONTROL_ONLY")
    def transport(wire):
        ix=len(calls);calls.append(wire)
        if interrupt:raise TimeoutError("synthetic interruption")
        raw=json.loads(response(rows[ix],selected=rows[ix]["factors"]["high"]))
        raw["usage"]={"prompt_tokens":receipts[ix]["prompt_tokens"]+(1 if bad_usage else 0)}
        return spec.js(raw).encode()
    def publish(out,cid,files,digest):
        public.append((cid,digest))
        assert (out/"wire"/cid/"llama_response.raw.json").is_file()
        return digest if ack else "wrong"
    def new():
        return c.Cohort(tmp_path/"run",manifest,rows,data,"SYNTHETIC_CONTROL_ONLY",live,transport,publish,
                        lambda evidence,digest:evidence==digest,probe=lambda cell,wire:receipts[next(i for i,r in enumerate(rows) if r["id"]==cell["id"])])
    return new,calls,public,rows

def test_denied_never_dispatches(tmp_path,freeze,monkeypatch):
    new,calls,*_=setup_cohort(tmp_path,freeze,monkeypatch,deny=True)
    with pytest.raises(ValueError,match="not authorized"):new()
    assert not calls and not (tmp_path/"run").exists()

def test_two_native_cells_and_restart(tmp_path,freeze,monkeypatch):
    new,calls,public,rows=setup_cohort(tmp_path,freeze,monkeypatch)
    a1=new();r=a1.advance()
    assert r["status"]=="COMPLETED" and r["read_event_count"]==2
    assert r["provenance"]["valid"]=="LOCAL_BYTES_AND_NATIVE_REPLAY" and len(public)==1
    a2=new();assert a2.next_index()==1
    r=a2.advance();assert r["status"]=="COMPLETED" and len(calls)==len(public)==2
    assert a2.next_index()==2 and len(calls)==2

@pytest.mark.parametrize("kind",["interrupt","usage","publication"])
def test_fail_closed_restart(tmp_path,freeze,monkeypatch,kind):
    new,calls,public,rows=setup_cohort(tmp_path,freeze,monkeypatch,interrupt=kind=="interrupt",bad_usage=kind=="usage",ack=kind!="publication")
    a1=new()
    with pytest.raises(ValueError):a1.advance()
    assert len(calls)==1
    with pytest.raises(ValueError,match="ambiguous"):new().advance()
    assert len(calls)==1
    d=tmp_path/"run"/"wire"/rows[0]["id"]
    assert (d/"dispatch.json").exists()
    assert (d/"llama_response.raw.json").exists()==(kind!="interrupt")

def test_tamper_and_locked_session(tmp_path,freeze,monkeypatch):
    new,calls,public,rows=setup_cohort(tmp_path,freeze,monkeypatch)
    driver=new();driver.advance()
    (driver.out/"advance.lock").write_text("interrupted")
    with pytest.raises(FileExistsError):new().advance()
    (driver.out/"advance.lock").unlink()
    raw=driver.out/"wire"/rows[0]["id"]/"llama_response.raw.json"
    raw.write_bytes(raw.read_bytes()+b" ")
    with pytest.raises(ValueError,match="evidence changed"):new().advance()
    assert len(calls)==1
