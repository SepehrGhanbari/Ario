"""Compose correction impact with action/omission review; no notice is sent."""
from dataclasses import dataclass
from hashlib import sha256
import json

from research import aec_correction_impact as impact
from research import action_omission_review as paired

PROFILE = "ARIO-CORRECTION-RESPONSE-0.1"
NOTIFY = "NOTIFY_CORRECTION"
SILENCE = "WITHHOLD_NOTIFICATION"


@dataclass(frozen=True)
class NoticeScenario:
    message_id: str
    record_version: str
    correction_ref: str
    affected_party_ref: str
    context: paired.Context
    consequences: tuple[paired.Consequence, ...]


def assess(messages, *, target_id, target_version, correction_ref, scope,
           scenarios=(), complete_inventory=False):
    """Evaluate one proposed notice at a time, including declared collateral harm.

    A scenario maps a message to a declared affected party, not a verified
    person or confirmed recipient. Prior correction and consequence evidence
    are caller declarations. The original two evaluators retain their semantics.
    """
    graph = impact.assess(messages, target_id=target_id, target_version=target_version,
                          correction_ref=correction_ref, scope=scope,
                          complete_inventory=complete_inventory)
    result = {"profile":PROFILE, "impact":graph, "reviews":[],
              "unresolved":list(graph["unresolved"]),
              "correction_authentication":"NOT_ESTABLISHED",
              "actual_reliance":"NOT_ESTABLISHED",
              "notification_authorization":"NONE",
              "notification_delivery":"NOT_PERFORMED",
              "historical_mutation":"NONE",
              "decision_authority":"NONE"}
    leads = {lead["message_id"]:lead for lead in graph["affected"]}
    by_message = {}
    ambiguous = set()
    if type(scenarios) is not tuple or len(scenarios)>impact.MAX_RECORDS:
        result["unresolved"].append("INVALID_SCENARIO_COLLECTION")
        scenarios = ()
    for s in scenarios:
        if type(s) is not NoticeScenario or not all(
            paired._id(v) for v in (s.message_id,s.record_version,s.correction_ref,s.affected_party_ref)):
            result["unresolved"].append("INVALID_NOTICE_SCENARIO")
            continue
        if s.message_id not in leads:
            result["unresolved"].append("NO_DECLARED_DEPENDENCY_FOR_SCENARIO:"+s.message_id)
            continue
        if s.message_id in by_message:
            ambiguous.add(s.message_id)
        else:
            by_message[s.message_id] = s

    for mid, lead in sorted(leads.items()):
        # No disclosure details are emitted by this module. Candidate sender
        # remains in original graph only, not an executable contact address.
        entry = {"message_id":mid,"record_version":lead["record_version"],
                 "declared_path":lead["declared_path"],"affected_party_ref":None,
                 "assessment":None,"next_review":"ASSESS_NOTIFICATION_AND_SILENCE",
                 "needs_review":True}
        s = by_message.get(mid)
        if mid in ambiguous:
            result["unresolved"].append("AMBIGUOUS_NOTICE_SCENARIO:"+mid)
        elif s is None:
            result["unresolved"].append("MISSING_NOTICE_SCENARIO:"+mid)
        elif (s.record_version!=lead["record_version"] or s.correction_ref!=correction_ref
              or type(s.context) is not paired.Context
              or s.context.decision_ref!=correction_ref
              or s.context.action_ref!=NOTIFY or s.context.omission_ref!=SILENCE):
            result["unresolved"].append("SCENARIO_BINDING_MISMATCH:"+mid)
        else:
            comparison = paired.assess(s.context,s.consequences)
            if (comparison["context"] is None
                    or not any(row["party"]==s.affected_party_ref for row in comparison["rows"])):
                result["unresolved"].append("INVALID_OR_UNBOUND_CONSEQUENCES:"+mid)
            else:
                entry["affected_party_ref"]=s.affected_party_ref
                entry["assessment"]=comparison
                kind=comparison["comparison"]
                if kind=="OMISSION_MORE_HARM_ON_DECLARED_DIMENSIONS":
                    entry["next_review"]="REVIEW_NOTICE_TO_AVOID_OMISSION_HARM"
                elif kind=="ACTION_MORE_HARM_ON_DECLARED_DIMENSIONS":
                    entry["next_review"]="REVIEW_LESS_HARMFUL_CORRECTION_ROUTE"
                elif kind=="DECLARED_TRADEOFF":
                    entry["next_review"]="REVIEW_CONFLICTING_IMPACTS"
                elif kind=="EQUAL_ON_DECLARED_DIMENSIONS":
                    entry["next_review"]="REVIEW_OTHER_REASONS_FOR_CORRECTION"
                elif comparison["review_leads"]:
                    entry["next_review"]="REVIEW_KNOWN_HARM_AND_MISSING_EVIDENCE"
                if (s.context.permitted!="YES" or s.context.feasible!="YES"
                        or s.context.opportunity_to_act!="YES"):
                    entry["context_review"]="VERIFY_PERMISSION_FEASIBILITY_AND_OPPORTUNITY"
                else:
                    entry["context_review"]="DECLARED_ONLY"
        if lead["disposition"]=="CROSS_SCOPE_REVIEW_REQUIRED":
            entry["scope_review"]="CROSS_SCOPE_REVIEW_REQUIRED"
        else:
            entry["scope_review"]="SAME_SCOPE_DECLARED_PATH_ONLY"
        result["reviews"].append(entry)
    result["unresolved"]=sorted(set(result["unresolved"]))
    result["status"]=("PARTIAL_REVIEW" if result["unresolved"] and result["reviews"]
                      else "UNKNOWN" if result["unresolved"]
                      else "REVIEW_LEADS_AVAILABLE" if result["reviews"]
                      else "NO_DECLARED_LEADS")
    # Keep a stable digest of the exact accepted reports, not evidence validity.
    # Invalid original request fields may not be JSON values; return unresolved.
    try:
        encoded=json.dumps(result,sort_keys=True,separators=(",",":"),
                           ensure_ascii=True,allow_nan=False)
        result["record_sha256"]=sha256(encoded.encode("ascii")).hexdigest()
    except (ValueError,TypeError):
        result["record_sha256"]=None
    return result
