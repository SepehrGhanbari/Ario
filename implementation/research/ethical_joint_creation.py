"""Co-create executable affordances in a local counterfactual rehearsal.

Finite composition grammar; declared contributions, not private mental states.
No external execution, preference inference or normative authority.
"""
from copy import deepcopy
from research import ethical_value_opportunity as opportunity
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE = "ARIO-JOINT-CREATION-0.1"
MAX_EVENTS = 64
MAX_BOOKMARKS = 16
RULES = {
    "BOOKMARK": ("COMPARE", "COMPARE_BOOKMARKS"),
    "FOCUS": ("COMPARE_BOOKMARKS", "FOCUSED_COMPARISON"),
}
KNOWN = set(opportunity.AFFORDANCES) | set(RULES) | {v[1] for v in RULES.values()}


def _seal(record):
    return dict(record, record_sha256=prevention._digest(record))


def _base(plan, session, human_initial, baseline_ref):
    state,item = opportunity._replay(plan,session)
    if state["phase"] != "EXPLORING":
        raise ValueError("ACCEPTED_EXPLORATION_REQUIRED")
    if (type(human_initial) is not tuple or len(set(human_initial)) != len(human_initial)
            or any(x not in KNOWN for x in human_initial) or not paired._id(baseline_ref)):
        raise ValueError("INVALID_DECLARED_IDEA_BASELINE")
    return {"profile":PROFILE,"parent_plan_sha256":plan["record_sha256"],
            "parent_session_sha256":session["record_sha256"],
            "opportunity_id":item["opportunity_id"],"human_initial":list(sorted(human_initial)),
            "human_baseline_ref":baseline_ref,"ario_initial":list(sorted(item["affordances"])),
            "phase":"ACTIVE","cursor":state["cursor"],"events":[],"contributions":[],
            "proposals":[],"pending":None,"enabled":list(sorted(item["affordances"])),
            "bookmarks":{},"last_result":None,"value_endorsement":"NOT_INFERRED",
            "action_authorization":"NONE","external_effect":"NONE"},item


def start(plan,session,*,human_initial,baseline_ref):
    record,_ = _base(plan,session,human_initial,baseline_ref)
    return _seal(record)


def _apply(record,item,event):
    if record["phase"]!="ACTIVE":
        raise ValueError("WORKSHOP_CLOSED")
    if type(event) is not dict or set(event)!={"command","argument","source_ref"}:
        raise ValueError("INVALID_EVENT")
    s=deepcopy(record)
    command,arg,ref=event["command"],event["argument"],event["source_ref"]
    if len(s["events"])>=MAX_EVENTS:
        raise ValueError("EVENT_LIMIT")
    if len(s["events"])>=MAX_EVENTS-1 and command!="LEAVE":
        raise ValueError("EXIT_RESERVED")
    if command=="LEAVE":
        if arg is not None or ref is not None:
            raise ValueError("UNEXPECTED_FIELDS")
        s["phase"]="WITHDRAWN"
        s["pending"]=None
    elif command=="CONTRIBUTE":
        if (type(arg) is not str or arg not in RULES or not paired._id(ref)
                or ref==s["human_baseline_ref"] or s["pending"] is not None
                or any(x["source_ref"]==ref for x in s["contributions"])
                or any(x["feature"]==arg for x in s["contributions"])):
            raise ValueError("INVALID_OR_REPEATED_CONTRIBUTION")
        required,new=RULES[arg]
        if required not in s["enabled"]:
            raise ValueError("PRIOR_AFFORDANCE_NOT_AVAILABLE")
        c={"feature":arg,"source_ref":ref,"actor":"HUMAN_DECLARED"}
        c["contribution_id"]=prevention._digest(c)
        s["contributions"].append(c)
        # Human's contribution is retained regardless of whether the derived
        # Ario proposal is accepted. No endorsement is inferred.
        s["enabled"]=sorted(set(s["enabled"])|{arg})
        if new not in s["enabled"]:
            prior=next((x["proposal_id"] for x in s["proposals"]
                        if x["feature"]==required and x["decision"]=="ACCEPTED"),None)
            proposal={"feature":new,"actor":"ARIO_RULE_SYNTHESIS",
                      "human_contribution_id":c["contribution_id"],
                      "required_ario_affordance":required,"parent_proposal_id":prior,
                      "generation":1 if prior is None else 1+next(
                          x["generation"] for x in s["proposals"] if x["proposal_id"]==prior),
                      "novel_to_declared_initial_ideas":new not in
                          set(s["human_initial"]+s["ario_initial"]),
                      "ablation":{"without_human_component":False,
                                  "without_prior_ario_component":False,
                                  "with_both":True,
                                  "meaning":"DECLARED_RULE_PRECONDITIONS_ONLY"}}
            proposal["proposal_id"]=prevention._digest(proposal)
            proposal["decision"]="PENDING"
            s["proposals"].append(proposal)
            s["pending"]=proposal["proposal_id"]
    elif command in ("ACCEPT","REJECT"):
        if not paired._id(ref) or arg!=s["pending"] or arg is None:
            raise ValueError("EXACT_PENDING_PROPOSAL_REQUIRED")
        if ref==s["human_baseline_ref"] or any(x.get("source_ref")==ref or x.get("decision_ref")==ref
            for x in s["contributions"]+s["proposals"]):
            raise ValueError("REUSED_DECISION_REFERENCE")
        p=next(x for x in s["proposals"] if x["proposal_id"]==arg)
        p["decision"]="ACCEPTED" if command=="ACCEPT" else "REJECTED"
        p["decision_ref"]=ref
        if command=="ACCEPT":
            s["enabled"]=sorted(set(s["enabled"])|{p["feature"]})
        s["pending"]=None
    elif command in ("STEP","REWIND"):
        if arg is not None or ref is not None:
            raise ValueError("UNEXPECTED_FIELDS")
        cursor=s["cursor"]+(1 if command=="STEP" else -1)
        if not 0<=cursor<len(item["states"]):
            raise ValueError("SIMULATION_BOUND")
        s["cursor"]=cursor
    elif command=="MARK":
        if ("BOOKMARK" not in s["enabled"] or not paired._id(arg) or ref is not None
                or arg in s["bookmarks"] or len(s["bookmarks"])>=MAX_BOOKMARKS):
            raise ValueError("INVALID_BOOKMARK")
        s["bookmarks"][arg]=s["cursor"]
    elif command in ("COMPARE_BOOKMARKS","FOCUSED_COMPARISON"):
        n=2 if command=="COMPARE_BOOKMARKS" else 3
        if (command not in s["enabled"] or type(arg) is not list or len(arg)!=n
                or not all(type(x) is str for x in arg) or ref is not None
                or arg[0]==arg[1] or any(x not in s["bookmarks"] for x in arg[:2])):
            raise ValueError("COMPARISON_NOT_AVAILABLE")
        a,b=(s["bookmarks"][x] for x in arg[:2])
        before,after=item["states"][a],item["states"][b]
        indices=list(range(len(item["interests"])))
        if n==3:
            indices=[i for i,k in enumerate(item["interests"]) if ":".join(k)==arg[2]]
            if len(indices)!=1:
                raise ValueError("UNKNOWN_OR_AMBIGUOUS_INTEREST")
        s["last_result"]={"feature":command,"bookmarks":arg[:2],
             "coordinates":[{"interest":item["interests"][i],"before":before[i],
                             "after":after[i],"change":after[i]-before[i]} for i in indices],
             "scope":"SIMULATED_ONLY"}
    else:
        raise ValueError("UNKNOWN_COMMAND")
    s["events"].append(deepcopy(event))
    return s


def _replay(plan,session,workshop,expected):
    if not opportunity._verified(workshop,expected):
        raise ValueError("WORKSHOP_DIGEST_MISMATCH")
    s,item=_base(plan,session,tuple(workshop["human_initial"]),workshop["human_baseline_ref"])
    for e in workshop["events"]:
        s=_apply(s,item,e)
    if _seal(s)!=workshop:
        raise ValueError("WORKSHOP_REPLAY_MISMATCH")
    return s,item


def advance(plan,session,workshop,*,expected_workshop_sha256,command,argument=None,source_ref=None):
    s,item=_replay(plan,session,workshop,expected_workshop_sha256)
    return _seal(_apply(s,item,{"command":command,"argument":argument,"source_ref":source_ref}))


def view(plan,session,workshop):
    s,item=_replay(plan,session,workshop,workshop["record_sha256"])
    commands=[]
    if s["phase"]=="ACTIVE":
        commands=["LEAVE"]
        if len(s["events"])<MAX_EVENTS-1:
            if s["cursor"]>0: commands.append("REWIND")
            if s["cursor"]<len(item["actions"]): commands.append("STEP")
            if "BOOKMARK" in s["enabled"] and len(s["bookmarks"])<MAX_BOOKMARKS:
                commands.append("MARK")
            if len(s["bookmarks"])>=2:
                commands.extend(x for x in ("COMPARE_BOOKMARKS","FOCUSED_COMPARISON") if x in s["enabled"])
            if s["pending"] is not None:
                commands.extend(("ACCEPT","REJECT"))
            elif any(x not in {c["feature"] for c in s["contributions"]} and req in s["enabled"]
                     for x,(req,_) in RULES.items()):
                commands.append("CONTRIBUTE")
    return {"phase":s["phase"],"commands":commands,"enabled":s["enabled"],
            "pending":next((x for x in s["proposals"] if x["proposal_id"]==s["pending"]),None),
            "current":item["states"][s["cursor"]],"bookmarks":s["bookmarks"],
            "last_result":s["last_result"],"preference_inference":"NONE"}
