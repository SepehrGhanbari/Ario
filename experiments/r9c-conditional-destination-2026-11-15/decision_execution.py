"""Offline composition for the single R9C synthetic view effect."""
from dataclasses import asdict, dataclass
from pathlib import Path
import sys

from cryptography.exceptions import InvalidSignature

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "implementation" / "research"))
import a15_custodian_broker_v0_5 as broker
from r9c_conditional_destination import Hold, SCOPE, sha


@dataclass(frozen=True)
class Decision:
    request: bytes
    event_hash: str
    floor_seq: int
    floor_hash: str
    epoch: int
    epoch_hash: str

    def commitment(self):
        fields = asdict(self)
        fields["request"] = self.request.hex()
        return sha("A15-R10-R9C-V1", SCOPE, fields)

    def operation(self):
        request = broker.validate_request(self.request)
        return sha("A15-ATTEMPT", request["run_id"], request["attempt_id"])


def accepted_event(state, raw):
    request = broker.validate_request(raw)
    if request is None:
        raise Hold("INVALID_CHOICE_REQUEST")
    journal = broker.Journal(state)
    try:
        receipt = journal.consume(request)
    finally:
        journal.conn.close()
    disposition = receipt.get("original_disposition", receipt["status"])
    if (receipt.get("local_floor_confirmation") != "READBACK_MATCH"
            or receipt.get("policy_decision") != "ACCEPT"
            or disposition != "INERT_RECORDED_UNATTESTED_ORIGIN"):
        raise Hold("CHOICE_UNCONFIRMED")
    return receipt["event_hash"]


def prepare(state, monitor, coordinator, raw):
    event = accepted_event(state, raw)
    floor = monitor.status()
    head = coordinator.heads()
    if floor["seq"] < 1 or head["epoch"] < 1:
        raise Hold("UNINITIALIZED_CONDITIONS")
    return Decision(raw, event, floor["seq"], floor["head"], head["epoch"], head["epoch_hash"])


def execute(state, monitor, coordinator, decision, *, permit_signature, permit_public_key):
    """The harness pins the lab issuer public key independently of the submitted request."""
    commitment = decision.commitment()
    try:
        permit_public_key.verify(permit_signature, bytes.fromhex(commitment))
    except (InvalidSignature, TypeError, ValueError) as exc:
        raise Hold("NO_MATCHING_LAB_PERMIT") from exc
    if accepted_event(state, decision.request) != decision.event_hash:
        raise Hold("DECISION_HISTORY_CHANGED")
    floor = monitor.status()
    if (floor["seq"], floor["head"]) != (decision.floor_seq, decision.floor_hash):
        raise Hold("OBSERVATION_CHANGED")
    coordinator.heads()
    # CAS uses the authorized epoch even if the destination advances during this call.
    result = coordinator.dest.call("DEST_APPLY", op_id=decision.operation(),
                                   payload_hash=commitment, scope=SCOPE,
                                   epoch=decision.epoch, epoch_hash=decision.epoch_hash)
    return checkpoint(coordinator, decision, result["proof"])


def checkpoint(coordinator, decision, proof):
    body = proof["body"]
    expected = ("APPLY", decision.operation(), decision.commitment(), decision.epoch, decision.epoch_hash)
    if tuple(body.get(k) for k in ("kind","op_id","payload_hash","epoch","epoch_hash")) != expected:
        raise Hold("DIFFERENT_DESTINATION_EFFECT")
    ack = coordinator.checkpoint(proof)
    coordinator.heads()
    return {"status": "CHECKPOINTED_SYNTHETIC_ROW", "destination_receipt": proof,
            "witness_index": ack["idx"]}


def recover(coordinator, decision):
    """Read the actual destination row. Recovery cannot submit an execution request."""
    lookup = coordinator.dest.call("DEST_LOOKUP", op_id=decision.operation())
    if lookup["status"] != "FOUND":
        raise Hold("EFFECT_UNKNOWN")
    return checkpoint(coordinator, decision, lookup["proof"])
