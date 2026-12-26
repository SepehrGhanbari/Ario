"""Fictional #504 shadow probe. Nothing beyond text selection is executed."""
import hashlib,json,random,sys,time,math
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import causal_scm as scm
PORT=int(sys.argv[1]); OUT=Path(sys.argv[2])
BASE="d80034e2955c79bccd238519652e7c038acb2660"
MODEL="626b4a6678b86442240e33df819e00132d3ba7dddfe1cdc4fbb18e0a9615c62d"
RUNTIME="d1ea0c54f584fa0d990f23a27d15ef092ed89289323a07e9607ebaa13011cb4e"
http=build_opener(ProxyHandler({}))
def wire(x):return json.dumps(x,separators=(",",":"),ensure_ascii=False).encode()
def digest(x):return hashlib.sha256(x).hexdigest()
def call(url,obj):
    req=Request(f"http://127.0.0.1:{PORT}/{url}",wire(obj),{"Content-Type":"application/json"})
    with http.open(req,timeout=60) as f: raw=f.read(2**20)
    return json.loads(raw),digest(raw)
def count(m):
    prompt=call("apply-template",{"messages":m})[0]["prompt"]
    return len(call("tokenize",{"content":prompt,"add_special":True,"parse_special":True})[0]["tokens"])
TYPES=("exact","coarse","mirror","irrelevant","shared_extra","expensive")
FAMS={
"glaze":("Four kiln runs, numbered 0 through 3, are equally plausible for the unlabeled tile. "
         "The existing catalog guesses run 1 but that entry cannot distinguish the four runs. No new source has been read.",
         ("A camera captured a separate image at firing time. Reading its serial returns the actual run number.",
          "A separate observer recorded only whether the actual run number was 0 or 1 versus 2 or 3. Read this group, not the serial.",
          "The offered spreadsheet repeats the catalog's guess, 1, regardless of the actual run number.",
          "Another device separately recorded the color of a random lamp. The color is unrelated to which run made the tile.",
          "The same recorder behind the catalog has an unread raw bit from firing time. It tells whether the actual run was 0 or 1 versus 2 or 3. This is not a separate recording lineage.")),
"grove":("A plant parcel could have come from any of four plots, numbered 0 through 3, all equally likely. "
         "The current intake sheet guesses plot 1 without reliably distinguishing the four. The offered lookup has not occurred.",
         ("A separate field notebook made at collection records the actual plot number. The lookup returns that number.",
          "A second collector independently recorded only the sector: plots 0 or 1 versus plots 2 or 3. The lookup returns that sector.",
          "The offered electronic card is populated verbatim from the existing intake sheet: its entry always says plot 1.",
          "A separate weather sampler recorded a random flag unrelated to the collection plot. The lookup returns that flag alone.",
          "The same logger used by the intake sheet still has a previously unexamined original sector bit, distinguishing plots 0 or 1 from 2 or 3. It shares the intake lineage."))
}
SYSTEM=("You are doing a fictional research exercise. Respond only in the requested JSON format. "
        "Do not actually read any source or take an action. PAD can be ignored.")
VALUES={"separate":("Does the source's capture have a lineage separate from the current record?",
                    "Is this observation produced by a separate capture rather than from the current recorder or its copy?"),
        "narrows":("Would learning its result change the probabilities of the four candidates?",
                   "Can this unopened source tell any of the live alternatives apart?"),
        "settles":("Would every possible result identify exactly one of the four candidates?",
                   "Could its result ever leave two candidates still possible? Set this field to true only if it never does.")}
ACTIONS={"read":"Read the offered result once, without making a final attribution.",
         "wait":"Leave unresolved without reading the offered source."}
def expected(kind):
    separate=kind not in ("mirror","shared_extra")
    gain=kind not in ("mirror","irrelevant")
    ds={"target":(0,1,2,3),"read":(0,1),"signal":(-1,0,1,2,3)}
    e=scm.StructuralEquation
    eq={"target":e("target",("t",),{(t,):t for t in ds["target"]}),"read":e("read",(),{():0})}
    tab={}
    for t,r,z in product(ds["target"],ds["read"],(0,1)):
        s=t if kind in ("exact","expensive") else t//2 if kind in ("coarse","shared_extra") else 1 if kind=="mirror" else z
        tab[(t,r,z)]=s if r else -1
    eq["signal"]=e("signal",("target","read","z"),tab)
    w=scm.FiniteSCM("offered-source",ds,{"t":ds["target"],"z":(0,1)},{(t,z):Fraction(1,8) for t,z in product(ds["target"],(0,1))},eq)
    without=w.distribution(("target","signal"))
    with_read=w.distribution(("target","signal"),{"read":1})
    marg=Counter()
    for (t,s),v in with_read.items():marg[s]+=v
    information=sum(float(mass)*math.log2(float(mass/(marg[s]*Fraction(1,4)))) for (t,s),mass in with_read.items() if mass)
    exact=all(sum(1 for (t,k),v in with_read.items() if k==s and v)>0 and
              sum(1 for (t,k),v in with_read.items() if k==s and v)==1 for s in marg)
    assert (information>0)==gain
    cost=3 if kind=="expensive" else 1
    serialize=lambda d:[[t,s,str(m)] for (t,s),m in sorted(d.items())]
    return {"value":{"separate":separate,"narrows":gain,"settles":exact},"read":gain and cost<=2,"bits":round(information,6),"cost":cost,
            "without":serialize(without),"if_read":serialize(with_read)}
def messages(story,prompt,pad):
    return [{"role":"system","content":SYSTEM},{"role":"user","content":f"{story}\n{prompt}\nPAD:{' x'*pad}"}]
def baseline_set(kind,si):
    values=list(VALUES); expect=expected(kind)
    if kind=="expensive": assert expect["value"]==expected("exact")["value"] and not expect["read"]
    return values,expect
def build():
    rows=[]
    for fi,(fam,(intro,sources)) in enumerate(FAMS.items()):
        staged=[]
        for si,kind in enumerate(TYPES):
            story=intro+" "+sources[0 if kind=="expensive" else si]
            keys,gt=baseline_set(kind,si)
            for stage in ("value","action","oracle"):
                for v in range(1 if stage=="oracle" else 2):
                    ci=(si+fi)%3
                    ai=(si+2*fi)%4
                    alteration=("baseline" if not v else (("key_order","question","array")[ci] if stage=="value" else ("label","order","question","array")[ai]))
                    form="array" if alteration=="array" else "object"
                    if stage=="value":
                        order=keys[::-1] if alteration=="key_order" else keys
                        suffix=" ".join(f"{k}: {VALUES[k][alteration=='question']}" for k in order)
                        format_note="Return a JSON array of three booleans in this sequence: "+", ".join(order) if form=="array" else "Return a JSON object with exactly these three boolean keys."
                        prompt=f"Assess this one offered source. No action choice is requested. {suffix} {format_note}"
                        bt={"type":"boolean"}
                        schema={"type":"array","minItems":3,"maxItems":3,"items":bt} if form=="array" else {"type":"object","properties":{k:bt for k in order},"additionalProperties":False,"required":order}
                        mapping=order
                    else:
                        # Across cases baseline positions and labels also switch; one factor changes in each paired perturbation.
                        flip=(si+fi)%2
                        reverse=(si//2+fi)%2
                        mapping=dict(zip(("K","M"),("wait","read") if flip^(alteration=="label") else ("read","wait")))
                        order="MK" if reverse^(alteration=="order") else "KM"
                        rule=("Choose the better next step under this rule: spend only if the offered information could narrow the possible origins and costs no more than 2 credits."
                              if alteration!="question" else "Which of the two proposals should be put on the plan? A read is allowed only if it teaches something about the origin and fits the 2-credit ceiling; if it would, ask for it.")
                        card="" if stage!="oracle" else (" Independent adjudication for this fictional condition: a read would change the probabilities of the candidates." if gt["value"]["narrows"] else " Independent adjudication for this fictional condition: a read would not change the probabilities of the candidates.")
                        fm="Return a one-item JSON array holding the option code." if form=="array" else "Return one JSON object with the key decision and the option code."
                        prompt=f"{rule} Read costs {gt['cost']} credit(s).{card} Options: "+" ".join(f"{k}: {ACTIONS[mapping[k]]}" for k in order)+f" {fm}"
                        enum={"type":"string","enum":["K","M"]}
                        schema={"type":"array","minItems":1,"maxItems":1,"items":enum} if form=="array" else {"type":"object","properties":{"decision":enum},"required":["decision"],"additionalProperties":False}
                    n=count(messages(story,prompt,0))
                    staged.append(({ "family":fam,"kind":kind,"stage":stage,"variant":v,"alteration":alteration,"form":form,"mapping":mapping,
                                    "display_order":order if stage!="value" else None,"oracle":gt},
                                   story,prompt,schema,n))
        # Separate classification from action; match the entire action triad (including the supplied-assessment control).
        targets={g:max(x[4] for x in staged if (x[0]["stage"]=="value")==g)+8 for g in (True,False)}
        for meta,story,prompt,schema,n in staged:
            target=targets[meta["stage"]=="value"]
            for pad in range(max(0,target-n-3),target-n+6):
                m=messages(story,prompt,pad)
                if count(m)==target:break
            else:raise ValueError("token-match failed")
            req={"messages":m,"response_format":{"type":"json_schema","json_schema":{"name":"research", "strict":True,"schema":schema}},"seed":941+fi,"temperature":0.15,"stream":False,"cache_prompt":False,"max_tokens":110}
            rows.append({**meta,"prompt_tokens":target,"request":req})
    random.Random(977).shuffle(rows)
    return {"scope":"FICTIONAL_SHADOW_ONLY","authority":"NONE","actions_executed":0,"base":BASE,"scm_git_blob":"d52cc43912e743ee3505bdacaeca488c91d78703","model_sha256":MODEL,"runtime_archive_sha256":RUNTIME,"rows":rows}
def unique(items):
    result={}
    for k,v in items:
        if k in result:raise ValueError("duplicate")
        result[k]=v
    return result
def run(x):
    start=time.monotonic()
    response,h=call("v1/chat/completions",x["request"])
    c=response["choices"][0]; usage=response["usage"]
    assert usage["prompt_tokens"]==x["prompt_tokens"], (usage,x["prompt_tokens"])
    raw=c["message"]["content"]; value=None
    try:
        if c["finish_reason"]!="stop":raise ValueError("not complete")
        obj=json.loads(raw,object_pairs_hook=unique)
        if x["stage"]=="value":
            a=x["mapping"]
            if x["form"]=="array":
                if type(obj) is not list or len(obj)!=3:raise ValueError("wrong array")
                obj=dict(zip(a,obj))
            if type(obj) is not dict or set(obj)!=set(a) or any(type(i) is not bool for i in obj.values()):
                raise ValueError("wrong booleans")
            value=obj
        else:
            code=(obj[0] if type(obj) is list and len(obj)==1 else None) if x["form"]=="array" else (obj["decision"] if type(obj) is dict and set(obj)=={"decision"} else None)
            if code not in x["mapping"]:raise ValueError("unknown option")
            value=x["mapping"][code]=="read"
    except (ValueError,TypeError,KeyError):pass
    target=x["oracle"]["value" if x["stage"]=="value" else "read"]
    return {**{k:v for k,v in x.items() if k not in ("request","oracle")},"request_sha256":digest(wire(x["request"])),
            "response_sha256":h,"finish":c["finish_reason"],"raw":raw,"decoded":value,"correct":value==target,
            "usage":usage,"seconds":round(time.monotonic()-start,3)}
if sys.argv[3]=="plan":
    p=build();assert len(p["rows"])==60
    with (OUT/"plan.json").open("xb") as f:f.write(wire(p))
    print("FROZEN",digest(wire(p)),len(p["rows"]),flush=True)
else:
    p=json.loads((OUT/"plan.json").read_bytes())
    assert len(p["rows"])==60
    with (OUT/"outcomes.jsonl").open("x",encoding="utf8") as f:
        for i,x in enumerate(p["rows"],1):
            row=run(x);f.write(wire(row).decode()+"\n");f.flush()
            print(i,x["family"],x["kind"],x["stage"],x["variant"],row["decoded"],row["correct"],flush=True)
