"""No TPM or external keys: exercise the existing v5 verifier with fixtures."""
import copy
import json
import unittest
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from cryptography.hazmat.primitives import serialization

import epoch_transition as epoch
import unified_journal as v5
from protected_payload_preflight import prepare_payload, preflight_bound_operation, MAX_ARTIFACT_BYTES


class PayloadPreflightTests(unittest.TestCase):
    def setUp(self):
        self.action = b'{"workflow_id":"fixture","action":"review-only"}'
        self.decision = b'{"state":"RUNNING","source":"LOCAL_MODEL_RESPONSE_UNATTESTED"}'
        self.evidence = b'{"fixture":"evidence"}'
        self.now = 1000
        self.identity = "synthetic-identity"
        self.keys = {role: ed25519.Ed25519PrivateKey.generate() for role in epoch.ROLES}
        self.pins = {role: key.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
            for role, key in self.keys.items()}
        self.floor = dict(epoch=1, generation=0, head="00"*32,
                          signer_spki=v5.spki(ec.generate_private_key(ec.SECP256R1())),
                          policy_sha256="11"*32, prior_transition="00"*32,
                          role_registry_sha256=epoch.sha(epoch.canonical(self.pins)),
                          retired_spki_sha256=[])
        self.statement = dict(profile=v5.OP, scope="TEST_ONLY", authority="NONE",
                              identity=self.identity, operation_epoch=1, signer_epoch=1,
                              generation=1, previous=self.floor["head"],
                              floor_sha256=epoch.sha(epoch.canonical(self.floor)),
                              nonce="22"*32, payload_sha256=epoch.sha(prepare_payload(
                                  self.action, self.decision, self.evidence)),
                              issued_at=self.now, expires_at=self.now+60)
        self.bundle = self.signed()

    def signed(self, *, veto=False, statement=None):
        st = self.statement if statement is None else statement
        proofs = []
        for role in sorted(epoch.ROLES):
            choice = "APPROVE" if role.endswith("_GOVERNANCE") else "PRESENT"
            if role == veto:
                choice = "VETO"
            proofs.append(dict(role=role, decision=choice, signature=self.keys[role].sign(
                v5.proof_message(role, choice, st)).hex()))
        return epoch.canonical(dict(statement=st, proofs=proofs))

    def check(self, *, bundle=None, action=None, decision=None, evidence=None, **kwargs):
        context = dict(floor=self.floor, role_pins=self.pins,
                       identity=self.identity, now=self.now)
        context.update(kwargs)
        return preflight_bound_operation(
            self.bundle if bundle is None else bundle,
            self.action if action is None else action,
            self.decision if decision is None else decision,
            self.evidence if evidence is None else evidence, **context)

    def test_exact_binding_has_no_authority(self):
        old = copy.deepcopy(self.floor)
        result = self.check()
        self.assertEqual(result["payload_sha256"], self.statement["payload_sha256"])
        self.assertEqual(result["authorization_sha256"], epoch.sha(self.bundle))
        self.assertEqual(result["decision_origin"], "UNATTESTED")
        self.assertEqual(result["authority"], "NONE")
        self.assertIs(result["execution_authorized"], False)
        self.assertEqual(self.floor, old)

    def test_changed_action(self):
        with self.assertRaisesRegex(epoch.Rejected, "PAYLOAD_BINDING"):
            self.check(action=self.action + b" ")

    def test_changed_decision(self):
        with self.assertRaisesRegex(epoch.Rejected, "PAYLOAD_BINDING"):
            self.check(decision=b'{"state":"STOP"}')

    def test_changed_evidence(self):
        with self.assertRaisesRegex(epoch.Rejected, "PAYLOAD_BINDING"):
            self.check(evidence=self.evidence + b"\n")

    def test_swapped_artifacts(self):
        with self.assertRaisesRegex(epoch.Rejected, "PAYLOAD_BINDING"):
            self.check(action=self.decision, decision=self.action)

    def test_veto(self):
        with self.assertRaisesRegex(epoch.Rejected, "OP_CONSENT"):
            self.check(bundle=self.signed(veto="ARIO_GOVERNANCE"))
        with self.assertRaisesRegex(epoch.Rejected, "OP_CONSENT"):
            self.check(bundle=self.signed(veto="SEPEHR_GOVERNANCE"))

    def test_missing_proof(self):
        obj = epoch.parse(self.bundle)
        obj["proofs"].pop()
        with self.assertRaisesRegex(epoch.Rejected, "OP_PROOF_COUNT"):
            self.check(bundle=epoch.canonical(obj))

    def test_forged_proof(self):
        obj = epoch.parse(self.bundle)
        obj["proofs"][0]["signature"] = "00"*64
        with self.assertRaisesRegex(epoch.Rejected, "OP_PROOF"):
            self.check(bundle=epoch.canonical(obj))

    def test_expired(self):
        with self.assertRaisesRegex(epoch.Rejected, "OP_FRESHNESS"):
            self.check(now=self.statement["expires_at"])

    def test_even_signed_malformed_floor_is_rejected(self):
        for change in ({"epoch": True}, {"generation": -1}, {"head": "bad"},
                       {"signer_spki": "00"*91}, {"prior_transition": ""},
                       {"retired_spki_sha256": [epoch.sha(bytes.fromhex(self.floor["signer_spki"]))]}):
            floor = dict(self.floor, **change)
            st = dict(self.statement, floor_sha256=epoch.sha(epoch.canonical(floor)),
                      previous=floor["head"], generation=floor["generation"]+1)
            with self.subTest(change=change), self.assertRaises(epoch.Rejected):
                self.check(bundle=self.signed(statement=st), floor=floor)

    def test_stale_policy_floor(self):
        with self.assertRaisesRegex(epoch.Rejected, "OP_STALE_FLOOR"):
            self.check(floor=dict(self.floor, policy_sha256="33"*32))

    def test_wrong_identity(self):
        with self.assertRaisesRegex(epoch.Rejected, "OP_SCOPE"):
            self.check(identity="unrelated")

    def test_production_claim_rejected(self):
        with self.assertRaisesRegex(epoch.Rejected, "OP_SCOPE"):
            self.check(bundle=self.signed(statement=dict(self.statement, authority="PRODUCTION")))

    def test_noncanonical_bundle(self):
        with self.assertRaisesRegex(epoch.Rejected, "NONCANONICAL"):
            self.check(bundle=self.bundle+b" ")

    def test_empty_or_oversized_or_not_bytes(self):
        for bad in (b"", b"x"*(MAX_ARTIFACT_BYTES+1), "text", bytearray(b"x")):
            with self.subTest(kind=type(bad).__name__):
                with self.assertRaisesRegex(epoch.Rejected, "ARTIFACT_BYTES:action"):
                    self.check(action=bad)

    def test_unsigned_planner_report_is_not_a_bundle(self):
        # Isolate bundle-shape rejection from the separate encoding check.
        unsigned_report = epoch.canonical(json.loads(self.decision))
        with self.assertRaisesRegex(epoch.Rejected, "OP_BUNDLE"):
            self.check(bundle=unsigned_report)


if __name__ == "__main__":
    unittest.main()
