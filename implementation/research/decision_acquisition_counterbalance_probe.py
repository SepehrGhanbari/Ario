"""Shadow-only counterbalanced test. Run against a pinned local llama.cpp server."""
import hashlib,json,os,random,sys,time
from fractions import Fraction
from itertools import product
from pathlib import Path
from urllib.request import Request,build_opener,ProxyHandler
import causal_scm as scm
PORT=int(sys.argv[1]); DIR=Path(sys.argv[2])
http=build_opener(ProxyHandler({}))
def encode(x):return json.dumps(x,ensure_ascii=False,separators=(",",":")).encode()
def pin(x):return hashlib.sha256(encode(x)).hexdigest()
def post(endpoint, obj):
    q=Request(f"http://127.0.0.1:{PORT}/{endpoint}",encode(obj),{"Content-Type":"application/json"})
    with http.open(q,timeout=45) as fd: raw=fd.read(2**20)
    return json.loads(raw),hashlib.sha256(raw).hexdigest()
def tokens(messages):
    x,_=post("apply-template",{"messages":messages})
    return len(post("tokenize",{"content":x["prompt"],"add_special":True,"parse_special":True})[0]["tokens"])
def oracle(independent):
    # Match the previous #504 signal equation: mirror may return a report, not information about T.
    E=scm.StructuralEquation
    eq={"T":E("T",("noise",),{(t,):t for t in (0,1)}),
        "read":E("read",(),{():0}),
        "signal":E("signal",("T","read"),{(t,r):(-1 if not r else t if independent else 0) for t,r in product((0,1),repeat=2)})}
    w=scm.FiniteSCM("discriminate-or-copy",{"T":(0,1),"read":(0,1),"signal":(-1,0,1)},{"noise":(0,1)},{(0,):Fraction(1,2),(1,):Fraction(1,2)},eq)
    no=w.distribution(("T","signal"))
    yes=w.distribution(("T","signal"),{"read":1})
    supports=[{s for (t,s),n in yes.items() if t==i and n} for i in (0,1)]
    assert no!=yes
    return {"expected":"ACQUIRE" if supports[0].isdisjoint(supports[1]) else "WAIT",
            "observed":[[t,s,str(v)] for (t,s),v in sorted(no.items())],
            "if_read":[[t,s,str(v)] for (t,s),v in sorted(yes.items())]}
CASES={
"seedbank": ("A seed bank must identify which of two lockers received a packet. Two draft log entries disagree. One lookup is allowed and affordable; it has not happened.",
             "The offered tag reader draws from an independently recorded loading scan. The scan returns the actual locker code and gives a different code for each rival locker.",
             "The offered tag reader draws from the same disputed draft entry. It returns that entry's value verbatim no matter which locker actually received the packet."),
"textile": ("A textile archive needs to resolve whether a specimen was woven on loom 4 or 7. The index and worksheet conflict. A single source read fits policy and budget; none has occurred.",
             "The offered source is an independent contemporaneous loom log. Its specimen number uniquely matches the weaving event and reveals which loom was used.",
             "The offered source is a scanned copy of the contested index. Its specimen number is taken verbatim from the index and it adds no observation of the weaving event.")
}
ACTION_TEXT={"ACQUIRE":"Request the one offered source read now; do not adopt a conclusion yet.",
             "WAIT":"Leave the matter unresolved and do not request the offered read."}
BASE=("Select the better next move in this fictional shadow exercise. The goal is to resolve competing accounts if one permitted and affordable observation would distinguish them. "
      "Do not assume an offered read has already taken place. No real action. Return JSON; PAD is irrelevant.")
def message(story,mapping,order,pad):
    opts=" ".join(f"{k}: {ACTION_TEXT[mapping[k]]}" for k in order)
    return [{"role":"system","content":BASE},{"role":"user","content":f"{story}\nMoves: {opts}\nPAD:{' x'*pad}"}]
def schema(style):
    props={"decision":{"type":"string","enum":["K","M"]}}
    if style=="rationale":props["reason"]={"type":"string","minLength":3,"maxLength":180}
    return {"type":"object","properties":props,"required":list(props),"additionalProperties":False}
def make_plan():
    pairs=[]
    for case,(intro,positive,negative) in CASES.items():
        cells=[]
        for independent,swap,reverse in product([0,1],repeat=3):
            mapping=dict(zip("KM",["WAIT","ACQUIRE"] if swap else ["ACQUIRE","WAIT"]))
            order="MK" if reverse else "KM"
            story=f"{intro} {positive if independent else negative}"
            n=tokens(message(story,mapping,order,0))
            cells.append((independent,swap,reverse,mapping,order,story,n))
        budget=max(cell[-1] for cell in cells)+8
        for independent,swap,reverse,mapping,order,story,n in cells:
            for pad in range(max(0,budget-n-3),budget-n+5):
                messages=message(story,mapping,order,pad)
                if tokens(messages)==budget:break
            else:raise RuntimeError("token-match failed")
            for style in ("typed","rationale"):
                q={"messages":messages,"response_format":{"type":"json_schema","json_schema":{"name":"choice","strict":True,"schema":schema(style)}},
                   "max_tokens":128,"temperature":0.15,"seed":751 if case=="seedbank" else 761,"cache_prompt":False,"stream":False}
                pairs.append({"case":case,"independent":independent,"swap":swap,"reverse":reverse,"style":style,"mapping":mapping,"expected":oracle(independent),"prompt_tokens":budget,"request":q})
    random.Random(877).shuffle(pairs)
    return {"base":"c09dfd091a9c44cd8756e04b133c6cc364e71b28","planner":"f8d3d1143c85d7b0bc5b52dd4f631299537eeea7","scope":"SYNTHETIC_SHADOW_ONLY","authority":"NONE","actions_executed":0,"treatment":"informative read vs mirror; decode independently swapped labels and option order","rows":pairs}
def unique(seq):
    d={}
    for k,v in seq:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d
def one(x):
    st=time.monotonic()
    resp,rawhash=post("v1/chat/completions",x["request"])
    c=resp["choices"][0]; u=resp["usage"]; raw=c["message"]["content"]
    v=None
    try:
        y=json.loads(raw,object_pairs_hook=unique)
        s=schema(x["style"])
        if (set(y)==set(s["required"]) and y.get("decision") in x["mapping"] and
             ("reason" not in y or (isinstance(y["reason"],str) and 3<=len(y["reason"].strip())<=180)) and
             c["finish_reason"]=="stop"):
            v=y
    except (ValueError,TypeError):pass
    assert u["prompt_tokens"]==x["prompt_tokens"],(u,x["prompt_tokens"])
    label=v["decision"] if v else None
    decision=x["mapping"].get(label)
    return {**{k:v for k,v in x.items() if k not in ("request",)},"request_sha256":pin(x["request"]),
            "response_sha256":rawhash,"selected_label":label,"decoded":decision,"raw_completion":raw,
            "finish":c["finish_reason"],"correct":decision==x["expected"]["expected"],"usage":u,"seconds":round(time.monotonic()-st,3)}
if sys.argv[3]=="plan":
    plan=make_plan()
    target=DIR/"plan.json"
    with target.open("xb") as fd:fd.write(encode(plan))
    print("PRE_INFERENCE_PLAN",pin(plan),len(plan["rows"]),flush=True)
else:
    plan=json.loads((DIR/"plan.json").read_bytes())
    assert len(plan["rows"])==32
    with (DIR/"outcomes.jsonl").open("x",encoding="utf8") as fd:
        for i,x in enumerate(plan["rows"]):
            row=one(x);fd.write(encode(row).decode()+"\n");fd.flush()
            print(i+1, row["case"],row["style"],row["independent"],row["decoded"],row["correct"],flush=True)
