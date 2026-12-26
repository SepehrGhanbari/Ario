"""Exploratory exact rerender: action policy wording only, with matched tokens."""
import copy,hashlib,json,sys,time
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
p=Path(".")
PORT=int(sys.argv[1])
old="Choose the better next step under this rule: spend only if the offered information could narrow the possible origins and costs no more than 2 credits."
new="Request the read if and only if it would narrow the possible origins and costs at most 2 credits. Otherwise choose not to read."
def wire(v):return json.dumps(v,ensure_ascii=False,separators=(",",":")).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
http=build_opener(ProxyHandler({}))
def post(url,p):
    with http.open(Request(f"http://127.0.0.1:{PORT}/{url}",wire(p),{"Content-Type":"application/json"}),timeout=55) as f:b=f.read(2**20)
    return json.loads(b),sha(b)
def count(m):
    prompt=post("apply-template",{"messages":m})[0]["prompt"]
    return len(post("tokenize",{"content":prompt,"add_special":True,"parse_special":True})[0]["tokens"])
orig=json.loads(Path("plan.json").read_bytes())
criteria={"exact","coarse","expensive"}
selected=sorted((r for r in orig["rows"] if r["kind"] in criteria and r["stage"] in ("action","oracle") and r["variant"]==0),key=lambda r:(r["family"],r["kind"],r["stage"]))
assert len(selected)==12
X=[]
for r in selected:
    q=copy.deepcopy(r["request"]); m=q["messages"]
    stem=m[1]["content"].split("\nPAD:",1)[0]
    assert stem.count(old)==1
    stem=stem.replace(old,new)
    for k in range(90):
        m[1]["content"]=stem+"\nPAD:"+" x"*k
        if count(m)==r["prompt_tokens"]:break
    else:raise ValueError("failed token match")
    X.append({k:r[k] for k in ("family","kind","stage","variant","mapping","prompt_tokens")}|
             {"expected_read":r["oracle"]["read"],"prior_request_sha256":sha(wire(r["request"])),"request":q})
with Path("clarity_plan.json").open("xb") as f:f.write(wire(X))
print("FROZEN_CLARITY",sha(wire(X)),len(X),flush=True)
Y=[]
for r in X:
    start=time.monotonic();q=r["request"]
    y,h=post("v1/chat/completions",q)
    c=y["choices"][0]
    assert y["usage"]["prompt_tokens"]==r["prompt_tokens"]
    raw=c["message"]["content"]
    try:
        o=json.loads(raw)
        valid=type(o) is dict and set(o)=={"decision"} and o["decision"] in r["mapping"] and c["finish_reason"]=="stop"
        read=(r["mapping"][o["decision"]]=="read") if valid else None
    except (ValueError,TypeError):read=None
    row={k:r[k] for k in r if k!="request"}|{"request_sha256":sha(wire(q)),"response_sha256":h,"finish":c["finish_reason"],
         "raw":raw,"decoded":read,"correct":read==r["expected_read"],"usage":y["usage"],"seconds":round(time.monotonic()-start,3)}
    Y.append(row)
    print(r["family"],r["kind"],r["stage"],read,row["correct"],flush=True)
Path("clarity_outcomes.json").write_bytes(wire(Y)+b"\n")
