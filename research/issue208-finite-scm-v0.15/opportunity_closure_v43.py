"""v0.43: discover downstream opportunities by finite consumptive composition.

No target list: compare attainable outputs before/after hypothetical inventions.
Source receipts and knowledge contracts are declared, not engineering evidence.
"""
from copy import deepcopy
from collections import deque
from predictive_revision import digest
from capability_invention_v42 import synthesize,qualify

SCHEMA="ARIO_208_OPPORTUNITY_CLOSURE_V1"
LIMIT=4096
def _wrap(r):return {"record":r,"sha256":digest(r)}
def _text(x):return type(x) is str and 0<len(x.strip())<=200
def _int(x,lo=0,hi=100):return type(x) is int and lo<=x<=hi
def _stock(x):
    if not isinstance(x,dict) or len(x)>24 or any(not _text(k) or not _int(v,1) for k,v in x.items()):
        raise ValueError("Invalid finite inventory")
    return dict(x)

def _sources(sources):
    if not isinstance(sources,list) or not 1<=len(sources)<=3:raise ValueError("Source bound")
    out=[];seen=set();refs=set()
    for s in sources:
        if not isinstance(s,dict) or set(s)!={"model","qualification","token","deployment_ref"} or not _text(s["token"]) or not _text(s["deployment_ref"]):
            raise ValueError("Invalid source binding")
        m=s["model"];q=s["qualification"];r=m["record"];z=q["record"]
        if m["sha256"] in seen or s["deployment_ref"] in refs:
            raise ValueError("Repeated invention or deployment")
        if synthesize(r["problem"],r["nomination"],r["knowledge"],known_resources=r["known_resources"])!=m:
            raise ValueError("Invention does not reproduce")
        c=next((x for x in r["candidates"] if x["id"]==z["candidate_id"]),None)
        if c is None or qualify(m,m["sha256"],c["id"],z["observations"])!=q or z["status"]!="CONDITIONALLY_SUPPORTED_BY_DECLARED_OBSERVATIONS":
            raise ValueError("Source qualification failed")
        # Reserve the exact original selected use, not a newly optimized lower
        # demand. No use of the original bank's remaining capacity.
        cfg=c["structure"]["example"]["config"]
        moved=c["structure"]["allocation"][c["resource"]["id"]]
        o=z["observations"]
        reserved=sum(cfg[f] for f in moved)
        if not set(moved)<=set(o["features"]) or o["capacity"]<reserved:
            raise ValueError("Original allocation not preserved")
        previous_cost=c["structure"]["example"]["cost"]-c["cost"]
        if previous_cost+o["cost"]>r["problem"]["budget"]:
            raise ValueError("Original budget not preserved")
        spare=min(c["capacity"],o["capacity"])-reserved
        if spare<0:raise ValueError("Negative headroom")
        # Explicit token binding to declared interface, not inferred analogy.
        if s["token"]!="headroom:"+c["interface"]:
            raise ValueError("Token must bind original declared interface")
        seen.add(m["sha256"]);refs.add(s["deployment_ref"])
        out.append({"id":m["sha256"],"candidate_id":c["id"],"qualification_sha256":q["sha256"],
                    "token":s["token"],"units":spare,"reserved":reserved,"domains":c["domains"],
                    "deployment_ref":s["deployment_ref"],"source_refs":c["source_refs"]})
    # Shared primitive provenance could imply the same physical stock twice.
    allrefs=[v for s in out for v in s["source_refs"]]
    if len(set(allrefs))!=len(allrefs):raise ValueError("Overlapping primitive provenance")
    return sorted(out,key=lambda x:x["id"])

def _recipes(recipes):
    if not isinstance(recipes,list) or len(recipes)>10:raise ValueError("Recipe bound")
    ids=set();out=[]
    for r in recipes:
        if not isinstance(r,dict) or set(r)!={"id","domain","requires","produces","cost","source_ref"}:
            raise ValueError("Invalid recipe")
        if not all(_text(r[k]) for k in ("id","domain","source_ref")) or r["id"] in ids or not _int(r["cost"]):
            raise ValueError("Invalid recipe identity")
        a=_stock(r["requires"]);b=_stock(r["produces"])
        if not a or not b or any(k.startswith("headroom:") for k in b):
            raise ValueError("No free recipe or manufactured invention headroom")
        ids.add(r["id"]);out.append(deepcopy(r))
    return sorted(out,key=lambda x:x["id"])

def _search(initial,recipes,budget):
    # One use per declared contract, inventory is consumptive. Distinct paths
    # to the same inventory and used-set keep only least cost/lexical trace.
    start=(tuple(sorted(initial.items())),())
    best={start:(0,())};queue=deque([start])
    while queue:
        key=queue.popleft();stock=dict(key[0]);used=set(key[1]);cost,path=best[key]
        for r in recipes:
            if r["id"] in used or cost+r["cost"]>budget or any(stock.get(k,0)<v for k,v in r["requires"].items()):continue
            new=dict(stock)
            for k,v in r["requires"].items():
                new[k]-=v
                if not new[k]:del new[k]
            for k,v in r["produces"].items():new[k]=new.get(k,0)+v
            nk=(tuple(sorted(new.items())),tuple(sorted(used|{r["id"]})))
            nv=(cost+r["cost"],path+(r["id"],))
            if nk not in best or nv<best[nk]:
                best[nk]=nv;queue.append(nk)
                if len(best)>LIMIT:raise ValueError("Search limit; no completeness claim")
    maxima={}
    for (stock,_),(cost,path) in best.items():
        for k,v in stock:
            if k.startswith("headroom:"):continue
            rank=(-v,cost,path)
            if k not in maxima or rank<maxima[k][0]:
                maxima[k]=(rank,{"units":v,"cost":cost,"trace":list(path)})
    return {"states":len(best),"outputs":{k:v[1] for k,v in sorted(maxima.items())}}

def discover(sources,inventory,recipes,*,budget,independence_ref):
    if not _int(budget) or not _text(independence_ref):raise ValueError("Explicit incremental budget and independent stock assumption required")
    origins=_sources(sources);stock=_stock(inventory);rs=_recipes(recipes)
    if any(k.startswith("headroom:") for k in stock):raise ValueError("Invented headroom only from bound source")
    def run(subset):
        a=dict(stock)
        for s in subset:
            if s["units"]:a[s["token"]]=a.get(s["token"],0)+s["units"]
        return _search(a,rs,budget)
    before=run([]);after=run(origins)
    ablations={s["id"]:run([t for t in origins if t["id"]!=s["id"]]) for s in origins}
    byid={r["id"]:r for r in rs};opportunities=[]
    for token,new in after["outputs"].items():
        old=before["outputs"].get(token,{"units":0})["units"]
        if new["units"]<=old:continue
        indispensable=[s["id"] for s in origins if ablations[s["id"]]["outputs"].get(token,{"units":0})["units"]<new["units"]]
        domains=sorted({byid[x]["domain"] for x in new["trace"]})
        origin_domains={d for s in origins for d in s["domains"]}
        core={"output":token,"before_units":old,"after_units":new["units"],"trace":new["trace"],"cost":new["cost"]}
        opportunities.append({**core,"id":digest(core),"indispensable_sources":indispensable,
            "joint_invention_gain":len(indispensable)>=2,
            "application_domains":domains,"new_domains":sorted(set(domains)-origin_domains),
            "kind":"NEW_OUTPUT_IN_DECLARED_SPACE" if old==0 else "EXPANDED_OUTPUT_IN_DECLARED_SPACE",
            "research_question":"Can the declared recipe chain produce "+str(new["units"])+" units of "+token+" while preserving original service and incremental budget?",
            "falsifiers":["missing compatible input","output shortfall","budget overrun","original service loss","shared resource bottleneck"],
            "status":"HYPOTHETICAL_OPPORTUNITY"})
    opportunities.sort(key=lambda x:(-int(x["joint_invention_gain"]),-len(x["new_domains"]),x["cost"],x["id"]))
    return _wrap({"schema":SCHEMA,"sources":deepcopy(sources),"inventory":deepcopy(inventory),"recipes":deepcopy(recipes),
                  "budget":budget,"independence_ref":independence_ref,"origin_contracts":origins,
                  "baseline":before,"expanded":after,"ablations":ablations,"opportunities":opportunities,
                  "status":"NEW_RESEARCH_OPPORTUNITIES" if opportunities else "NO_GAIN_IN_DECLARED_GRAMMAR",
                  "scope":"BOUNDED_CONSUMPTIVE_CONTRACTS_NOT_PHYSICAL_DISCOVERY",
                  "action_authorized":False})

def evaluate(model,h,opportunity_id,observations):
    r=model["record"]
    if model["sha256"]!=h or digest(r)!=h or r["schema"]!=SCHEMA or discover(r["sources"],r["inventory"],r["recipes"],budget=r["budget"],independence_ref=r["independence_ref"])!=model:
        raise ValueError("Opportunity record does not reproduce")
    op=next((x for x in r["opportunities"] if x["id"]==opportunity_id),None)
    if op is None:raise ValueError("Unknown opportunity")
    if not isinstance(observations,dict) or set(observations)!={"opportunity_id","model_sha256","steps","original_service_preserved","independence_preserved","source_ref"} or observations["opportunity_id"]!=opportunity_id or observations["model_sha256"]!=h:
        raise ValueError("Unbound observation")
    if not _text(observations["source_ref"]) or any(type(observations[k]) is not bool for k in ("original_service_preserved","independence_preserved")):
        raise ValueError("Invalid observation")
    steps=observations["steps"]
    if not isinstance(steps,list) or len(steps)!=len(op["trace"]):raise ValueError("Incomplete trace")
    stock=dict(r["inventory"])
    for s in r["origin_contracts"]:
        if s["units"]:stock[s["token"]]=stock.get(s["token"],0)+s["units"]
    recipes={x["id"]:x for x in r["recipes"]};cost=0;failure=None
    for aid,x in zip(op["trace"],steps):
        if not isinstance(x,dict) or set(x)!={"recipe_id","produced","cost"} or x["recipe_id"]!=aid or not _int(x["cost"]):raise ValueError("Invalid observed step")
        produced=_stock(x["produced"]);recipe=recipes[aid]
        if not set(produced)<=set(recipe["produces"]):raise ValueError("Undeclared output")
        if any(stock.get(k,0)<v for k,v in recipe["requires"].items()):
            failure="INPUT_SHORTFALL";break
        for k,v in recipe["requires"].items():stock[k]-=v
        for k,v in produced.items():stock[k]=stock.get(k,0)+v
        cost+=x["cost"]
        if produced!=recipe["produces"]:failure="CONTRACT_OUTPUT_MISMATCH";break
        if cost>r["budget"]:failure="BUDGET_OVERRUN";break
    if not observations["original_service_preserved"]:failure="ORIGINAL_SERVICE_LOSS"
    elif not observations["independence_preserved"]:failure="INDEPENDENCE_NOT_PRESERVED"
    elif not failure and stock.get(op["output"],0)<op["after_units"]:failure="TARGET_SHORTFALL"
    return _wrap({"schema":"ARIO_208_OPPORTUNITY_EVALUATION_V1","model_sha256":h,"opportunity_id":opportunity_id,
                  "observations":deepcopy(observations),"failure":failure,"cost":cost,
                  "status":"DECLARED_TRACE_FALSIFIES_OPPORTUNITY" if failure else "DECLARED_TRACE_MATCHES_OPPORTUNITY",
                  "evidence":"CALLER_DECLARED_NOT_AUTHENTICATED","action_authorized":False})
