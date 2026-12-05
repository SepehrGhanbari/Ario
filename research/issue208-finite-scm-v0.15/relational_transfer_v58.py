"""v0.58: test retained distinctions after a declared plural interaction."""
from copy import deepcopy
from value_coexistence_v57 import assess as coexist
from mutual_capacity_v55 import assess as capacity
from preference_evolution_v35 import assess as history_assess
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_RELATIONAL_TRANSFER_V1"
ARMS=("solo","pooled","sham","joint","post_exit","delayed")
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=400

def freeze(problem,contract,co,cp,option,capacity_args,mutual,mp,contract_id,candidate,cases):
    cr=co["record"];mr=mutual["record"]
    require(cp==co["sha256"]==digest(cr) and coexist(problem,contract)==co,"coexistence replay mismatch")
    require(option in cr["preserving_ids"],"need preserving option")
    require(mp==mutual["sha256"]==digest(mr) and capacity(*capacity_args,mr["parties"],mr["contracts"],
            horizon=mr["horizon"],budget=mr["budget"],learning_budget=mr["learning_budget"],
            unrepresented=mr["unrepresented"])==mutual,"capacity replay mismatch")
    parties=sorted(cr["original_values"])
    require(parties==sorted(mr["parties"]),"party roster mismatch")
    require(contract_id in {x["id"] for x in mr["contracts"]},"unknown contract")
    require(type(candidate) is dict and set(candidate)=={"statement","contributions","source_ref"}
            and text(candidate["statement"]) and text(candidate["source_ref"]),"bad hypothesis")
    require(type(candidate["contributions"]) is dict and set(candidate["contributions"])==set(parties)
            and all(text(x) for x in candidate["contributions"].values())
            and len(set(candidate["contributions"].values()))==len(parties),"need distinct declared contributions")
    require(type(cases) is list and 4<=len(cases)<=32,"case bound")
    ids=set();refs={candidate["source_ref"]}
    for x in cases:
        require(type(x) is dict and set(x)=={"id","kind","source_ref"} and text(x["id"])
                and text(x["source_ref"]) and x["id"] not in ids and x["source_ref"] not in refs
                and x["kind"] in ("retained","new"),"bad frozen case")
        ids.add(x["id"]);refs.add(x["source_ref"])
    require(all(sum(x["kind"]==k for x in cases)>=2 for k in ("retained","new")),"need both task classes")
    upstream={contract["source_ref"]}|{s["source_ref"] for p in contract["safeguards"].values() for s in p.values()}
    upstream|={e["source_ref"] for e in problem["evidence"]}|{c["source_ref"] for c in mr["contracts"]}
    require(not refs&upstream,"reused source")
    modeled=[next(c for c in r["contracts"] if c["contract_id"]==contract_id) for r in mr["reports"].values()]
    rec={"schema":SCHEMA,"coexistence_sha256":cp,"option_id":option,"capacity_sha256":mp,
         "contract_id":contract_id,"candidate":deepcopy(candidate),"cases":deepcopy(cases),"parties":parties,
         "original_values":cr["original_values"],"modeled_contracts":modeled,
         "unrepresented":sorted(set(cr["unrepresented"])|set(mr["unrepresented"])),
         "used_refs":sorted(refs|upstream),"arms":list(ARMS),"action_authorized":False}
    return wrap(rec)

def evaluate(problem,contract,co,cp,option,capacity_args,mutual,mp,contract_id,plan,pin,readouts,histories):
    p=plan["record"]
    require(pin==plan["sha256"]==digest(p) and freeze(problem,contract,co,cp,option,capacity_args,mutual,mp,
            contract_id,p["candidate"],p["cases"])==plan,"plan replay mismatch")
    require(type(readouts) is list and len(readouts)==len(p["cases"]),"need explicit case coverage")
    cases={x["id"]:x for x in p["cases"]};refs=set(p["used_refs"]);seen=set()
    def ref(x):
        require(text(x) and x not in refs,"duplicate reference");refs.add(x)
    def bit(x):return x is None or type(x) is int and x in (0,1)
    for r in readouts:
        require(type(r) is dict and set(r)=={"id","reference","source_ref","participants"} and r["id"] in cases
                and r["id"] not in seen and bit(r["reference"]),"bad reference case")
        seen.add(r["id"]);ref(r["source_ref"])
        require(type(r["participants"]) is dict and set(r["participants"])==set(p["parties"]),"missing participant")
        for a in r["participants"].values():
            require(type(a) is dict and set(a)==set(ARMS),"missing arm")
            for v in a.values():
                require(type(v) is dict and set(v)=={"prediction","source_ref"} and bit(v["prediction"]),"bad readout")
                ref(v["source_ref"])
    require(type(histories) is dict and set(histories)<=set(p["parties"]),"bad history roster")
    results={}
    for who in p["parties"]:
        counts={}
        for kind in ("retained","new"):
            rs=[r for r in readouts if cases[r["id"]]["kind"]==kind]
            counts[kind]={}
            for arm in ARMS:
                vals=[(r["reference"],r["participants"][who][arm]["prediction"]) for r in rs]
                counts[kind][arm]={"correct":sum(a is not None and b is not None and a==b for a,b in vals),
                    "wrong":sum(a is not None and b is not None and a!=b for a,b in vals),
                    "unknown":sum(a is None or b is None for a,b in vals)}
        new=counts["new"];old=counts["retained"];n=sum(x["kind"]=="new" for x in p["cases"]);o=len(cases)-n
        complete=not any(v["unknown"] for c in counts.values() for v in c.values())
        balanced={r["reference"] for r in readouts if cases[r["id"]]["kind"]=="new"}=={0,1}
        novel=all(new[a]["correct"]==n for a in ("joint","post_exit","delayed")) and all(
            new[a]["correct"]<n for a in ("solo","pooled","sham"))
        retained=old["solo"]["correct"]==o and all(old[a]["correct"]==o for a in ("joint","post_exit","delayed"))
        state="MISSING";pressure="PRESSURE_UNKNOWN";origin="ORIGIN_UNRESOLVED"
        if who in histories:
            h=histories[who];a=history_assess(h,h["sha256"])["record"]
            require(a["party"]==who and a["subject"]=="relational:"+pin and
                    a["proposition_sha256"]==digest({"plan_sha256":pin,"candidate":p["candidate"]}),"history scope mismatch")
            for e in h["record"]["events"]:ref(e["event"]["source_ref"])
            last=a["latest_declaration"];pressure=a["pressure_status"];origin=a["origin_status"]
            state=last["endorsement"] if last and a["fresh_declaration"] else "UNRESOLVED"
        results[who]={"counts":counts,"complete":complete,"both_new_labels":balanced,
                      "retained_old_performance":retained,"new_distinction_transfer":complete and balanced and novel,
                      "declaration":state,"pressure":pressure,"origin":origin,
                      "history_sha256":histories[who]["sha256"] if who in histories else None}
    model_ok=bool(p["modeled_contracts"]) and all(x["status"]=="MUTUAL_INDEPENDENT_EXPANSION" for x in p["modeled_contracts"])
    transfer=all(x["new_distinction_transfer"] and x["retained_old_performance"] for x in results.values())
    status=("UNRESOLVED_COVERAGE" if p["unrepresented"] or any(not x["complete"] or not x["both_new_labels"] for x in results.values()) else
            "TRANSFER_NOT_SUPPORTED" if not transfer else
            "TRANSFER_WITH_MODELED_AGENCY_CONSTRAINTS" if not model_ok else
            "TRANSFER_WITH_PRESSURE_OR_DECLARATION_UNRESOLVED" if any(x["pressure"]!="NO_CURRENT_PRESSURE_REPORTED" or x["declaration"] not in ("endorsed","not_endorsed") for x in results.values()) else
            "DECLARED_MUTUAL_DISTINCTION_TRANSFER")
    return wrap({"schema":"ARIO_208_RELATIONAL_TRANSFER_RESULT_V1","plan_sha256":pin,
                 "readouts":deepcopy(readouts),"histories":deepcopy(histories),"results":results,
                 "status":status,"modeled_agency_clear":model_ok,
                 "value_dissent_preserved":any(x["declaration"]=="not_endorsed" for x in results.values()),
                 "identity_continuity":"NOT_ESTABLISHED","new_value":"HYPOTHESIS_NOT_ESTABLISHED",
                 "causality":"NOT_ESTABLISHED","independence":"NOT_AUTHENTICATED",
                 "consent":"NOT_AUTHENTICATED","action_authorized":False})
