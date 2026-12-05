"""Synthetic HR-220 preview and use-time recheck. Not an authority or memory store."""
from hashlib import sha256
import json
from reference import FIELDS, project

PROFILE = "ARIO-HR-PREVIEW-0.1"
INTRODUCES_REF = {"RECORDED_STATEMENT", "SYSTEM_INTERPRETATION", "PERSON_CORRECTION"}


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()


def _snapshot(events, subject_ref, scope):
    if (type(events) is not list or len(events) > 1024
            or any(type(e) is not dict or set(e) != FIELDS
                   or any(type(v) is not str or len(v) > 512 for v in e.values())
                   for e in events)
            or any(type(x) is not str or not x or len(x) > 512
                   for x in (subject_ref, scope))):
        raise ValueError("Invalid bounded synthetic event stream")
    seen = set()
    aliases = False
    for e in events:
        if (e["subject_ref"] == subject_ref and e["scope"] == scope
                and e["kind"] in INTRODUCES_REF):
            if e["ref"] in seen:
                aliases = True
            seen.add(e["ref"])
    view = project(events, subject_ref=subject_ref, scope=scope)
    # A newly declared interpretation must have a fresh reference. The older
    # projector does not prevent reusing a reference with different semantics.
    if aliases:
        view["unresolved"] = sorted(set(view["unresolved"]) | {"REUSED_CONTENT_REF"})
        if view["future_use"] != "DENY":
            view["status"], view["future_use"] = "UNKNOWN", "WITHHOLD"
    return {"profile": PROFILE, "subject_ref": subject_ref, "scope": scope,
            "event_count": len(events), "history_sha256": digest(events),
            "view": view, "identity_authentication": "NOT_PERFORMED",
            "retention_decision": "NOT_PERFORMED", "authority": "NONE"}


def preview(events, *, subject_ref, scope):
    snapshot = _snapshot(events, subject_ref, scope)
    return dict(snapshot, preview_sha256=digest(snapshot))


def recheck(cached, latest_events, *, subject_ref, scope, requested_ref,
            declared_latest_history_sha256, complete_stream):
    """Preview eligibility only, always recomputed from the declared latest stream.

    The caller must independently supply the latest history digest and stream.
    A cached projection is never sufficient, even if its digest is self-consistent.
    No atomicity, persistent anti-rollback or real identity is established.
    """
    result = {"profile": PROFILE, "future_use": "WITHHOLD", "reason": "UNRESOLVED",
              "latest_preview": None, "identity_authentication": "NOT_PERFORMED",
              "retention_decision": "NOT_PERFORMED", "memory_mutation": "NONE",
              "authority": "NONE"}
    try:
        latest = preview(latest_events, subject_ref=subject_ref, scope=scope)
        result["latest_preview"] = latest
        if latest["view"]["future_use"] == "DENY":
            return dict(result, future_use="DENY", reason="CURRENT_WITHDRAWAL")
        if complete_stream is not True or latest["history_sha256"] != declared_latest_history_sha256:
            return dict(result, reason="LATEST_STREAM_NOT_ESTABLISHED")
        if type(cached) is not dict or cached != latest:
            return dict(result, reason="STALE_OR_MODIFIED_PREVIEW")
        if (type(requested_ref) is not str or not requested_ref
                or requested_ref != latest["view"]["current_interpretation_ref"]):
            return dict(result, reason="REQUESTED_REF_NOT_CURRENT")
        if latest["view"]["future_use"] != "CURRENT_REF_ONLY":
            return dict(result, reason="CURRENT_PERMISSION_NOT_ESTABLISHED")
        return dict(result, future_use="CURRENT_REF_ONLY",
                    reason="DECLARED_LATEST_CURRENT_REF_REVIEWABLE")
    except (ValueError, TypeError, KeyError, OverflowError):
        return dict(result, reason="INVALID_PREVIEW_INPUT")


def recheck_since(cached, latest_events, *, retained_preview, subject_ref, scope,
                  requested_ref, declared_latest_history_sha256, complete_stream):
    """Require continuity with a caller-retained previously observed preview.

    No independent retention or freshness authority: the floor must itself be
    preserved by the caller. A shorter or divergent history cannot grant use.
    """
    result = recheck(cached, latest_events, subject_ref=subject_ref, scope=scope,
                     requested_ref=requested_ref,
                     declared_latest_history_sha256=declared_latest_history_sha256,
                     complete_stream=complete_stream)
    try:
        if type(retained_preview) is not dict or type(latest_events) is not list:
            raise ValueError("Missing retained preview or stream")
        count = retained_preview["event_count"]
        if type(count) is not int or not 0 <= count <= len(latest_events):
            raise ValueError("History shorter than retained floor")
        prefix = preview(latest_events[:count], subject_ref=subject_ref, scope=scope)
        if prefix != retained_preview:
            raise ValueError("History conflicts with retained floor")
    except (ValueError, TypeError, KeyError, OverflowError):
        result["retained_floor"] = "NOT_ESTABLISHED"
        if result["future_use"] != "DENY":
            result["future_use"] = "WITHHOLD"
            result["reason"] = "RETAINED_HISTORY_NOT_ESTABLISHED"
        return result
    result["retained_floor"] = "MATCHED_DECLARED_PREFIX"
    return result
