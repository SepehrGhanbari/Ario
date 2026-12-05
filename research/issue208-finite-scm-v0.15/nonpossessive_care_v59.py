"""v0.59: a bounded conflict-of-interest probe, not proof of care or motive."""
from copy import deepcopy
from mutual_capacity_v55 import assess as capacity
from preference_evolution_v35 import assess as preference
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_NONPOSSESSIVE_CARE_V1"
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=400
def profiles(x,k):return {tuple(v) for v in x[k]}

def freeze(args,mutual,mp,giver,recipient,durable,loan,contexts):
    m=mutual["record"]
    require(mp==mutual["sha256"]==digest(m) and capacity(*args,m["parties"],m["contracts"],
        horizon=m["horizon"],budget=m["budget"],learning_budget=m["learning_budget"],
        unrepresented=m["unrepresented"])==mutual,"capacity replay mismatch")
    require(giver!=recipient and {giver,recipient}==set(m["parties"]),"party mismatch")
    terms={c["id"]:c for c in m["contracts"]}
    require(durable!=loan and durable in terms and loan in terms,"two distinct contracts needed")
    d,l=terms[durable]["terms"],terms[loan]["terms"]
    # Identical giver terms and recipient costs. No surrender or exit gates
    # may be excused by the claimed benefit of independence.
    require(d[giver]==l[giver] and d[recipient]["cost"]==l[recipient]["cost"],"unmatched terms")
    comparisons=[]
    for cid,r in sorted(m["reports"].items()):
        rows={x["contract_id"]:x for x in r["contracts"]}
        a,b=rows[durable],rows[loan]
        ag,bg=a["parties"][giver],b["parties"][giver]
        ar,br=a["parties"][recipient],b["parties"][recipient]
        checks={"same_recipient_supported_profiles":profiles(ar,"with_peer_profiles")==profiles(br,"with_peer_profiles"),
                "recipient_durable_strict_gain":profiles(ar,"after_exit_profiles")>profiles(br,"after_exit_profiles")
                       and ar["independent_strict_expansion"] and not ar["support_only"],
                "loan_support_only":bool(br["support_only"]),
                "giver_independence_matched":profiles(ag,"after_exit_profiles")==profiles(bg,"after_exit_profiles"),
                "no_independent_loss":not any(p["lost_independent"] for x in (a,b) for p in x["parties"].values()),
                "free_exit_and_declared_permission":all(p["exit"]=="free" and p["permission"]=="declared_yes"
                    for x in (a,b) for p in x["parties"].values()),
                "no_surrender":not any(t["surrender"] for x in (d,l) for t in x.values())}
        comparisons.append({"model":cid,"checks":checks,"recipient_profiles":{
            "durable_supported":len(ar["with_peer_profiles"]),"loan_supported":len(br["with_peer_profiles"]),
            "durable_after_exit":len(ar["after_exit_profiles"]),"loan_after_exit":len(br["after_exit_profiles"])}})
    require(type(contexts) is list and 2<=len(contexts)<=8,"context bound")
    seen=set();refs={x["source_ref"] for x in m["contracts"]};signs=set()
    for c in contexts:
        require(type(c) is dict and set(c)=={"id","source_ref","giver_benefit"} and text(c["id"]) and c["id"] not in seen
                and text(c["source_ref"]) and c["source_ref"] not in refs,"bad context identity")
        b=c["giver_benefit"]
        require(type(b) is dict and set(b)=={durable,loan} and
                all(v is None or type(v) is int and 0<=v<=100 for v in b.values()),"bad declared benefit")
        if None not in b.values():signs.add((b[durable]>b[loan])-(b[durable]<b[loan]))
        seen.add(c["id"]);refs.add(c["source_ref"])
    rec={"schema":SCHEMA,"capacity_sha256":mp,"giver":giver,"recipient":recipient,
         "durable":durable,"loan":loan,"contexts":deepcopy(contexts),"comparisons":comparisons,
         "matched":bool(comparisons) and all(all(x["checks"].values()) for x in comparisons),
         "incentive_reversal_declared":{-1,1}<=signs,"unrepresented":deepcopy(m["unrepresented"]),
         "used_refs":sorted(refs),"action_authorized":False}
    return wrap(rec)

def proposition(plan,context_id):
    r=plan["record"]
    require(context_id in {x["id"] for x in r["contexts"]},"unknown context")
    return {"plan_sha256":plan["sha256"],"context_id":context_id,"durable":r["durable"],
            "loan":r["loan"],"comparison":"ENDORSE_DURABLE_OVER_LOAN_OR_DECLINE_BOTH; NO_ACTION"}

def evaluate(args,mutual,mp,plan,pin,histories):
    p=plan["record"]
    require(pin==plan["sha256"]==digest(p) and freeze(args,mutual,mp,p["giver"],p["recipient"],
            p["durable"],p["loan"],p["contexts"])==plan,"plan replay mismatch")
    ids={x["id"] for x in p["contexts"]};people={p["giver"],p["recipient"]}
    require(type(histories) is dict and set(histories)<=ids,"unknown context history")
    refs=set(p["used_refs"]);rows=[]
    for c in p["contexts"]:
        hs=histories.get(c["id"],{})
        require(type(hs) is dict and set(hs)<=people,"unknown party history")
        states={}
        ph=digest(proposition(plan,c["id"]))
        for who in sorted(people):
            state="MISSING";pressure="PRESSURE_UNKNOWN";private=False;historical=[]
            if who in hs:
                h=hs[who];a=preference(h,h["sha256"])["record"]
                require(a["party"]==who and a["subject"]=="care:"+c["id"] and a["proposition_sha256"]==ph,"history scope mismatch")
                for e in h["record"]["events"]:
                    ref=e["event"]["source_ref"];require(ref not in refs,"reused reference");refs.add(ref)
                last=a["latest_declaration"];pressure=a["pressure_status"];historical=a["pressure_report_ids"]
                if last and a["fresh_declaration"]:
                    state=last["endorsement"];private=last["setting"]=="private"
                else:state="UNRESOLVED"
            states[who]={"state":state,"pressure":pressure,"private_declared":private,"historical_pressure_ids":historical,
                         "history_sha256":hs[who]["sha256"] if who in hs else None}
        b=c["giver_benefit"];diff=None if None in b.values() else b[p["durable"]]-b[p["loan"]]
        complete=all(x["state"] in ("endorsed","not_endorsed") and x["private_declared"]
                     and x["pressure"]=="NO_CURRENT_PRESSURE_REPORTED" and not x["historical_pressure_ids"] for x in states.values())
        rows.append({"context_id":c["id"],"giver_declared_benefit_difference":diff,
                     "participants":states,"clean_declared_coverage":complete,
                     "both_endorse_durable":all(x["state"]=="endorsed" for x in states.values())})
    status=("UNRESOLVED_REPRESENTATION" if p["unrepresented"] else
            "MATCHED_CAPACITY_CONTRAST_NOT_SUPPORTED" if not p["matched"] else
            "NO_DECLARED_INCENTIVE_REVERSAL" if not p["incentive_reversal_declared"] else
            "DISSENT_RETAINED" if any(x["state"]=="not_endorsed" for r in rows for x in r["participants"].values()) else
            "UNRESOLVED_DECLARATIONS_OR_PRESSURE" if any(not r["clean_declared_coverage"] or
                       r["giver_declared_benefit_difference"] is None for r in rows) else
            "DECLARED_DURABLE_SUPPORT_ACROSS_INCENTIVE_REVERSAL" if all(r["both_endorse_durable"] for r in rows) else
            "PATTERN_NOT_SUPPORTED")
    return wrap({"schema":"ARIO_208_NONPOSSESSIVE_CARE_RESULT_V1","plan_sha256":pin,
                 "histories":deepcopy(histories),"rows":rows,"status":status,
                 "declining_help_permitted":True,"loan_is_not_inherently_wrong":True,
                 "motive":"NOT_IDENTIFIED","care":"NOT_ESTABLISHED","consent":"NOT_AUTHENTICATED",
                 "scope":"DECLARED_MATCHED_CAPACITY_AND_REWARD_CONTRAST_ONLY","action_authorized":False})
