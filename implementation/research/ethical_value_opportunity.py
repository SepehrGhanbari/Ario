"""Construct optional, reversible simulated experiences from imagined paths.

A working local state machine, not a live intervention or preference optimizer.
Novelty is relative to a declared inventory of available experience affordances.
"""
from dataclasses import dataclass, asdict
from copy import deepcopy
from research import ethical_constructive_imagination as imagination
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE = "ARIO-VALUE-OPPORTUNITY-0.1"
MAX_EVENTS = 64
MAX_INVENTORY = 32
AFFORDANCES = ("COMPARE", "PREVIEW", "REWIND", "STEP")


@dataclass(frozen=True)
class ExistingExperience:
    experience_id: str
    affordances: tuple[str, ...]
    basis_ref: str


def _seal(r):
    return dict(r, record_sha256=prevention._digest(r))


def _verified(r, expected):
    return (type(r) is dict and r.get("record_sha256")==expected
            and prevention._digest({k:v for k,v in r.items() if k!="record_sha256"})==expected)


def design(principles, *, expected_imagination_sha256, inventory, **inputs):
    """Recombine a modeled route with optional exploration affordances.

    Existing goals and harms remain unchanged. No preference or uptake score
    enters the generation, ordering, or selection of opportunities.
    """
    r={"profile":PROFILE,"status":"UNKNOWN","parent_sha256":None,
       "inventory":[],"opportunities":[],"unresolved":[],
       "value_created":"NOT_ESTABLISHED","action_authorization":"NONE",
       "runtime_rule_installed":False,"historical_mutation":"NONE"}
    p=imagination.assess(principles,**inputs)
    r["parent_sha256"]=p["record_sha256"]
    if p["record_sha256"]!=expected_imagination_sha256 or p["status"]=="UNKNOWN":
        r["unresolved"].append("IMAGINATION_REPLAY_MISMATCH")
        return _seal(r)
    if (type(inventory) is not tuple or len(inventory)>MAX_INVENTORY
            or not all(type(x) is ExistingExperience and paired._id(x.experience_id)
                and paired._id(x.basis_ref) and type(x.affordances) is tuple
                and all(a in AFFORDANCES for a in x.affordances)
                and len(set(x.affordances))==len(x.affordances) for x in inventory)
            or len({x.experience_id for x in inventory})!=len(inventory)):
        r["unresolved"].append("INVALID_EXPERIENCE_INVENTORY")
        return _seal(r)
    r["inventory"]=[asdict(x) for x in sorted(inventory,key=lambda x:x.experience_id)]
    w=inputs["world"]
    eligible=[x for x in p["paths"] if x["actions"] and
              x["disposition"]=="MODEL_COMPATIBLE_PATH"]
    if not eligible:
        r["status"]="NO_MODEL_COMPATIBLE_EXPERIENCE_PATH"
        return _seal(r)
    # The experience is an interactive model, including its counterfactual
    # before/after comparison, rather than execution of any route in the world.
    for path in eligible:
        affordances=("COMPARE","PREVIEW","REWIND","STEP")
        if any(set(affordances)<=set(x.affordances) for x in inventory):
            continue
        item={"path_id":path["path_id"],"affordances":list(affordances),
              "interests":[list(k) for k in w.interests],
              "states":deepcopy(path["forward_states"]),"actions":list(path["actions"]),
              "cost":path["cost"],"collateral":list(path["collateral"]),
              "experience_type":"REVERSIBLE_COUNTERFACTUAL_REHEARSAL",
              "novelty":"RELATIVE_TO_DECLARED_AFFORDANCE_INVENTORY",
              "scope":"LOCAL_SIMULATION_ONLY",
              "baseline_alternative":"DO_NOT_PARTICIPATE",
              "value_hypothesis":"Participant may find some aspect meaningful, or none.",
              "feedback_question":"What, if anything, mattered to you in this experience?",
              "feedback_optional":True}
        item["opportunity_id"]=prevention._digest(item)
        r["opportunities"].append(item)
    r["status"]=("OPTIONAL_EXPERIENCE_PROTOTYPES_AVAILABLE" if r["opportunities"]
                 else "EXISTING_AFFORDANCE_BUNDLE_AVAILABLE")
    return _seal(r)


def _opportunity(plan, expected, opportunity_id):
    if (not _verified(plan,expected) or plan.get("profile")!=PROFILE
            or plan.get("status")!="OPTIONAL_EXPERIENCE_PROTOTYPES_AVAILABLE"):
        raise ValueError("PLAN_DIGEST_OR_STATUS_MISMATCH")
    item=next((x for x in plan["opportunities"] if x["opportunity_id"]==opportunity_id),None)
    if item is None:
        raise ValueError("UNKNOWN_OPPORTUNITY")
    return item


def _initial(plan, item, session_id):
    return {"plan_sha256":plan["record_sha256"],"opportunity_id":item["opportunity_id"],
            "session_id":session_id,"phase":"OFFERED","cursor":0,
            "events":[],"display_mode":"CURRENT","feedback":None,"feedback_status":"NOT_REQUESTED",
            "value_endorsement":"NOT_INFERRED","external_effect":"NONE_SIMULATED_ONLY",
            "action_authorization":"NONE"}


def _apply(state,item,command,statement,source_ref):
    s=deepcopy(state)
    phase=s["phase"]
    # Leaving or declining does not require a reason or survey.
    if phase in ("DECLINED","WITHDRAWN","CLOSED"):
        raise ValueError("SESSION_CLOSED")
    # Reserve the final event for a terminal choice, including withdrawal.
    if len(s["events"])>=MAX_EVENTS-1 and command not in ("LEAVE","DECLINE","SKIP_FEEDBACK","FEEDBACK"):
        raise ValueError("SESSION_EVENT_LIMIT_EXIT_RESERVED")
    if command=="ACCEPT" and phase=="OFFERED":
        s["phase"]="EXPLORING"
    elif command=="DECLINE" and phase=="OFFERED":
        s["phase"]="DECLINED"
    elif command=="LEAVE" and phase in ("OFFERED","EXPLORING","FINISHED"):
        s["phase"]="WITHDRAWN"
        s["feedback_status"]="NOT_COLLECTED_AFTER_WITHDRAWAL"
    elif command in ("STEP","REWIND","COMPARE","PREVIEW") and phase=="EXPLORING":
        if command=="STEP":
            if s["cursor"]>=len(item["actions"]):
                raise ValueError("END_OF_SIMULATED_PATH")
            s["cursor"]+=1
            s["display_mode"]="CURRENT"
        elif command=="REWIND":
            if s["cursor"]==0:
                raise ValueError("START_OF_SIMULATED_PATH")
            s["cursor"]-=1
            s["display_mode"]="CURRENT"
        else:
            s["display_mode"]=command
    elif command=="FINISH" and phase=="EXPLORING":
        s["phase"]="FINISHED"
        s["feedback_status"]="OPTIONAL_AVAILABLE"
    elif command=="SKIP_FEEDBACK" and phase=="FINISHED":
        s["phase"]="CLOSED"
        s["feedback_status"]="DECLINED"
    elif command=="FEEDBACK" and phase=="FINISHED":
        if (type(statement) is not str or not 1<=len(statement.strip())<=2000
                or not paired._id(source_ref)):
            raise ValueError("EXPLICIT_FEEDBACK_REQUIRED")
        s["feedback"]={"statement":statement,"source_ref":source_ref,
                       "interpretation":"PARTICIPANT_DECLARED_ONLY"}
        s["feedback_status"]="DECLARED"
        s["phase"]="CLOSED"
    else:
        raise ValueError("COMMAND_NOT_AVAILABLE")
    if command!="FEEDBACK" and (statement is not None or source_ref is not None):
        raise ValueError("UNREQUESTED_FEEDBACK_FIELDS")
    if len(s["events"])>=MAX_EVENTS:
        raise ValueError("SESSION_EVENT_LIMIT")
    s["events"].append({"command":command,"statement":statement,"source_ref":source_ref})
    return s


def start(plan, *, expected_plan_sha256, opportunity_id, session_id):
    item=_opportunity(plan,expected_plan_sha256,opportunity_id)
    if not paired._id(session_id):
        raise ValueError("INVALID_SESSION_ID")
    return _seal(_initial(plan,item,session_id))


def _replay(plan,session):
    if type(session) is not dict or not _verified(session,session.get("record_sha256")):
        raise ValueError("SESSION_DIGEST_MISMATCH")
    item=_opportunity(plan,session["plan_sha256"],session["opportunity_id"])
    state=_initial(plan,item,session["session_id"])
    for event in session["events"]:
        state=_apply(state,item,**event)
    if _seal(state)!=session:
        raise ValueError("SESSION_REPLAY_MISMATCH")
    return state,item


def advance(plan,session,*,expected_session_sha256,command,statement=None,source_ref=None):
    if session.get("record_sha256")!=expected_session_sha256:
        raise ValueError("SESSION_PARENT_MISMATCH")
    state,item=_replay(plan,session)
    return _seal(_apply(state,item,command,statement,source_ref))


def view(plan,session):
    state,item=_replay(plan,session)
    phase,cursor=state["phase"],state["cursor"]
    result={"phase":phase,"commands":[],"simulation":None,"feedback_question":None,
            "preference_inference":"NONE","value_endorsement":"NOT_INFERRED"}
    if phase=="OFFERED":
        result["commands"]=["ACCEPT","DECLINE","LEAVE"]
        result["description"]="Optional local simulation; no external action."
    elif phase=="EXPLORING":
        result["commands"]=["PREVIEW","COMPARE","FINISH","LEAVE"]
        if cursor>0: result["commands"].append("REWIND")
        if cursor<len(item["actions"]): result["commands"].append("STEP")
        result["simulation"]={"interests":item["interests"],"initial":item["states"][0],
                              "current":item["states"][cursor],
                              "hypothetical_final":item["states"][-1],
                              "next_action":item["actions"][cursor] if cursor<len(item["actions"]) else None,
                              "step":cursor,"external_effect":"NONE",
                              "display_mode":state["display_mode"]}
        if state["display_mode"]=="PREVIEW":
            result["simulation"]["preview_states"]=item["states"][cursor:]
        elif state["display_mode"]=="COMPARE":
            result["simulation"]["change_from_initial"]=[y-x for x,y in zip(item["states"][0],item["states"][cursor])]
        if len(state["events"])>=MAX_EVENTS-1:
            result["commands"]=["LEAVE"]
    elif phase=="FINISHED":
        result["commands"]=["FEEDBACK","SKIP_FEEDBACK","LEAVE"]
        result["feedback_question"]=item["feedback_question"]
    return result


def learning_record(plan,session):
    """Export declared feedback only; no preference history or criterion edit.

    A later preference-origin review may consume this declaration as data.
    No feedback is treated as unknown, not a negative observation.
    """
    state,item=_replay(plan,session)
    return _seal({"profile":PROFILE,"session_sha256":session["record_sha256"],
                  "opportunity_id":item["opportunity_id"],"phase":state["phase"],
                  "feedback":deepcopy(state["feedback"]),
                  "feedback_status":state["feedback_status"],
                  "new_value_origin":"UNKNOWN",
                  "learning_status":"DECLARATION_AVAILABLE_FOR_REVIEW" if state["feedback"] else "NO_DECLARATION",
                  "normative_authority":"NONE","action_authorization":"NONE"})
