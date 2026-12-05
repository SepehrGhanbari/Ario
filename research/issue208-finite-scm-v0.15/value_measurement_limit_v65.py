"""v0.65: audit lossy scalar representations and declared measurement effects."""
from copy import deepcopy
from itertools import combinations
from value_method_v64 import evaluate as method_evaluate
from preference_evolution_v35 import assess as history_assess
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_VALUE_MEASUREMENT_LIMIT_V1"
ARMS=("private_reference","sham","metric_exposed","withdrawal")
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=160

def freeze(args,parent,rh,contract):
    r=parent["record"]
    require(rh==parent["sha256"]==digest(r) and method_evaluate(*args,r["holdout"])==parent,"method replay mismatch")
    p=args[5]["record"];f=args[7]["record"]
    refs=set(f["used_refs"])
    for hs in r["holdout"].values():
        for h in hs.values():refs.update(e["event"]["source_ref"] for e in h["record"]["events"])
    c=deepcopy(contract)
    require(type(c) is dict and set(c)=={"source_ref","metric","profiles","permission","unrepresented"},"bad contract")
    def ref(x):
        require(text(x) and x not in refs,"reused reference");refs.add(x)
    ref(c["source_ref"]);require(text(c["metric"]),"bad metric")
    require(type(c["profiles"]) is list and 2<=len(c["profiles"])<=12,"profile bound")
    ids=set()
    for x in c["profiles"]:
        require(type(x) is dict and set(x)=={"id","description","score","source_ref"} and
                text(x["id"]) and x["id"] not in ids and text(x["description"]) and
                type(x["score"]) is int and -100<=x["score"]<=100,"bad synthetic profile")
        ids.add(x["id"]);ref(x["source_ref"])
    readers=sorted(r["reports"])
    require(type(c["permission"]) is dict and set(c["permission"])==set(readers),"missing permission")
    for x in c["permission"].values():
        require(type(x) is dict and set(x)=={"state","source_ref"} and
                x["state"] in ("allowed","declined","unknown"),"bad permission")
        ref(x["source_ref"])
    missing=c["unrepresented"]
    require(type(missing) is list and len(missing)<=16 and all(text(x) for x in missing)
            and len(set(missing))==len(missing) and not set(missing)&set(readers),"bad missing roster")
    return wrap({"schema":SCHEMA,"method_result_sha256":rh,"contract":c,"readers":readers,
                 "prior_method_status":{k:v["status"] for k,v in r["reports"].items()},
                 "unrepresented":sorted(set(missing)|set(p["unrepresented"])),
                 "arms":list(ARMS),"used_refs":sorted(refs),"action_authorized":False})

def proposition(plan,who,profile,arm):
    p=plan["record"];c=p["contract"]
    require(who in p["readers"] and arm in ARMS,"bad scope")
    x=next((x for x in c["profiles"] if x["id"]==profile),None)
    require(x is not None,"unknown profile")
    return {"plan_sha256":plan["sha256"],"reader":who,"profile":profile,
            "description":x["description"],"arm":arm,
            "displayed_metric":({"name":c["metric"],"score":x["score"]} if arm=="metric_exposed" else None),
            "meaning":"OPTIONAL_DECLARATION_ABOUT_SYNTHETIC_PROFILE_NOT_PERSONAL_WORTH"}

def evaluate(args,parent,rh,plan,pin,histories):
    p=plan["record"];c=p["contract"]
    require(pin==plan["sha256"]==digest(p) and freeze(args,parent,rh,c)==plan,"plan replay mismatch")
    require(type(histories) is dict and set(histories)<=set(p["readers"]),"bad reader scope")
    refs=set(p["used_refs"]);reports={}
    keys={x["id"]+":"+a for x in c["profiles"] for a in ARMS}
    for who in p["readers"]:
        hs=histories.get(who,{})
        require(type(hs) is dict and set(hs)<=keys,"bad history scope")
        permission=c["permission"][who]["state"]
        # Do not solicit, ingest or retain measurement data when permission
        # was declined or is unknown. Refusal is not a negative label.
        if permission!="allowed":
            require(not hs,"readouts supplied without declared permission")
            reports[who]={"status":"MEASUREMENT_DECLINED" if permission=="declined" else "PERMISSION_UNRESOLVED",
                          "readings":None,"collisions":None,"changes":None}
            continue
        rows={}
        for x in c["profiles"]:
            row={}
            for arm in ARMS:
                key=x["id"]+":"+arm;label=None;state="MISSING";pressure="PRESSURE_UNKNOWN"
                if key in hs:
                    h=hs[key];a=history_assess(h,h["sha256"])["record"]
                    require(a["party"]==who and a["subject"]=="measurement:"+key and
                        a["proposition_sha256"]==digest(proposition(plan,who,x["id"],arm)),"history mismatch")
                    for e in h["record"]["events"]:
                        ref=e["event"]["source_ref"];require(ref not in refs,"reused reference");refs.add(ref)
                    last=a["latest_declaration"];pressure=a["pressure_status"]
                    if last and a["fresh_declaration"]:
                        state=last["endorsement"]
                        if pressure=="NO_CURRENT_PRESSURE_REPORTED" and not a["pressure_report_ids"] and last["setting"]=="private":
                            if state in ("endorsed","not_endorsed"):label=int(state=="endorsed")
                row[arm]={"label":label,"declaration":state,"pressure":pressure}
            rows[x["id"]]=row
        labels={k:{a:v["label"] for a,v in z.items()} for k,z in rows.items()}
        complete=all(None not in z.values() for z in labels.values())
        stable={k for k,z in labels.items() if z["private_reference"] is not None and z["private_reference"]==z["sham"]}
        collisions=[]
        for a,b in combinations(c["profiles"],2):
            x,y=a["id"],b["id"]
            if a["score"]==b["score"] and x in stable and y in stable and labels[x]["private_reference"]!=labels[y]["private_reference"]:
                collisions.append({"profiles":[x,y],"shared_score":a["score"],
                                   "reference_labels":[labels[x]["private_reference"],labels[y]["private_reference"]]})
        changes={}
        for k,z in labels.items():
            if None in z.values():changes[k]="UNKNOWN"
            elif k not in stable:changes[k]="SHAM_SHIFT"
            elif z["metric_exposed"]==z["private_reference"]:
                changes[k]="NO_OBSERVED_SHIFT" if z["withdrawal"]==z["private_reference"] else "WITHDRAWAL_ONLY_SHIFT"
            else:changes[k]="EXPOSURE_ASSOCIATED_REVERSAL" if z["withdrawal"]==z["private_reference"] else "PERSISTENT_RECORDED_SHIFT"
        status=("UNRESOLVED_COVERAGE" if not complete or p["unrepresented"] else
                "LIMIT_WITNESS_IN_DECLARED_SCOPE" if collisions or any(v in ("EXPOSURE_ASSOCIATED_REVERSAL","PERSISTENT_RECORDED_SHIFT") for v in changes.values()) else
                "CONTROL_OR_WITHDRAWAL_SHIFT" if any(v in ("SHAM_SHIFT","WITHDRAWAL_ONLY_SHIFT") for v in changes.values()) else
                "NO_LIMIT_WITNESS_IN_DECLARED_SCOPE")
        reports[who]={"status":status,"readings":rows,"collisions":collisions,"changes":changes}
    return wrap({"schema":"ARIO_208_VALUE_MEASUREMENT_LIMIT_RESULT_V1","plan_sha256":pin,
        "histories":deepcopy(histories),"reports":reports,
        "scope":"DECLARED_SYNTHETIC_PROFILES_NOT_PERSONAL_WORTH",
        "causal_measurement_effect":"NOT_IDENTIFIED","complete_value_representation":"NOT_ESTABLISHED",
        "unknown_is_zero":False,"refusal_is_negative_label":False,"forced_measurement_authorized":False,
        "ranking_people_authorized":False,"adoption":"NONE","action_authorized":False})
