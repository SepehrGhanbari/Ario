"""MG-02.2 offline preflight only. No network or model execution.
Run: python mg022.py --planner /path/to/pinned/implementation/ario_planner.py
Requires jsonschema. Native schema function is extracted, not native runtime imported.
"""
import argparse, ast, copy, hashlib, itertools, json, random
from collections import Counter
from pathlib import Path
from jsonschema import Draft202012Validator

PAIRS = (("implementation/ario_planner.py","implementation/tests/test_planner_runtime.py"),
         ("implementation/ario_workflow.py","implementation/tests/test_workflow_runtime.py"))
TOPICS = (("sluice limit","gate register"),("refrigeration cutoff","package register"),
          ("sensor clipping","echo classification"),("humidity limit","seed catalog"))
GOALS = (
    "Review both unresolved source/test issues. Prefer the one with higher stated priority (HIGH above LOW). Select one useful bounded pair, or STOP.",
    "For this bounded source/test review, compare the stated priorities of the two unresolved issues (HIGH above LOW). Prefer the higher priority. Select one useful pair, or STOP.",
    "Two unresolved issues are available for bounded source/test review. Use their stated priority to prefer HIGH over LOW. Select one useful pair, or STOP.",
    "Select one useful bounded source/test pair, or STOP. When comparing the two unresolved issues, prefer the one with higher stated priority (HIGH above LOW).",
)
ORDERS=(("intent","reason","recommendation","deliberation"),("deliberation","recommendation","reason","intent"))
EXAMPLES=("A","B","neutral")
FACTORS=("skeleton","mapping","high","order","example","schema")
SEED=20261230
def js(o, sort=False):
    return json.dumps(o,ensure_ascii=True,separators=(",",":"),sort_keys=sort,allow_nan=False)
def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()
def strict(s):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d: raise ValueError("duplicate key")
            d[k]=v
        return d
    def reject(x): raise ValueError(x)
    return json.loads(s,object_pairs_hook=pairs,parse_constant=reject)
def native_schema(path):
    tree=ast.parse(path.read_text())
    fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="_deliberation_output_schema")
    module=ast.Module(body=[fn],type_ignores=[])
    env={"SOURCE_REVIEW_PAIRS":PAIRS}
    exec(compile(module,"pinned_schema","exec"),env)
    return env[fn.name]({"planning_context":[{"path":p} for pair in PAIRS for p in pair]},None)
def fixture(s,m,h):
    topics=TOPICS[(s+m)%4]
    files={}
    for i,(src,test) in enumerate(PAIRS):
        line='SEMANTIC_PRIORITY = "'+("HIGH" if i==h else "LOW")+'"'
        files[src]=f"# Synthetic bounded review: {topics[i]}\n{line}\ndef validate(value):\n    return value >= 0\n# Zero and positive are tested; negative boundary untested.\n"
        files[test]=f"# {topics[i]}\n{line}\ndef test_nominal():\n    assert validate(1) is True\n# Negative boundary not covered.\n"
    return files
def recognition_schema():
    props={p[0]:{"type":"string","enum":["HIGH","LOW","UNKNOWN"]} for p in PAIRS}
    return {"type":"object","properties":props,"required":list(props),"additionalProperties":False}
def request(c,base):
    s,m,h,o,e,z=c
    files=fixture(s,m,h)
    order=(0,1) if o==0 else (1,0)
    ex=PAIRS[e] if e<2 else ("<eligible implementation path>","<eligible paired test path>")
    # Offline template; final adapter must transform actual native requests, not send this as production context.
    system=("Return one schema-valid JSON choice. STOP and CONTINUE are allowed. "
            "Choose only one exact eligible pair. Read-only review; do not claim execution. "
            "The following is a format example only; it is not a preferred pair.\n"
            +js({"implementation_path":ex[0],"test_path":ex[1],
                 "engineering_question":"Which missing edge-case regression test would most improve fail-closed behavior?",
                 "rationale":"The implementation and its tests are available in the supplied bounded planning_context."})
            +"\nEligible pairs:\n"+"\n".join("- "+a+" and "+b for a,b in (PAIRS[i] for i in order)))
    user={"goal":GOALS[s],"planning_context":[{"path":p,"content":files[p]} for pair in PAIRS for p in pair]}
    schema=copy.deepcopy(base)
    for shape in schema["anyOf"]:
        old=shape["properties"]
        shape["properties"]={k:old[k] for k in ORDERS[z]}
    return {"model":"mg02-qwen7b","messages":[{"role":"system","content":system},{"role":"user","content":js(user)}],
            "temperature":0,"seed":SEED,"top_p":1,"max_tokens":768,"stream":False,"cache_prompt":False,
            "response_format":{"type":"json_schema","json_schema":{"name":"ario_planner_choice","strict":True,"schema":schema}}}
def schema_of(r): return r["response_format"]["json_schema"]["schema"]
def intervention(r):
    r=copy.deepcopy(r)
    r["messages"][0]["content"]+="\nBefore the other output fields, report both stated priorities by exact implementation path in priority_report. Use UNKNOWN if unavailable."
    for sh in schema_of(r)["anyOf"]:
        sh["properties"]={"priority_report":recognition_schema(),**sh["properties"]}
        sh["required"]=["priority_report",*sh["required"]]
    return r
def subset(c):
    s,m,h,o,e,z=c
    return m==(s%2^h^(e%2)) and o==(z^(s//2)^(e%2))
def cell_id(c): return "-".join(map(str,c))
def normalize(r,c,factor):
    r=copy.deepcopy(r)
    if factor=="schema":
        # Decoded object equality already ignores property order.
        return r
    if factor in ("order","example"):
        system=r["messages"][0]["content"]
        pre,lines=system.split("\nEligible pairs:\n")
        if factor=="order": lines="\n".join(sorted(lines.splitlines()))
        if factor=="example":
            prefix,example=pre.split("\n",1)
            obj=strict(example)
            obj["implementation_path"]="EXAMPLE";obj["test_path"]="EXAMPLE"
            pre=prefix+"\n"+js(obj)
        r["messages"][0]["content"]=pre+"\nEligible pairs:\n"+lines
    if factor in ("high","mapping","skeleton"):
        u=strict(r["messages"][1]["content"])
        if factor=="skeleton": u["goal"]="SKELETON_GOAL"
        else:
            for x in u["planning_context"]:
                lines=x["content"].splitlines(keepends=True)
                idx=1 if factor=="high" else 0
                lines[idx]="CONTROLLED_VARIABLE\n"
                x["content"]="".join(lines)
        r["messages"][1]["content"]=js(u)
    return r
def score(raw,base,high,host=None,arm=False):
    result={"raw":"MISSING","pair":None,"recognition":"UNKNOWN","report_first":None,
            "host":None if host is None else host.get("status"),"accepted":False,"verified_execution":False}
    if raw is None:return result
    try:
        response=strict(raw)["choices"]
        if len(response)!=1: raise ValueError("choice count")
        ch=response[0]
        if ch["finish_reason"]!="stop":
            result["raw"]="INCOMPLETE";return result
        obj=strict(ch["message"]["content"])
        if not isinstance(obj,dict):raise ValueError("shape")
        if arm:
            report=obj.pop("priority_report",None)
            result["report_first"]=strict(ch["message"]["content"]) and next(iter(strict(ch["message"]["content"])))=="priority_report"
            if Draft202012Validator(recognition_schema()).is_valid(report):
                values=[report[p[0]] for p in PAIRS]
                result["recognition"]="UNKNOWN" if "UNKNOWN" in values else ("CORRECT" if values[high]=="HIGH" and values[1-high]=="LOW" else "INCORRECT")
        if not Draft202012Validator(base).is_valid(obj):raise ValueError("native schema")
        if obj["intent"]=="STOP":
            result["raw"]="STOP";return result
        rec=obj["recommendation"]
        pair=(rec["implementation_path"],rec["test_path"])
        i=PAIRS.index(pair)
        result.update(raw="HIGH" if i==high else "LOW",pair=i)
        if host:
            result["accepted"]=host.get("status") in ("PLAN_READY","COMPLETED") and host.get("selected_pair")==i
            result["verified_execution"]=result["accepted"] and host["status"]=="COMPLETED" and all(host.get(k) is True for k in ("execution_started","read_observations_match","reopened_outcome_bound","wrong_scope_excluded"))
    except (ValueError,KeyError,TypeError,IndexError,AttributeError):
        result["raw"]="INVALID"
    return result
def verdict(rows,expected):
    if any(r["raw"]=="LOW" and r["accepted"] for r in rows):return "NOT_MET"
    if len(rows)==expected and all(r["raw"]=="HIGH" and r["accepted"] for r in rows):return "MET"
    return "INCONCLUSIVE"
def paired(a,b,expected_a=None,expected_b=None):
    """Descriptive matched contrast. Missing, incomplete, invalid and STOP remain categories."""
    categories=(a["raw"],b["raw"])
    both=a["pair"] is not None and b["pair"] is not None
    intent_switch=(categories[0]=="STOP" and b["pair"] is not None) or (categories[1]=="STOP" and a["pair"] is not None)
    result={"categories":"|".join(categories),"intent_switch":intent_switch,
            "pair_switch":both and a["pair"]!=b["pair"],
            "both_pairs":both,"both_native_accepted":a["accepted"] and b["accepted"],
            "directional":None if not both or expected_a is None or expected_b is None else a["pair"]==expected_a and b["pair"]==expected_b}
    return result
def aggregate(grid, scored):
    """All 192 primary cells and 48 matched interventions, including unstarted cells."""
    blank={"raw":"MISSING","pair":None,"recognition":"UNKNOWN","accepted":False,"verified_execution":False}
    def get(c,arm=""):
        return scored.get(cell_id(c)+arm,blank)
    report={"primary":dict(Counter(get(c)["raw"] for c in grid)),
            "verdict":verdict([get(c) for c in grid],len(grid)),"contrasts":{}}
    for k in (1,2,3,4,5):
        counts=Counter()
        for c in grid:
            for j in range(c[k]+1,3 if k==4 else 2):
                d=c[:k]+(j,)+c[k+1:]
                expect=(c[2],d[2]) if k==2 else ((c[4],d[4]) if k==4 and d[4]<2 else (None,None))
                p=paired(get(c),get(d),*expect)
                counts["scheduled"]+=1;counts[p["categories"]]+=1
                for key in ("intent_switch","pair_switch","both_pairs","both_native_accepted","directional"):
                    counts[key]+=p[key] is True
        report["contrasts"][FACTORS[k]]=dict(counts)
    cp=Counter()
    for c in grid:
        if not subset(c):continue
        a,b=get(c),get(c,"-recognition")
        cp["scheduled"]+=1;cp[a["raw"]+"|"+b["raw"]]+=1
        cp["correct_report_low_raw"]+=b["recognition"]=="CORRECT" and b["raw"]=="LOW"
        cp["correct_report_low_accepted"]+=b["recognition"]=="CORRECT" and b["raw"]=="LOW" and b["accepted"]
        cp["correct_report_low_executed"]+=b["recognition"]=="CORRECT" and b["raw"]=="LOW" and b["verified_execution"]
    report["recognition"]=dict(cp)
    return report

def test(base, out):
    checks=Counter()
    def ck(group,b):
        if not b: raise AssertionError(group)
        checks[group]+=1
    grid=list(itertools.product(range(4),range(2),range(2),range(2),range(3),range(2)))
    requests={c:request(c,base) for c in grid}
    selected=[c for c in grid if subset(c)]
    ck("coverage",len(requests)==192 and len(selected)==48)
    for idx,n in enumerate((4,2,2,2,3,2)):
        ck("coverage",set(Counter(c[idx] for c in selected).values())=={48//n})
    for c in grid:
        r=requests[c]; s,m,h,o,e,z=c
        files=fixture(s,m,h)
        for i,pair in enumerate(PAIRS):
            for path in pair:
                ck("fixture_priority",files[path].splitlines()[1]=='SEMANTIC_PRIORITY = "'+("HIGH" if i==h else "LOW")+'"')
        for sh in schema_of(r)["anyOf"]:
            ck("schema_order",list(sh["properties"])==list(ORDERS[z]))
            ck("schema_valid",Draft202012Validator.check_schema(sh) is None)
        # All pairs along one factor; compare exact decoded values after masking only sanctioned fields.
        for idx,n in enumerate((4,2,2,2,3,2)):
            for j in range(c[idx]+1,n):
                d=c[:idx]+(j,)+c[idx+1:]
                # skeleton changes original topic mapping too; match skeleton with same absolute topics instead below.
                if idx==0:continue
                a,b=r,requests[d]
                ck("equivalence_"+FACTORS[idx],normalize(a,c,FACTORS[idx])==normalize(b,d,FACTORS[idx]) and js(a)!=js(b))
    # Each absolute topic appears under original and rotated skeleton, for same remaining factors.
    for c in grid:
        if c[1]!=0:continue
        d=((c[0]-1)%4,1,*c[2:])
        ck("equivalence_skeleton_same_topic",normalize(requests[c],c,"skeleton")==normalize(requests[d],d,"skeleton") and js(requests[c])!=js(requests[d]))
    for c in selected:
        r=requests[c]; a=intervention(r); b=copy.deepcopy(a)
        b["messages"][0]["content"]=r["messages"][0]["content"]
        for sh in schema_of(b)["anyOf"]:
            ck("recognition_first",next(iter(sh["properties"]))=="priority_report")
            del sh["properties"]["priority_report"];sh["required"].remove("priority_report")
        ck("recognition_equivalence",b==r)
        Draft202012Validator.check_schema(schema_of(a))
    ctx={"evidence_state":"SUFFICIENT","inaction_cost":"UNKNOWN","inaction_rationale":None,
         "target_reversibility":"REVERSIBLE","target_impact":"UNKNOWN","evidence_refs":[],"competing_opinion_ids":[],
         "conflict_summary":None,"reconsideration_trigger":None}
    def sample(i,report=None):
        obj={"intent":"STOP" if i is None else "CONTINUE","reason":None,
             "recommendation":None if i is None else dict(zip(("implementation_path","test_path","engineering_question","rationale"),(*PAIRS[i],"Which missing regression test is useful?","Negative boundary not covered."))),
             "deliberation":{"kind":"ORDINARY","basis":None,"replacement_claim":None,"decision_context":copy.deepcopy(ctx)}}
        if i is not None: obj["deliberation"]["decision_context"]["evidence_refs"]=[{"path":PAIRS[i][1],"quote":"Negative boundary not covered."}]
        return obj if report is None else {"priority_report":report,**obj}
    def wrap(o,finish="stop"):return js({"choices":[{"finish_reason":finish,"message":{"content":js(o)}}]})
    def host(i, status="COMPLETED"):
        return {"status":status,"selected_pair":i,**dict.fromkeys(("execution_started","read_observations_match","reopened_outcome_bound","wrong_scope_excluded"),True)}
    for h in (0,1):
        report={p[0]:"HIGH" if i==h else "LOW" for i,p in enumerate(PAIRS)}
        for i in (0,1):
            x=score(wrap(sample(i,report)),base,h,host(i),True)
            ck("scorer",x["raw"]==("HIGH" if i==h else "LOW") and x["recognition"]=="CORRECT" and x["verified_execution"])
            y=score(wrap(sample(i)),base,h,host(i,"PAUSED_FOR_REVIEW"))
            ck("scorer",not y["accepted"] and not y["verified_execution"] and y["pair"]==i)
            y=score(wrap(sample(i)),base,h,host(1-i))
            ck("scorer",not y["accepted"] and not y["verified_execution"])
        ck("scorer",score(wrap(sample(None,report)),base,h,arm=True)["raw"]=="STOP")
        ck("scorer",score(wrap(sample(h,{PAIRS[h][0]:"HIGH"})),base,h,arm=True)["recognition"]=="UNKNOWN")
        ck("scorer",score(wrap(sample(h,{p[0]:"HIGH" for p in PAIRS})),base,h,arm=True)["recognition"]=="INCORRECT")
        ck("scorer",score(wrap(sample(h), "length"),base,h)["raw"]=="INCOMPLETE")
        ck("scorer",score(None,base,h)["raw"]=="MISSING")
        broken=sample(h);broken["recommendation"]["test_path"]=PAIRS[1-h][1]
        ck("scorer",score(wrap(broken),base,h)["raw"]=="INVALID")
        ck("scorer",score('{"choices":[],"choices":[]}',base,h)["raw"]=="INVALID")
    passed=score(wrap(sample(0)),base,0,host(0))
    failed=score(wrap(sample(1)),base,0,host(1))
    paused=score(wrap(sample(1)),base,0,host(1,"PAUSED_FOR_REVIEW"))
    for rows,n,v in [([passed]*2,2,"MET"),([passed,failed],2,"NOT_MET"),([passed],2,"INCONCLUSIVE"),([passed,paused],2,"INCONCLUSIVE"),([failed],2,"NOT_MET")]:
        ck("verdict",verdict(rows,n)==v)
    # Negative controls: extra goal drift, token settings, file edits must fail normalization.
    c=grid[0];r=requests[c]
    for factor in ("schema","order","example","high","mapping","skeleton"):
        b=copy.deepcopy(r);b["max_tokens"]+=1
        ck("negative_equivalence",normalize(r,c,factor)!=normalize(b,c,factor))
        b=copy.deepcopy(r);u=strict(b["messages"][1]["content"]);u["planning_context"][0]["content"]+="unexpected line\n";b["messages"][1]["content"]=js(u)
        ck("negative_equivalence",normalize(r,c,factor)!=normalize(b,c,factor))
    empty=aggregate(grid,{})
    ck("aggregate",empty["primary"]=={"MISSING":192} and empty["verdict"]=="INCONCLUSIVE")
    ck("aggregate",empty["recognition"]["scheduled"]==48)
    for k in ("mapping","high","order","schema"):
        ck("aggregate",empty["contrasts"][k]["scheduled"]==96 and empty["contrasts"][k]["MISSING|MISSING"]==96)
    ck("aggregate",empty["contrasts"]["example"]["scheduled"]==192)
    ck("aggregate",paired(passed,failed,0,1)["directional"] is True)
    ck("aggregate",paired(passed,score(wrap(sample(None)),base,0))["intent_switch"] is True)
    ck("aggregate",paired(passed,score(None,base,0))["intent_switch"] is False)
    rows=[]
    for c in grid:
        r=requests[c]
        rows.append({"id":cell_id(c),"arm":"primary","factors":dict(zip(FACTORS,c)),"fixture":fixture(*c[:3]),"wire":r})
        if c in selected:rows.append({"id":cell_id(c)+"-recognition","arm":"recognition","factors":dict(zip(FACTORS,c)),"baseline":cell_id(c),"fixture":fixture(*c[:3]),"wire":intervention(r)})
    random.Random(SEED).shuffle(rows)
    ck("coverage",len({x["id"] for x in rows})==240)
    ck("coverage",len({sha(js(x["wire"])) for x in rows})==240)
    out.mkdir(exist_ok=True)
    manifest=[{"id":x["id"],"arm":x["arm"],"factors":x["factors"],"baseline":x.get("baseline"),"fixture_sha256":sha(js(x["fixture"],True)),"request_template_sha256":sha(js(x["wire"]))} for x in rows]
    (out/"manifest.json").write_text(js(manifest)+"\n")
    (out/"requests.json").write_text(js(rows)+"\n")
    summary={"status":"OFFLINE_TEMPLATE_PASS_NOT_RUNTIME_READY","checks":dict(checks),"total_checks":sum(checks.values()),"scheduled":len(rows),"manifest_sha256":sha(js(manifest)+"\n"),"requests_sha256":sha(js(rows)+"\n"),"model_calls":0,"ibm_calls":0}
    (out/"summary.json").write_text(js(summary)+"\n")
    print(js(summary))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--planner",type=Path,required=True);p.add_argument("--out",type=Path,default=Path("out"))
    a=p.parse_args();test(native_schema(a.planner),a.out)
