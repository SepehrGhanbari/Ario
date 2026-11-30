"""Correction-impact routing over existing AEC declarations; no delivery or authority."""
from collections import deque
from hashlib import sha256
import json

from aec_interchange import import_aec_message

PROFILE = "ARIO-AEC-CORRECTION-IMPACT-0.1"
MAX_RECORDS = 128


def _id(value):
    return type(value) is str and bool(value.strip()) and len(value.encode("utf-8")) <= 128


def assess(messages, *, target_id, target_version, correction_ref, scope,
           complete_inventory=False):
    """Locate declared downstream dependencies, not actual reliance or blame.

    Input is a local synthetic inventory; correction attribution is a caller
    declaration. The report never changes an existing record or sends a notice.
    """
    report = {
        "profile": PROFILE, "status": "UNKNOWN", "target_id": target_id,
        "target_version": target_version, "correction_ref": correction_ref,
        "scope": scope, "affected": [], "no_declared_path": [],
        "unresolved": [], "coverage": "UNKNOWN",
        "actual_reliance": "NOT_ESTABLISHED", "identity_authentication": "NOT_PERFORMED",
        "decision_authority": "NONE", "notification_delivery": "NOT_PERFORMED",
        "historical_mutation": "NONE",
    }

    def finish():
        report["unresolved"] = sorted(set(report["unresolved"]))
        return report

    if (type(messages) is not list or len(messages)>MAX_RECORDS
            or type(complete_inventory) is not bool
            or not all(_id(v) for v in (target_id,target_version,correction_ref,scope))):
        report["unresolved"].append("INVALID_REQUEST")
        return finish()

    # Refuse ambiguous identity rather than silently choosing one of two rows.
    records = {}
    ambiguous = set()
    for message in messages:
        if type(message) is not dict:
            report["unresolved"].append("INVALID_MESSAGE")
            continue
        result = import_aec_message(message)
        if result.status != "ACCEPTED_FOR_LOCAL_REVIEW":
            report["unresolved"].append("REJECTED_MESSAGE:" + str(result.reason))
            continue
        mid = result.message_id
        if mid in records:
            ambiguous.add(mid)
        else:
            records[mid] = (message, result)
    for mid in ambiguous:
        records.pop(mid)
        report["unresolved"].append("AMBIGUOUS_MESSAGE_ID:" + mid)

    if target_id not in records:
        report["unresolved"].append("TARGET_NOT_ESTABLISHED")
        return finish()
    target, _ = records[target_id]
    if target["record_version"] != target_version or target["scope"] != scope:
        report["unresolved"].append("TARGET_VERSION_OR_SCOPE_MISMATCH")
        return finish()

    # Reverse only explicit existing AEC parent references. Cross-scope paths
    # remain visible as review leads, never automatic notification permission.
    children = {mid: set() for mid in records}
    for mid, (message, result) in records.items():
        if result.ancestry_completeness == "UNKNOWN":
            report["unresolved"].append("MISSING_ANCESTRY:" + mid)
        for ref in result.parent_references:
            parent = ref.reference_id
            if parent not in records:
                report["unresolved"].append("UNRESOLVED_PARENT:" + mid + ":" + parent)
            else:
                children[parent].add(mid)

    # Detect cycles anywhere in the declared inventory without recursion.
    degrees = {mid: 0 for mid in records}
    for downstream in children.values():
        for child in downstream:
            degrees[child] += 1
    ready = deque(sorted(mid for mid,n in degrees.items() if n==0))
    processed = 0
    while ready:
        mid = ready.popleft()
        processed += 1
        for child in sorted(children[mid]):
            degrees[child] -= 1
            if degrees[child] == 0:
                ready.append(child)
    if processed != len(records):
        report["unresolved"].append("CYCLIC_DECLARED_DEPENDENCY")

    # One shortest declared path per node; every affected node listed once.
    paths = {target_id: [target_id]}
    pending = deque([target_id])
    while pending:
        mid = pending.popleft()
        for child in sorted(children[mid]):
            if child not in paths:
                paths[child] = paths[mid] + [child]
                pending.append(child)
    for mid in sorted(set(paths)-{target_id}):
        message, result = records[mid]
        same_scope = all(records[p][0]["scope"] == scope for p in paths[mid])
        report["affected"].append({
            "message_id":mid, "record_version":message["record_version"],
            "declared_path":paths[mid],
            "scope":message["scope"],
            "review_contact_candidate":result.declared_sender_id if same_scope else None,
            "disposition":"REVIEW_DECLARED_DEPENDENCY" if same_scope else "CROSS_SCOPE_REVIEW_REQUIRED",
            "actual_reliance":"NOT_ESTABLISHED",
        })
    if not complete_inventory:
        report["unresolved"].append("INVENTORY_COMPLETENESS_NOT_DECLARED")
    if not report["unresolved"]:
        report["coverage"] = "COMPLETE_WITHIN_DECLARED_INVENTORY_ONLY"
        report["no_declared_path"] = sorted(set(records)-set(paths))
    report["status"] = "REVIEW_LEADS_AVAILABLE" if report["affected"] else "NO_DECLARED_LEADS"
    if report["unresolved"]:
        report["status"] = "PARTIAL_REVIEW_LEADS" if report["affected"] else "UNKNOWN"
    # Exact declared inventory and correction target, not a signature.
    canonical = json.dumps([records[mid][0] for mid in sorted(records)],
                           sort_keys=True,separators=(",",":"),ensure_ascii=True)
    report["accepted_inventory_sha256"] = sha256(canonical.encode("ascii")).hexdigest()
    return finish()
