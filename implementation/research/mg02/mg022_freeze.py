"""Create and verify a complete pre-inference seal; never dispatch inference."""
import argparse,hashlib,json,tarfile,sys
from pathlib import Path
from research.mg02 import mg022_native_preflight as a, run_mg02 as m, r3_manifest as r

def read(p):return json.loads(p.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def freeze(root:Path,token_file:Path,model_verification:Path,server_log:Path,tests:Path):
    tokens=read(token_file);manifest=read(root/"MG022_MANIFEST.json")
    assert len(manifest)==240 and len(tokens["token_receipts"])==240 and tokens["tokenizer_status"]=="PINNED_VOCAB_ONLY_ALL_R3_SERVER_COUNTS_MATCH" and tokens["r3_parity"]=={"n":164,"matched":164}
    assert tokens["model_calls"]==0
    model_lines=model_verification.read_text()
    assert all(x in model_lines for x in (*r.MODEL_SHA,r.RUNTIME_SHA))
    log=server_log.read_text()
    # No generation route, no warmup. Token endpoints count only.
    assert "POST /v1/chat/completions " not in log
    assert "34 passed" in tests.read_text()
    evidence=root/"evidence"/"MG022_NATIVE_CAPTURE.tar.gz"
    with tarfile.open(evidence) as z:
        members=json.load(z.extractfile("MANIFEST.json"))
        assert len(z.getnames())==len(members)+1==len(set(z.getnames()))
        for k,v in members.items():
            b=z.extractfile(k).read();assert len(b)==v["size"] and m.hash_bytes(b)==v["sha256"]
        captured=json.load(z.extractfile("capture/capture_summary.json"))
    c={x["id"]:x for x in captured};t={x["id"]:x for x in tokens["token_receipts"]}
    assert set(c)==set(t)=={x["id"] for x in manifest}
    rows=[]
    for cell in manifest:
        id=cell["id"];x=c[id];y=t[id]
        assert x["llama_request_sha256"]==y["wire_sha256"] and x["model_calls"]==0
        assert y["prompt_tokens"]==y["tokenize_count"] and y["prompt_tokens"]+m.MAX_OUTPUT+m.RESERVE<=m.CTX
        rows.append({**cell,"native_request_sha256":x["native_sha256"],"model_request_sha256":x["llama_request_sha256"],"token_receipt":y})
    names=["mg022_v02.py","mg022_native_preflight.py","mg022_verify.py","mg022_future_cell.py","mg022_score_native.py","mg022_tokenizer_only.py","test_mg022_native_preflight.py","mg022_freeze.py","MG022_RUBRIC.md","MG022_FINAL_RUBRIC.md","MG022_MANIFEST.json","MG022_FINAL_ADAPTER_DIFF.patch","MG022_PREINFERENCE_HASHES.json","evidence/MG022_NATIVE_CAPTURE.tar.gz","evidence/MG022_TOKEN_COUNTS.json","evidence/MG022_MODEL_VERIFICATION.txt","evidence/MG022_TOKENIZER_SERVER.log","evidence/MG022_FINAL_OFFLINE_TESTS.txt","evidence/MG022_R3_TOKENIZER_PARITY.json","evidence/MG022_TOKENIZER_INITIAL_ESCAPE_MISMATCH.json","evidence/MG022_GGUF_CHAT_TEMPLATE.txt","evidence/MG022_FINAL_READBACK.md"]
    source_hashes={name:sha(root/name) for name in names}
    frozen={"status":"READY_PREINFERENCE_ADAPTER_ONLY_NO_AUTHORIZATION","execution_authorized":False,"study":"MG-02.2","r3_evidence_parent":"60e2f23f4810ae1233dac6275d66bee725a61a66","r3_inference_head":"51857c830c9caaddbd98c5cecf4941cc471b4bed","native_runtime_base":r.NATIVE_BASE,
       "model":{"alias":m.MODEL,"revision":"bb5d59e06d9551d752d08b292a50eb208b07ab1f","sha256":list(r.MODEL_SHA),"runtime":"llama.cpp b12644","runtime_sha256":r.RUNTIME_SHA},
       "settings":{"ctx":m.CTX,"threads":4,"gpu_layers":0,"parallel":1,"batch":256,"ubatch":128,"seed":m.SEED,"temperature":0,"top_p":1,"max_tokens":m.MAX_OUTPUT,"reserve":m.RESERVE,"cache_prompt":False,"preflight_no_warmup":True,"token_measurement":"PINNED_LLAMA_TOKENIZE_VOCAB_ONLY; reproduced all 164 archived R3 server counts"},
       "limits":{"primary":192,"recognition":48,"total":240,"inference_calls":0,"automatic_retries":0,"consecutive_transport_stop":3,
                 "future_dispatch":"separate explicit approval, verify exact frozen wire/model/runner and durable cohort before dispatch"},
       "source_hashes":source_hashes,"cells":rows}
    a.dump(root/"MG022_EXECUTION_MANIFEST.json",frozen)
    seal=sha(root/"MG022_EXECUTION_MANIFEST.json")
    a.dump(root/"MG022_FINAL_SEAL.json",{"manifest_sha256":seal,"status":frozen["status"],"model_calls":0})
    return seal

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);x=p.parse_args();root=x.root;ev=root/"evidence"
    print(freeze(root,ev/"MG022_TOKEN_COUNTS.json",ev/"MG022_MODEL_VERIFICATION.txt",ev/"MG022_TOKENIZER_SERVER.log",ev/"MG022_FINAL_OFFLINE_TESTS.txt"))
