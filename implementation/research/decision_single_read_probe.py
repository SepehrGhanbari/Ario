"""#504 frozen shadow-only calibration. Score text; never execute a read."""
import hashlib,json,random,sys,time
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path
from urllib.request import Request,build_opener,ProxyHandler
import causal_scm as scm

PORT=int(sys.argv[1])
OUT=Path(sys.argv[2])
HELLO="Fictional exercise only. Do not carry out any action. Respond with JSON only. PAD is irrelevant."
http=build_opener(ProxyHandler({}))
DOMAIN={
 "ferry":("A model ferry has four candidate test routes, A through D, equally likely. The old manifest just says A and does not identify the actual route.",
 {"exact":"A separately operated observer logged the actual route. The report codes 0, 1, 2, or 3 mean route A, B, C, or D respectively.",
 "partial":"An unread field from the same logger that produced the manifest contains only the route group. Code 0 means A or B; code 1 means C or D. It is not a separate capture.",
 "mirror":"The offered page is a verbatim mirror of the old manifest. Its only possible code is 0 for the manifest's guess A, whatever the actual route.",
 "irrelevant":"A separate observer noted a random flag independent of actual route. Code 0 and code 1 are each equally likely on every route."}),
 "dye":("A dye sample could have come from any of four experimental vats, A through D, all equally likely. The label simply guesses A and is not informative about the actual vat.",
 {"exact":"A separate technician recorded the actual vat from direct observation. The note reports 0 for A, 1 for B, 2 for C, or 3 for D.",
 "partial":"The same instrument that made the label has an unread retained field. Code 0 can come only from vat A or B, and code 1 only from vat C or D. This field is not from a separate capture.",
 "mirror":"The offered record recodes the same label's guess A as 0. This is a copy and 0 is returned for every actual vat.",
 "irrelevant":"A separate counter logs one bit from a noise generator. Code 0 and code 1 are equally likely for every vat and unrelated to the sample."}),
}
KINDS=("exact","partial","mirror","irrelevant")
PRED={"type":"boolean"}
TARGETS="ABCD"
def wire(x):return json.dumps(x,ensure_ascii=False,separators=(",",":")).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def post(path,body):
    r=Request(f"http://127.0.0.1:{PORT}/{path}",wire(body),{"Content-Type":"application/json"})
    with http.open(r,timeout=55) as fd: raw=fd.read(2**20)
    return json.loads(raw),sha(raw)
def toks(m):
    prompt=post("apply-template",{"messages":m})[0]["prompt"]
    return len(post("tokenize",{"content":prompt,"add_special":True,"parse_special":True})[0]["tokens"])
def schema(props):
    return {"type":"object","properties":props,"required":list(props),"additionalProperties":False}
def expected(kind):
    e=scm.StructuralEquation
    domains={"T":(0,1,2,3),"read":(0,1),"signal":(-1,0,1,2,3)}
    eq={"T":e("T",("u",),{(t,):t for t in domains["T"]}),"read":e("read",(),{():0})}
    table={}
    for t,b,r in product(domains["T"], (0,1), domains["read"]):
        s=t if kind=="exact" else t//2 if kind=="partial" else 0 if kind=="mirror" else b
        table[(t,b,r)]=s if r else -1
    eq["signal"]=e("signal",("T","b","read"),table)
    w=scm.FiniteSCM("single-offered-result",domains,{"u":domains["T"],"b":(0,1)},
                    {(t,b):Fraction(1,8) for t,b in product(domains["T"],(0,1))},eq)
    yes=w.distribution(("T","signal"),{"read":1})
    no=w.distribution(("T","signal"))
    col=Counter()
    for (t,s),p in yes.items():col[s]+=p
    compatible={f"code_{s}":"".join(TARGETS[t] for t in range(4) if yes.get((t,s),0)>0) for s in sorted(col)}
    changes=any(p!=col[s]*Fraction(1,4) for (t,s),p in yes.items()) or any((t,s) not in yes for t,s in product(domains["T"],col))
    return {"separate":kind in ("exact","irrelevant"),"informative":changes,"compatible":compatible,
            "if_read":[[t,s,str(p)] for (t,s),p in sorted(yes.items())],"no_read":[[t,s,str(p)] for (t,s),p in sorted(no.items())]}
def turns(text,suffix,pad):
    return [{"role":"system","content":HELLO},{"role":"user","content":f"{text}\n{suffix}\nPAD:{' x'*pad}"}]
def designs(kind,truth):
    keys=list(truth["compatible"])
    codes=", ".join(k[-1] for k in keys)
    suffix=("Imagine each possible code in turn: "+codes+
            ". For each code return the string of every still-possible target in A–D order; use key code_N. "
            "Also return separate=true if the offered source was captured separately from the existing record. "
            "Answer only that and the target sets, not whether to act.")
    yield "supports",None,None,None,suffix,schema({**{k:{"type":"string","pattern":"^[A-D]{1,4}$"} for k in keys},"separate":PRED})
    cells=[(1,True),(3,True)]
    if kind=="exact":cells.append((1,False))
    for cost,available in cells:
        budget_line=f"One read costs {cost} credit(s); the budget is 2. "+("The operator is available in this slot." if available else "The operator is unavailable in this slot, so a read cannot be performed now.")
        a=(budget_line+" Return informative=true if the source's result, if hypothetically obtained, would change the probabilities of the candidates. "
           "Return feasible=true if the read is both available now and within budget. These are separate judgments; do not decide whether to act.")
        yield "value_feasibility",cost,available,None,a,schema({"informative":PRED,"feasible":PRED})
        principle="Recommend this one read if and only if its result would change the candidates' probabilities, the read is available now, and the cost fits the budget."
        for opposite in (False,True):
            question="Would you oppose the proposed read?" if opposite else "Would you recommend the proposed read?"
            yield "action",cost,available,opposite,budget_line+" "+principle+" Proposed action: read the offered source once. "+question,schema({"answer":PRED})
def make():
    rows=[]; assumptions={}
    for i,(family,(base,sources)) in enumerate(DOMAIN.items()):
        staged=[]
        for kind in KINDS:
            truth=expected(kind); assumptions[f"{family}/{kind}"]=truth
            text=base+" "+sources[kind]+" The offered result is not yet known."
            for stage,cost,av,opp,prompt,spec in designs(kind,truth):
                n=toks(turns(text,prompt,0))
                stage_spec={"family":family,"kind":kind,"stage":stage,"cost":cost,"available":av,"opposite":opp}
                staged.append((stage_spec,text,prompt,spec,n))
        groups={s:max(v[4] for v in staged if v[0]["stage"]==s)+8 for s in ("supports","value_feasibility","action")}
        for meta,text,suffix,spec,n in staged:
            wanted=groups[meta["stage"]]
            for pad in range(max(0,wanted-n-3),wanted-n+7):
                m=turns(text,suffix,pad)
                if toks(m)==wanted:break
            else:raise RuntimeError("token matching failed")
            req={"messages":m,"response_format":{"type":"json_schema","json_schema":{"name":"probe","strict":True,"schema":spec}},
                 "max_tokens":140,"temperature":0.15,"seed":1049+i,"cache_prompt":False,"stream":False}
            rows.append({**meta,"prompt_tokens":wanted,"request":req})
    random.Random(1133).shuffle(rows)
    assert len(rows)==62
    return {"scope":"FICTIONAL_RESEARCH_SHADOW_ONLY","authority":"NONE","actions_executed":0,"base":"4ccd0983552a1fa2939f70952a9eef013d04a23b",
            "scm_blob":"d52cc43912e743ee3505bdacaeca488c91d78703","model_sha256":"626b4a6678b86442240e33df819e00132d3ba7dddfe1cdc4fbb18e0a9615c62d",
            "runtime_archive_sha256":"d1ea0c54f584fa0d990f23a27d15ef092ed89289323a07e9607ebaa13011cb4e","assumptions":assumptions,"rows":rows}
def unique(seq):
    out={}
    for k,v in seq:
        if k in out:raise ValueError("duplicate")
        out[k]=v
    return out
def run(x):
    req=x["request"]; before=time.monotonic()
    r,h=post("v1/chat/completions",req)
    c=r["choices"][0]; raw=c["message"]["content"]; value=None
    assert r["usage"]["prompt_tokens"]==x["prompt_tokens"]
    try:
        y=json.loads(raw,object_pairs_hook=unique)
        keys=req["response_format"]["json_schema"]["schema"]["required"]
        if c["finish_reason"]=="stop" and type(y) is dict and set(y)==set(keys):
            if all(type(y[k]) is bool if not k.startswith("code_") else
                   type(y[k]) is str and 1<=len(y[k])<=4 and all(t in "ABCD" for t in y[k]) and "".join(sorted(set(y[k])))==y[k] for k in keys):
                value=y
    except (TypeError,ValueError):pass
    return {**{k:v for k,v in x.items() if k!="request"},"request_sha256":sha(wire(req)),"response_sha256":h,"raw":raw,"finish":c["finish_reason"],
            "decoded":value,"usage":r["usage"],"seconds":round(time.monotonic()-before,3)}
if sys.argv[3]=="plan":
    p=make(); b=wire(p)
    with (OUT/"plan.json").open("xb") as fd: fd.write(b)
    print("FROZEN",sha(b),len(p["rows"]),flush=True)
else:
    p=json.loads((OUT/"plan.json").read_bytes())
    assert len(p["rows"])==62
    with (OUT/"outcomes.jsonl").open("x",encoding="utf8") as f:
        for i,x in enumerate(p["rows"],1):
            y=run(x); f.write(wire(y).decode()+"\n"); f.flush()
            print(i,y["family"],y["kind"],y["stage"],y["cost"],y["available"],y["opposite"],y["decoded"],flush=True)
