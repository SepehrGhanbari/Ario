"""Pinned Qwen GGUF tokenizer-only fallback; no generation or model server.

Read the exact embedded GGUF chat template. Supported request shape is strictly
two messages (system,user), no tools; the pinned template's corresponding branch
renders these as ChatML with assistant generation prefix. Validate the rendering
against original archived R3 server input-token counts before applying to MG022.
"""
import argparse,hashlib,json,os,re,struct,subprocess,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from research.mg02 import run_mg02 as m, mg022_v02 as s, mg022_verify as verify

def metadata(path):
    with path.open("rb") as f:
        def num(fmt):return struct.unpack("<"+fmt,f.read(struct.calcsize("<"+fmt)))[0]
        def text():return f.read(num("Q")).decode()
        fmts={0:"B",1:"b",2:"H",3:"h",4:"I",5:"i",6:"f",7:"?",10:"Q",11:"q",12:"d"}
        def value(t):
            if t==8:return text()
            if t==9:
                typ,n=num("I"),num("Q")
                if typ in fmts:f.seek(struct.calcsize("<"+fmts[typ])*n,1)
                else:
                    for _ in range(n):value(typ)
                return None
            return num(fmts[t])
        assert f.read(4)==b"GGUF" and num("I")==3
        num("Q");count=num("Q");out={}
        for _ in range(count):
            key=text(); v=value(num("I"))
            if key.startswith("tokenizer.") and v is not None:out[key]=v
        return out

def render(req):
    assert not req.get("tools") and len(req["messages"])==2
    assert [x["role"] for x in req["messages"]]==["system","user"]
    assert all(set(x)=={"role","content"} and isinstance(x["content"],str) for x in req["messages"])
    return "".join("<|im_start|>"+x["role"]+"\n"+x["content"]+"<|im_end|>\n" for x in req["messages"])+"<|im_start|>assistant\n"

def count(req,exe,model):
    prompt=render(req);env={**os.environ,"LD_LIBRARY_PATH":str(exe.parent)}
    result=subprocess.run([str(exe),"-m",str(model),"--stdin","--ids","--offline","--no-escape"],input=prompt.encode(),capture_output=True,env=env,check=True,timeout=60)
    ids=json.loads(result.stdout)
    if not isinstance(ids,list) or not all(type(x) is int for x in ids):raise ValueError("tokenizer output invalid")
    return len(ids),m.hash_bytes(prompt.encode()),m.hash_bytes(s.js(ids).encode())

def run(template,capture,evidence,model,exe,out,workers=2):
    meta=metadata(model);chat=meta["tokenizer.chat_template"]
    assert meta["tokenizer.ggml.add_bos_token"] is False
    assert meta["tokenizer.ggml.pre"]=="qwen2"
    # The literal source is stored and hashed for review, not a guessed template.
    (out/"GGUF_CHAT_TEMPLATE.txt").write_text(chat)
    assert "{%- if add_generation_prompt %}" in chat and "messages[0]['content'] + '<|im_end|>" in chat
    def read(p):return json.loads(p.read_text())
    r3=[]
    for zpath in sorted(evidence.glob("mgR3-*-final-52859903897.zip")):
        with zipfile.ZipFile(zpath) as z:
            for name in z.namelist():
                if not name.startswith("wire/") or not name.endswith("/receipt.json"):continue
                receipt=json.loads(z.read(name)); path=name.replace("receipt.json","llama_request.json")
                if "prompt_tokens" not in receipt:continue
                raw=z.read(path)
                assert receipt["llama_request_sha256"]==m.hash_bytes(raw)
                r3.append((name,json.loads(raw),receipt["prompt_tokens"],receipt["tokenize_count"]))
    assert len(r3)==164
    def r3check(item):
        key,req,expected,expected2=item;n,pr,ids=count(req,exe,model)
        return {"id":key.split("/")[1],"expected_server":expected,"expected_tokenize":expected2,"observed":n,"rendered_prompt_sha256":pr,"token_ids_sha256":ids,"match":n==expected==expected2}
    with ThreadPoolExecutor(max_workers=workers) as pool:matches=list(pool.map(r3check,r3))
    (out/"R3_TOKENIZER_PARITY.json").write_text(s.js(matches)+"\n")
    if not all(x["match"] for x in matches):raise ValueError("archived R3 parity mismatch")
    rows=read(template/"requests.json"); receipts=[]
    def cellcheck(r):
        raw=(capture/"wire"/r["id"]/"llama_request.json").read_bytes()
        n,p,h=count(json.loads(raw),exe,model)
        assert n+m.MAX_OUTPUT+m.RESERVE<=m.CTX
        return {"id":r["id"],"wire_sha256":m.hash_bytes(raw),"rendered_prompt_sha256":p,"token_ids_sha256":h,"prompt_tokens":n,"tokenize_count":n,"measurement":"PINNED_LLAMA_TOKENIZE_VOCAB_ONLY"}
    with ThreadPoolExecutor(max_workers=workers) as pool:receipts=list(pool.map(cellcheck,rows))
    counts={x["id"]:x["prompt_tokens"] for x in receipts};grid={tuple(r["factors"][k] for k in s.FACTORS):r for r in rows if r["arm"]=="primary"}
    from collections import Counter
    diffs={}
    def pair(c,d,key):diffs.setdefault(key,[]).append(counts[grid[d]["id"]]-counts[grid[c]["id"]])
    for c in grid:
        for k,n in [(1,2),(2,2),(3,2),(4,3),(5,2)]:
            for j in range(c[k]+1,n):pair(c,c[:k]+(j,)+c[k+1:],s.FACTORS[k])
        if c[1]==0:pair(c,((c[0]-1)%4,1,*c[2:]),"skeleton")
    for r in rows:
        if r["arm"]=="recognition":diffs.setdefault("recognition",[]).append(counts[r["id"]]-counts[r["id"].removesuffix("-recognition")])
    summary=verify.verify(template,capture,False)
    summary.update(tokenizer_status="PINNED_VOCAB_ONLY_ALL_R3_SERVER_COUNTS_MATCH",r3_parity={"n":len(matches),"matched":sum(r["match"] for r in matches)},
                   template_sha256=m.hash_bytes(chat.encode()),token_range=[min(counts.values()),max(counts.values())],token_receipts=receipts,
                   token_differences={k:{"n":len(v),"equal":v.count(0),"min":min(v),"max":max(v),"distribution":dict(Counter(v))} for k,v in diffs.items()})
    (out/"MG022_TOKEN_COUNTS.json").write_text(s.js(summary)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("template","capture","evidence","model","exe","out"):p.add_argument("--"+key,required=True,type=Path)
    x=p.parse_args(); x.out.mkdir(exist_ok=False);run(x.template,x.capture,x.evidence,x.model,x.exe,x.out)
