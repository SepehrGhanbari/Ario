"""v0.35: longitudinal preference-origin hypotheses and current declaration review.

Evidence is caller-attributed and ordered, not authenticated. Do not infer
mental states, causal pressure, or consent from silence, timing, or setting.
The v0.32 review and v0.30 negotiation engine remain the only adoption path.
"""
from copy import deepcopy
from predictive_revision import digest
from semantic_review_v32 import resolve,revise

SCHEMA="ARIO_208_PREFERENCE_HISTORY_V1"
ORIGINS=("preexisting","newly_formed","changed_existing","unknown")
ENDORSEMENTS=("endorsed","not_endorsed","unsure","not_asked")
PRESSURE=("reported","none_reported","unknown")
SETTINGS=("private","shared","unknown")
EXPOSURES=("information","new_option","interaction","pressure_report","other")
HEX=set("0123456789abcdef")

def _str(x,n=2000):
    if type(x) is not str or not x.strip() or len(x)>n:raise ValueError("Invalid text")
    return x

def _hash(x):
    return type(x) is str and len(x)==64 and set(x)<=HEX

def _wrap(record):
    return {"record":record,"sha256":digest(record)}

def start(party,subject,*,proposition_sha256=None):
    if proposition_sha256 is not None and not _hash(proposition_sha256):raise ValueError("Invalid proposition digest")
    return _wrap({"schema":SCHEMA,"party":_str(party,200),"subject":_str(subject,200),
                  "proposition_sha256":proposition_sha256,
                  "events":[],"ordering":"CALLER_DECLARED_SEQUENCE",
                  "authenticity":"NOT_AUTHENTICATED","action_authorized":False})

def _event(e,party,subject,proposition_sha256):
    common={"id","kind","party","subject","source_ref","statement","proposition_sha256"}
    if not isinstance(e,dict) or not common<=set(e):raise ValueError("Malformed event")
    for k in ("id","source_ref","statement"):_str(e[k],2000 if k=="statement" else 400)
    if e["party"]!=party or e["subject"]!=subject or e["proposition_sha256"]!=proposition_sha256:
        raise ValueError("History scope mismatch")
    if e["kind"]=="declaration":
        if set(e)!=common|{"endorsement","origin","pressure","setting","influence","review_binding"}:
            raise ValueError("Invalid declaration fields")
        for k,allowed in (("endorsement",ENDORSEMENTS),("origin",ORIGINS),("pressure",PRESSURE),
                          ("setting",SETTINGS),("influence",("learning","interaction","other","none_reported","unknown"))):
            if e[k] not in allowed:raise ValueError("Invalid declaration value")
        b=e["review_binding"]
        if b is not None and (not isinstance(b,dict) or set(b)!={"packet_sha256","candidate_id"} or
                              not all(_hash(x) for x in b.values())):
            raise ValueError("Invalid review binding")
    elif e["kind"]=="exposure":
        if set(e)!=common|{"exposure","reporter"} or e["exposure"] not in EXPOSURES:
            raise ValueError("Invalid exposure")
        _str(e["reporter"],200)
    else:raise ValueError("Unknown event kind")
    return deepcopy(e)

def _append_record(history,event):
    r=deepcopy(history["record"])
    if len(r["events"])>=64:raise ValueError("History limit")
    e=_event(event,r["party"],r["subject"],r["proposition_sha256"])
    if any(x["event"]["id"]==e["id"] or x["event"]["source_ref"]==e["source_ref"] for x in r["events"]):
        raise ValueError("Repeated event ID or source reference")
    r["events"].append({"sequence":len(r["events"]),"previous_sha256":history["sha256"],"event":e})
    return _wrap(r)

def _read(history,h):
    if not isinstance(history,dict) or set(history)!={"record","sha256"}:raise ValueError("Invalid history")
    r=history["record"]
    if not isinstance(r,dict) or r.get("schema")!=SCHEMA or history["sha256"]!=h or digest(r)!=h:
        raise ValueError("History digest mismatch")
    replay=start(r["party"],r["subject"],proposition_sha256=r["proposition_sha256"])
    if not isinstance(r["events"],list) or len(r["events"])>64:raise ValueError("Invalid event list")
    for row in r["events"]:
        replay=_append_record(replay,row["event"])
    if replay!=history:raise ValueError("History replay mismatch")
    return r

def append(history,h,event):
    _read(history,h)
    return _append_record(history,event)

def assess(history,h):
    r=_read(history,h);events=[x["event"] for x in r["events"]]
    decl=[(i,x) for i,x in enumerate(events) if x["kind"]=="declaration"]
    exposures=[(i,x) for i,x in enumerate(events) if x["kind"]=="exposure"]
    first=exposures[0][0] if exposures else None
    # Only explicit pre-exposure observations, never absence of a record.
    prior=[x for i,x in decl if first is not None and i<first]
    before_yes=[x["id"] for x in prior if x["endorsement"]=="endorsed"]
    before_no=[x["id"] for x in prior if x["endorsement"]=="not_endorsed"]
    latest=decl[-1][1] if decl else None
    li=decl[-1][0] if decl else -1
    # Retain contradictory retrospective accounts instead of choosing a winner.
    prior_claim=[x["id"] for _,x in decl if x["origin"]=="preexisting"]
    new_claim=[x["id"] for _,x in decl if x["origin"]=="newly_formed"]
    change_claim=[x["id"] for _,x in decl if x["origin"]=="changed_existing"]
    rivals=[
        {"kind":"PREEXISTING_DISCOVERED","support":before_yes+prior_claim,
         "tension":before_no+new_claim,"caveat":"An earlier non-endorsement need not disprove a latent preference."},
        {"kind":"NEWLY_FORMED","support":before_no+new_claim,
         "tension":before_yes+prior_claim,"caveat":"Earlier non-endorsement plus later endorsement does not prove internal origin."},
        {"kind":"EXISTING_PREFERENCE_CHANGED","support":change_claim,
         "tension":new_claim,"caveat":"A change of expression may differ from a change of preference."},
        {"kind":"ORIGIN_UNRESOLVED","support":[],"tension":[],
         "caveat":"Unobserved mental states, incomplete histories and other explanations remain possible."}
    ]
    conflict=bool((prior_claim and new_claim) or (before_yes and new_claim) or
                  (before_yes and before_no) or (before_no and prior_claim))
    if conflict:origin="CONFLICTING_DECLARATIONS"
    elif latest and latest["endorsement"]=="endorsed" and before_yes:
        origin="PRIOR_ENDORSEMENT_RECORDED"
    elif latest and latest["endorsement"]=="endorsed" and latest["origin"]=="newly_formed" and before_no:
        origin="FORMATION_SELF_REPORTED_WITH_EARLIER_NONENDORSEMENT"
    elif latest and latest["endorsement"]=="endorsed" and latest["origin"]=="newly_formed":
        origin="FORMATION_SELF_REPORTED_BASELINE_INCOMPLETE"
    elif latest and latest["endorsement"]=="endorsed" and latest["origin"]=="preexisting":
        origin="PREEXISTENCE_SELF_REPORTED"
    elif latest and latest["endorsement"]=="endorsed" and latest["origin"]=="changed_existing":
        origin="CHANGE_SELF_REPORTED"
    else:origin="ORIGIN_UNRESOLVED"
    pressure=[(i,x["id"]) for i,x in enumerate(events)
              if (x["kind"]=="declaration" and x["pressure"]=="reported") or
                 (x["kind"]=="exposure" and x["exposure"]=="pressure_report")]
    last_pressure=pressure[-1][0] if pressure else -1
    reaffirmed=bool(pressure and latest and li>last_pressure and latest["endorsement"]=="endorsed"
                    and latest["setting"]=="private" and latest["pressure"]=="none_reported")
    if reaffirmed:pressure_status="PRIVATE_REAFFIRMATION_AFTER_REPORTED_PRESSURE"
    elif pressure:pressure_status="REPORTED_PRESSURE_UNRESOLVED"
    elif latest and latest["pressure"]=="none_reported":pressure_status="NO_CURRENT_PRESSURE_REPORTED"
    else:pressure_status="PRESSURE_UNKNOWN"
    changes=[]
    for (_,a),(_,b) in zip(decl,decl[1:]):
        if a["endorsement"]!=b["endorsement"]:
            changes.append({"from":a["id"],"to":b["id"],"from_value":a["endorsement"],
                            "to_value":b["endorsement"],"setting_changed":a["setting"]!=b["setting"]})
    context_variation=any(a["setting"]!=b["setting"] and {a["setting"],b["setting"]}=={"private","shared"}
                          and {a["endorsement"],b["endorsement"]}=={"endorsed","not_endorsed"}
                          for (_,a),(_,b) in zip(decl,decl[1:]))
    influence=[{"event_id":x["id"],"reported_kind":x["influence"]} for _,x in decl
               if x["influence"] not in ("unknown","none_reported")]
    questions=[]
    if origin in ("ORIGIN_UNRESOLVED","CONFLICTING_DECLARATIONS","FORMATION_SELF_REPORTED_BASELINE_INCOMPLETE"):
        questions.append("Did this outcome matter before this conversation, become important during it, or is that unclear? None of these is also valid.")
    if pressure_status in ("REPORTED_PRESSURE_UNRESOLVED","PRESSURE_UNKNOWN") or context_variation:
        questions.append("Would you want to state a different preference, wait, or decline if you could do so without needing to justify yourself? You need not answer.")
    if exposures:
        questions.append("What, if anything, changed your view: new information, a new possibility, another person's input, or something else? It is fine not to know.")
    # The latest declaration may precede a new exposure. Do not silently carry
    # a stale confirmation across a newly declared change in circumstances.
    fresh=bool(latest and li==len(events)-1)
    return _wrap({"schema":"ARIO_208_PREFERENCE_ORIGIN_ASSESSMENT_V1","history_sha256":h,
                  "party":r["party"],"subject":r["subject"],"proposition_sha256":r["proposition_sha256"],"origin_status":origin,
                  "origin_rivals":rivals,"prior_endorsement_ids":before_yes,
                  "prior_nonendorsement_ids":before_no,"first_exposure_id":events[first]["id"] if first is not None else None,
                  "pressure_status":pressure_status,"pressure_report_ids":[x[1] for x in pressure],
                  "context_sensitive_expression":context_variation,"reported_influences":influence,
                  "endorsement_changes":changes,"latest_declaration":latest,"fresh_declaration":fresh,
                  "questions":questions,"causal_origin":"NOT_IDENTIFIED","freedom_or_consent":"NOT_AUTHENTICATED",
                  "action_authorized":False})

def review_update(agenda,h,packet,ph,decision,history,hh):
    """Single-need bridge to v0.32; no changes to origin-independent preference
    merely because its history is unknown. Direct unresolved pressure pauses
    this proposed edit, not the person's right to express a preference.
    """
    result=resolve(agenda,h,packet,ph,decision)
    a=assess(history,hh)["record"]
    if a["party"]!=result["response"]["party"]:raise ValueError("Review party mismatch")
    status="NO_CONFIRMED_EDIT"
    adopt=False
    if result["status"]=="DECLARED_EXACT_CONFIRMATION":
        candidate=next(x for x in packet["record"]["candidates"] if x["id"]==decision["candidate_id"])
        patch=candidate["patch"]
        # This interface deliberately covers one need; the existing v0.32
        # interface remains available for other confirmed structured changes.
        if set(patch)-{"new_needs","need_updates"}:
            raise ValueError("This review covers one need only")
        edits=[x["id"] for x in patch.get("new_needs",[])]+[x["need_id"] for x in patch.get("need_updates",[])]
        if edits!=[a["subject"]] or a["proposition_sha256"]!=digest(patch):
            raise ValueError("Review subject or exact proposition mismatch")
        last=a["latest_declaration"]
        binding={"packet_sha256":ph,"candidate_id":decision["candidate_id"]}
        if not last or not a["fresh_declaration"] or last["review_binding"]!=binding or last["source_ref"]!=decision["source_ref"] or last["statement"]!=decision["statement"]:
            status="FRESH_BOUND_DECLARATION_REQUIRED"
        elif last["endorsement"]!="endorsed":status="CURRENT_ENDORSEMENT_NOT_DECLARED"
        elif a["pressure_status"]=="REPORTED_PRESSURE_UNRESOLVED":status="PRESSURE_REVIEW_REQUIRED"
        else:
            status="CURRENT_DECLARATION_ACCEPTED_FOR_MODEL_ONLY";adopt=True
    # Do not turn a blocked confirmation into a v0.30 structured declaration.
    z=revise(agenda,h,[{"packet":packet,"packet_sha256":ph,"decision":decision if adopt else None}])
    return _wrap({"schema":"ARIO_208_PREFERENCE_UPDATE_V1","history_sha256":hh,
                  "assessment":a,"review_sha256":ph,"submitted_decision":deepcopy(decision),
                  "status":status,"structured_edit_adopted":adopt,"revision":z,
                  "origin_is_not_a_precondition":True,"consent":"NOT_AUTHENTICATED","action_authorized":False})
