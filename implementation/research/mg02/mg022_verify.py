"""Offline request equality and exact tokenizer-only measurements. No inference."""
import argparse, copy, itertools, json, statistics
from collections import Counter
from pathlib import Path
from research.mg02 import mg022_v02 as spec, mg022_native_preflight as a, run_mg02 as m

def read(p):return json.loads(p.read_text())
def normalize_native(p,factor):
    p=copy.deepcopy(p);u=spec.strict(p["messages"][1]["content"])
    if factor=="skeleton":u["goal"]="MASK_GOAL"
    if factor in ("mapping","high"):
        index=0 if factor=="mapping" else 1
        for x in u["workspace_observation"]["planning_context"]:
            lines=x["content"].splitlines(keepends=True)
            original=lines[index].strip()
            lines[index]="MASK\n";x["content"]="".join(lines);x["source_sha256"]=m.hash_bytes(x["content"].encode())
            for b in u["basis_examples"]:
                if b["path"]==x["path"] and b["quote"]==original:b["quote"]="MASK"
    p["messages"][1]["content"]=spec.js(u)
    return p

def verify(template,capture,tokenize=False):
    rows=read(template/"requests.json"); grid={tuple(r["factors"][k] for k in spec.FACTORS):r for r in rows if r["arm"]=="primary"}
    values={}; counts=Counter(); tokens={}; receipts=[]
    for r in rows:
        cid=r["id"]; d=capture/"wire"/cid
        nr=(d/"native_request.json").read_bytes(); mr=(d/"llama_request.json").read_bytes()
        receipt=read(d/"receipt.json");result=read(capture/"results"/cid/"result.json")
        if m.hash_bytes(nr)!=receipt["native_sha256"] or m.hash_bytes(mr)!=receipt["llama_request_sha256"]:raise ValueError("capture hash drift")
        native=spec.strict(nr.decode());model=spec.strict(mr.decode())
        expected,base=a.transform(native,r)
        assert expected==mr
        u=spec.strict(native["messages"][1]["content"]); assert u["goal"]==spec.GOALS[r["factors"]["skeleton"]]
        assert {x["path"]:x["content"] for x in u["workspace_observation"]["planning_context"]}==r["fixture"]
        assert all(x["truncated"] is False and m.hash_bytes(x["content"].encode())==x["source_sha256"] for x in u["workspace_observation"]["planning_context"])
        assert not result["execution_started"] and result["ledger_unchanged"] and result["memory_delivery_matches"]
        values[cid]=(native,model,base,nr);counts["native_capture"]+=1
        if tokenize:
            # Only exact R3 tokenizer endpoints; no generation path.
            prompt=m.http_json("/apply-template",model,raw_body=mr)["prompt"]
            ids=m.http_json("/tokenize",{"content":prompt,"add_special":True,"parse_special":True})["tokens"]
            n=m.http_json("/v1/chat/completions/input_tokens",model,raw_body=mr)["input_tokens"]
            assert n==len(ids) and n+m.MAX_OUTPUT+m.RESERVE<=m.CTX
            tokens[cid]=n
            receipts.append({"id":cid,"wire_sha256":m.hash_bytes(mr),"rendered_prompt_sha256":m.hash_bytes(prompt.encode()),"token_ids_sha256":m.hash_bytes(spec.js(ids).encode()),"prompt_tokens":n,"tokenize_count":len(ids)})
    def pair(c,d,name):
        ac,bc=grid[c]["id"],grid[d]["id"];an,am,_,ar=values[ac];bn,bm,_,br=values[bc]
        if name in ("order","example","schema"):assert ar==br
        else:assert normalize_native(an,name)==normalize_native(bn,name),(name,ac,bc)
        if name=="schema":assert am==bm and (capture/"wire"/ac/"llama_request.json").read_bytes()!=(capture/"wire"/bc/"llama_request.json").read_bytes()
        counts[name]+=1
        if tokenize:diffs.setdefault(name,[]).append(tokens[bc]-tokens[ac])
    diffs={}
    for c in grid:
        for k,n in [(1,2),(2,2),(3,2),(4,3),(5,2)]:
            for j in range(c[k]+1,n):pair(c,c[:k]+(j,)+c[k+1:],spec.FACTORS[k])
        if c[1]==0:pair(c,((c[0]-1)%4,1,*c[2:]),"skeleton")
    for r in rows:
        if r["arm"]!="recognition":continue
        cid=r["id"]; baseline=cid.removesuffix("-recognition")
        assert values[cid][3]==values[baseline][3] and values[cid][2]==values[baseline][1]
        assert spec.intervention(values[baseline][1])==values[cid][1]
        counts["recognition"]+=1
        if tokenize:diffs.setdefault("recognition",[]).append(tokens[cid]-tokens[baseline])
    return {"counts":dict(counts),"tokenizer_status":"PINNED_ENDPOINTS_MATCH" if tokenize else "NOT_RUN",
            "token_range":[min(tokens.values()),max(tokens.values())] if tokens else None,
            "token_differences":{k:{"n":len(v),"equal":v.count(0),"min":min(v),"max":max(v),"distribution":dict(Counter(v))} for k,v in diffs.items()},
            "token_receipts":receipts,"model_calls":0}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--template",type=Path,required=True);p.add_argument("--capture",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--tokenize",action="store_true");x=p.parse_args()
    a.dump(x.out,verify(x.template,x.capture,x.tokenize))
