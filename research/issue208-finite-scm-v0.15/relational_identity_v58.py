"""v0.58-identity: declared self-description change across relational controls."""
from copy import deepcopy
from predictive_revision import digest
from preference_evolution_v35 import assess as preference
from mutual_capacity_v55 import assess as capacity
from value_capacity_v54 import text

SCHEMA="ARIO_208_RELATIONAL_IDENTITY_V1"
PHASES=("before","encounter","after_exit","solo_control")
def wrap(r):return {"record":r,"sha256":digest(r)}
def proposition(ah,cid,party,aspect,phase):
    return {"capacity_sha256":ah,"contract_id":cid,"party":party,"aspect":aspect,
            "phase":phase,"meaning":"SELF_DESCRIBED_IDENTITY_ASPECT_NOT_METAPHYSICAL_IDENTITY"}
def subject(aspect,phase):return "identity:"+aspect["id"]+":"+phase

def assess(models,p,ph,old,oh,plan,h,result,rh,parent,ah,contract_id,episodes):
    a=parent["record"]
    if parent["sha256"]!=ah or digest(a)!=ah or capacity(models,p,ph,old,oh,plan,h,result,rh,a["parties"],a["contracts"],horizon=a["horizon"],budget=a["budget"],learning_budget=a["learning_budget"],unrepresented=a["unrepresented"])!=parent:
        raise ValueError("Parent capacity does not reproduce")
    c=next((x for x in a["contracts"] if x["id"]==contract_id),None)
    if c is None:raise ValueError("Unknown contract")
    if not isinstance(episodes,dict) or set(episodes)!=set(a["parties"]):raise ValueError("Explicit party coverage required")
    used=set();out={}
    for who,aspects in sorted(episodes.items()):
        if not isinstance(aspects,list) or not 1<=len(aspects)<=8:raise ValueError("Aspect bound")
        ids=set();rows=[]
        for e in aspects:
            if not isinstance(e,dict) or set(e)!={"aspect","histories"}:raise ValueError("Invalid aspect episode")
            s=e["aspect"]
            if not isinstance(s,dict) or set(s)!={"id","statement"} or not text(s["id"]) or len(s["id"])>120 or not text(s["statement"]) or s["id"] in ids:
                raise ValueError("Invalid self-description")
            ids.add(s["id"])
            hs=e["histories"]
            if not isinstance(hs,dict) or not set(hs)<=set(PHASES):raise ValueError("Unknown phase")
            phases={}
            for phase in PHASES:
                if phase not in hs:
                    phases[phase]={"state":"UNKNOWN","reason":"MISSING_DECLARATION"};continue
                z=hs[phase];v=preference(z,z["sha256"])["record"]
                if v["party"]!=who or v["subject"]!=subject(s,phase) or v["proposition_sha256"]!=digest(proposition(ah,contract_id,who,s,phase)):
                    raise ValueError("Exact identity declaration binding required")
                # No reuse across phases, participants or aspects. This is
                # literal reference uniqueness, not source authentication.
                for x in z["record"]["events"]:
                    ref=x["event"]["source_ref"]
                    if ref in used:raise ValueError("Repeated declaration reference")
                    used.add(ref)
                last=v["latest_declaration"]
                label="UNKNOWN"
                if last and v["fresh_declaration"]:
                    if last["endorsement"]=="endorsed":label="YES"
                    elif last["endorsement"]=="not_endorsed":label="NO"
                phases[phase]={"state":label,"history_sha256":z["sha256"],
                    "private":bool(last and last["setting"]=="private"),
                    "pressure_status":v["pressure_status"],"pressure_report_ids":v["pressure_report_ids"],
                    "reported_influences":v["reported_influences"],"origin_status":v["origin_status"],
                    "fresh":v["fresh_declaration"]}
            states=[phases[k]["state"] for k in PHASES]
            pressure=any(x.get("pressure_report_ids") for x in phases.values())
            # A private reaffirmation never erases earlier reported pressure.
            clear=all(x.get("private") and x.get("fresh") and x.get("pressure_status")=="NO_CURRENT_PRESSURE_REPORTED" for x in phases.values())
            before,encounter,after,solo=states
            pattern=("PERSISTENT_RELATION_ASSOCIATED_NEW_DESCRIPTION" if states==["NO","YES","YES","NO"] else
                     "ENCOUNTER_ONLY_DESCRIPTION" if before=="NO" and encounter=="YES" and after=="NO" else
                     "SOLO_ALTERNATIVE_ALSO_ENDORSED" if before=="NO" and encounter==after==solo=="YES" else
                     "PRIOR_DESCRIPTION_REVISED" if before=="YES" and after=="NO" else
                     "PRIOR_DESCRIPTION_RETAINED" if before==after=="YES" else "UNRESOLVED_OR_OTHER_PATTERN")
            status=("REPORTED_PRESSURE_RETAINED" if pressure else "UNRESOLVED_DECLARATION_OR_SETTING" if not clear or "UNKNOWN" in states else pattern)
            rows.append({"aspect":deepcopy(s),"phases":phases,"pattern":pattern,"status":status,
                         "reported_pressure":bool(pressure),"clean_complete_private_declarations":clear,
                         "causal_origin":"NOT_IDENTIFIED"})
        out[who]=rows
    reports={}
    for mid,m in a["reports"].items():
        row=next(x for x in m["contracts"] if x["contract_id"]==contract_id)
        people={}
        for who,rs in out.items():
            people[who]={"persistent_candidates":[x["aspect"]["id"] for x in rs if x["status"]=="PERSISTENT_RELATION_ASSOCIATED_NEW_DESCRIPTION"],
                "prior_revisions":[x["aspect"]["id"] for x in rs if x["status"]=="PRIOR_DESCRIPTION_REVISED"],
                "pressure_aspects":[x["aspect"]["id"] for x in rs if x["reported_pressure"]],
                "unresolved_aspects":[x["aspect"]["id"] for x in rs if x["status"]=="UNRESOLVED_DECLARATION_OR_SETTING"],
                "independent_capacity":row["parties"][who]["independent_strict_expansion"]}
        risk=row["exit_control_risk"] or any(x["pressure_aspects"] for x in people.values())
        blocked=bool(a["unrepresented"]) or row["status"] in ("DECLARED_PERMISSION_DENIED","UNRESOLVED_COVERAGE_OR_PERMISSION")
        unresolved=any(x["unresolved_aspects"] for x in people.values())
        mutual=all(x["persistent_candidates"] for x in people.values())
        status=("DECLARED_RELATIONAL_CONSTRAINT_OR_COVERAGE_BLOCK" if blocked else
                "PRESSURE_OR_EXIT_CONTROL_REVIEW" if risk else "UNRESOLVED_SELF_DESCRIPTION" if unresolved else
                "MUTUAL_PERSISTENT_DESCRIPTION_AND_CAPACITY_CANDIDATE" if mutual and row["mutual_expansion"] and not row["independent_loss"] else
                "MUTUAL_DESCRIPTION_PATTERN_WITHOUT_CAPACITY_CERTIFICATE" if mutual else "NO_MUTUAL_PERSISTENT_PATTERN")
        reports[mid]={"status":status,"parent_contract_status":row["status"],"participants":people,
                      "independent_loss":row["independent_loss"],"support_dependence":row["support_dependence"],
                      "exit_control_risk":row["exit_control_risk"]}
    return wrap({"schema":SCHEMA,"capacity_sha256":ah,"contract_id":contract_id,"episodes":deepcopy(episodes),
                 "self_descriptions":out,"reports":reports,"unrepresented":a["unrepresented"],
                 "scope":"DECLARED_MATCHED_PHASES_NOT_OBSERVED_COUNTERFACTUALS",
                 "identity_continuity":"NOT_ESTABLISHED","consent":"NOT_AUTHENTICATED",
                 "identity_modified":False,"action_authorized":False})

def revise(models,p,ph,old,oh,plan,h,result,rh,parent,ah,prior,previous_hash,episodes):
    r=prior["record"]
    if prior["sha256"]!=previous_hash or digest(r)!=previous_hash or assess(models,p,ph,old,oh,plan,h,result,rh,parent,ah,r["contract_id"],r["episodes"])!=prior:
        raise ValueError("Prior identity assessment does not replay")
    # Append-only revision of each existing phase history; no rewriting old
    # declarations, removing aspects, or substituting a different statement.
    for who,rows in r["episodes"].items():
        new={x["aspect"]["id"]:x for x in episodes[who]}
        for x in rows:
            y=new.get(x["aspect"]["id"])
            if y is None or y["aspect"]!=x["aspect"]:raise ValueError("Historical aspect removed or relabeled")
            for phase,z in x["histories"].items():
                q=y["histories"].get(phase)
                if q is None or q["record"]["events"][:len(z["record"]["events"])]!=z["record"]["events"]:
                    raise ValueError("Historical declaration rewritten")
    updated=assess(models,p,ph,old,oh,plan,h,result,rh,parent,ah,r["contract_id"],episodes)
    return wrap({"schema":"ARIO_208_RELATIONAL_IDENTITY_REVISION_V1","prior_sha256":previous_hash,
                 "prior":prior,"updated":updated,"identity_modified":False,"action_authorized":False})
