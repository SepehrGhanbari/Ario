"""Portable readback and negative controls for exact native-receipt evidence."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, utils
import candidate_archive as archive
import decision_ballot as decision
from epoch_transition import ROLES, canonical, sha
from synthetic_decision import model_transport, runtime_fixture
from unified_journal import proof_message, receipt_body, spki


def evidence():
    with runtime_fixture() as (root, environment, runtime):
        signer = ec.generate_private_key(ec.SECP256R1())
        keys = {r: ed25519.Ed25519PrivateKey.generate() for r in ROLES if r != decision.ROLE}
        roles = {r: k.public_key().public_bytes_raw().hex() for r, k in keys.items()}
        roles[decision.ROLE] = runtime.public
        floor = dict(epoch=1, generation=1, head="11"*32, signer_spki=spki(signer), policy_sha256="22"*32,
                     role_registry_sha256=sha(canonical(roles)), prior_transition="00"*32, retired_spki_sha256=[])
        with patch.object(decision.planner, "_open_local_ollama", side_effect=model_transport):
            st, vote, inputs = runtime.decide("Review the bounded source", root, "fixture", floor)
        proofs = [vote]
        for role, key in keys.items():
            value = "APPROVE" if role.endswith("_GOVERNANCE") else "PRESENT"
            proofs.append(dict(role=role, decision=value, signature=key.sign(proof_message(role, value, st)).hex()))
        bundle = dict(statement=st, proofs=sorted(proofs, key=lambda x: x["role"]))
        body = receipt_body(bundle, floor)
        scalars = utils.decode_dss_signature(signer.sign(canonical(body), ec.ECDSA(hashes.SHA256())))
        signature = b"\x00\x18\x00\x0b" + b"".join(b"\x00\x20" + x.to_bytes(32, "big") for x in scalars)
        return canonical(dict(limits=archive.LIMITS, identity="fixture", environment=environment, role_pins=roles,
            floor=floor, reserved_at=st["issued_at"], authorization=bundle, receipt=dict(body, signature=signature.hex()),
            report=inputs[0].decode(), ledger=inputs[1].decode(), ballot=inputs[2].decode()))


class CandidateArchiveTests(unittest.TestCase):
    def test_publisher_loss_and_invalid_recovery(self):
        raw = evidence()
        digest = sha(raw)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp).resolve(strict=True) / "imc"
            checkpoint = archive.archive(directory, raw, digest)
            actual, result = archive.recover(directory, checkpoint, digest)
            self.assertEqual(raw, actual)
            self.assertEqual(result["freshness"], "FRESHNESS_UNKNOWN")
            with self.assertRaisesRegex(ValueError, "EVIDENCE_PIN"):
                archive.recover(directory, checkpoint, "11"*32)
            with self.assertRaises(archive.imc.RecoveryProtocolError):
                archive.recover(directory, "22"*32, digest)
            ticket = directory / "reader.json"
            changed = dict(json.loads(ticket.read_bytes()), reader="33"*32)
            ticket.write_bytes(canonical(changed))
            with self.assertRaises(archive.imc.RecoveryProtocolError):
                archive.recover(directory, checkpoint, digest)

    def test_changed_artifacts_even_with_recomputed_file_digest(self):
        data = json.loads(evidence())
        for field in ("report", "ledger", "ballot"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                raw = canonical(dict(data, **{field: data[field]+" "}))
                archive.verify_evidence(raw, sha(raw))
