"""Data-only handoff to the existing v5 signing contract; TEST_ONLY.

Exact input bytes are hashed, not interpreted as authenticated identity, consent,
truth, or permission. No key access, execution, network, or durable state writes.
The caller must supply the independently pinned floor, identity, role roster and
verification time. This does not establish their authenticity or latest status.
"""
from epoch_transition import canonical, hexbytes, need, parse, sha, FLOOR_FIELDS
from unified_journal import validate_operation

PAYLOAD_PROFILE = "ARIO-PROTECTED-PAYLOAD-TEST-v1"
MAX_ARTIFACT_BYTES = 1024 * 1024


def prepare_payload(action_raw, decision_raw, evidence_raw):
    """Return canonical bytes for the existing operation.payload_sha256 field.

    Preserve the original artifacts separately. Do not read paths or normalize
    their content here; a one-byte change requires a different authorization.
    """
    artifacts = {}
    for name, raw in (("action", action_raw), ("decision", decision_raw),
                      ("evidence", evidence_raw)):
        need(type(raw) is bytes and 0 < len(raw) <= MAX_ARTIFACT_BYTES,
             "ARTIFACT_BYTES:" + name)
        artifacts[name] = {"sha256": sha(raw), "size": len(raw)}
    return canonical({"profile": PAYLOAD_PROFILE, "scope": "TEST_ONLY",
                      "authority": "NONE", "artifacts": artifacts})


def preflight_bound_operation(bundle_raw, action_raw, decision_raw, evidence_raw,
                              *, floor, role_pins, identity, now):
    """Check a fresh lab authorization against exact proposed artifacts.

    Not a retry/recovery API: the existing journal owns replay, freshness at
    effect time, veto, reservation, idempotency, and receipt verification.
    No return value permits an effect or means that a live model consented.
    """
    payload = prepare_payload(action_raw, decision_raw, evidence_raw)
    need(type(floor) is dict and set(floor) == FLOOR_FIELDS, "FLOOR_REQUIRED")
    hexbytes(floor["policy_sha256"], 32)
    bundle = parse(bundle_raw)
    statement = validate_operation(bundle, floor, role_pins, identity, now)
    need(statement["payload_sha256"] == sha(payload), "PAYLOAD_BINDING")
    return {"status": "VERIFIED_BINDING_CANDIDATE_TEST_ONLY",
            "authority": "NONE", "execution_authorized": False,
            "decision_origin": "UNATTESTED",
            "latest_floor": "NOT_ESTABLISHED_BY_PREFLIGHT",
            "payload_sha256": sha(payload),
            "authorization_sha256": sha(bundle_raw),
            "floor_sha256": statement["floor_sha256"]}
