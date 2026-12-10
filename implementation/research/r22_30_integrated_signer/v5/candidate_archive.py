"""Checkpoint and restore the exact TEST_ONLY receipt evidence through the existing IMC."""
from dataclasses import asdict
import json
import os

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from decision_ballot import ROLE, decision_payload
from epoch_transition import canonical, hexbytes, need, sha
from native_receipt import verify_native_receipt
from research import independent_memory_recovery_v0_2 as imc
from research.w38_receipt_fd_guard import read_bounded_regular
from unified_journal import validate_operation

LIMITS = dict(AIK_TRUST="NOT_ESTABLISHED", ARIO_DECISION_KEY_INDEPENDENCE="NOT_ESTABLISHED",
              PRODUCTION_AUTHORITY="NONE", CREDENTIAL_ACTIVATION="NOT_ESTABLISHED")
WITNESSES = ("lab-a", "lab-b", "lab-c", "lab-d", "lab-e")


def write_new(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def verify_evidence(raw, digest):
    need(sha(raw) == digest, "EVIDENCE_PIN")
    data = json.loads(raw)
    need(canonical(data) == raw and data["limits"] == LIMITS, "EVIDENCE_FORMAT")
    bundle, floor, roles = data["authorization"], data["floor"], data["role_pins"]
    statement = validate_operation(bundle, floor, roles, data["identity"], data["reserved_at"])
    inputs = tuple(data[key].encode("utf-8") for key in ("report", "ledger", "ballot"))
    payload = decision_payload(statement, data["environment"], roles[ROLE], inputs)
    need(sha(payload) == statement["payload_sha256"], "PAYLOAD_BINDING")
    verify_native_receipt(data["receipt"], bundle, floor)
    return sha(canonical(data["receipt"]))


def archive(directory, raw, digest):
    verify_evidence(raw, digest)
    directory.mkdir(mode=0o700)
    authority, writer, reader = (Ed25519PrivateKey.generate() for _ in range(3))
    roster, nodes = imc.make_disposable_witnesses(directory / "witnesses",
        authority.public_key().public_bytes_raw(), WITNESSES)
    public = writer.public_key().public_bytes_raw()
    federation = imc.RecoveryFederation("candidate-evidence", roster, nodes, "writer", public)
    commit = federation.publish(raw, writer_key_id="writer", writer_private_key=writer)
    need(commit.status == "COMMITTED", "IMC_PUBLICATION_HOLD")
    grant = imc.issue_share_release_grant(memory_id=federation.memory_id, checkpoint_id=commit.checkpoint_id,
        subject_id="disposable-reader", subject_public_key=reader.public_key().public_bytes_raw(),
        authority_private_key=authority)
    # Only the checkpoint-specific disposable reader capability survives this call.
    ticket = dict(members=[asdict(m) for m in roster.members], authority=roster.release_authority_public_key_hex,
                  writer=public.hex(), grant=dict(asdict(grant), signature=grant.signature.hex()),
                  reader=reader.private_bytes_raw().hex())
    write_new(directory / "reader.json", canonical(ticket))
    return commit.checkpoint_id


def recover(directory, checkpoint, digest):
    hexbytes(checkpoint, 32)
    hexbytes(digest, 32)
    ticket = json.loads(read_bounded_regular(directory / "reader.json", 16384))
    members = tuple(imc.WitnessMember(**m) for m in ticket["members"])
    need(tuple(m.witness_id for m in members) == WITNESSES, "IMC_ROSTER")
    roster = imc.WitnessSet(members, ticket["authority"])
    nodes = tuple(imc.WitnessNode(m, None, directory / "witnesses" / m.witness_id, roster) for m in members)
    federation = imc.RecoveryFederation("candidate-evidence", roster, nodes, "writer", hexbytes(ticket["writer"], 32))
    grant = dict(ticket["grant"])
    grant["signature"] = hexbytes(grant["signature"], 64)
    restored = federation.recover(expected_checkpoint_id=checkpoint, release_grant=imc.ShareReleaseGrant(**grant),
        requester_private_key=Ed25519PrivateKey.from_private_bytes(hexbytes(ticket["reader"], 32)))
    receipt = verify_evidence(restored.snapshot, digest)
    return restored.snapshot, dict(checkpoint=checkpoint, evidence_sha256=digest, receipt_sha256=receipt,
        authenticity=restored.authenticity_status, recoverability=restored.recoverability_status,
        freshness=restored.freshness_status, **LIMITS)
