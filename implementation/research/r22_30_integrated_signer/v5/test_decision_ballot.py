"""Ordinary-host custody experiment. Model transport and enrolled keys are disposable."""
import json
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
import decision_ballot as d
from epoch_transition import Rejected, canonical, sha
from unified_journal import DECISION_OP, proof_message, spki


@contextmanager
def runtime_fixture():
    with TemporaryDirectory() as name:
        # Resolve the directory we just created, before nominating any input.
        # Windows TEMP may use an 8.3 alias; keep the strict handle reader intact.
        root = Path(name).resolve(strict=True)
        source, tests = sorted(d.planner.SOURCE_REVIEW_PAIRS)[0]
        for path in (source, tests):
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# bounded planner fixture\n", encoding="utf-8")
        manifest = root / "synthetic-manifest"
        manifest.write_bytes(b"synthetic model fixture")
        pins = d.local_pins("synthetic", manifest)
        yield root, pins, d.DisposableDecision("synthetic", manifest, pins)


def model_transport(request, *, timeout, decision="APPROVE", stop=False):
    body = json.loads(request.data)
    user = json.loads(body["messages"][1]["content"])
    if "request_sha256" in user:
        vote = dict(decision=decision, request_sha256=user["request_sha256"])
    else:
        source, tests = sorted(d.planner.SOURCE_REVIEW_PAIRS)[0]
        rec = dict(implementation_path=source, test_path=tests,
                   engineering_question="Which regression checks the bounded planner fixture?",
                   rationale="The bounded planner fixture is present in the source and test excerpts.")
        vote = dict(intent="STOP" if stop else "CONTINUE", reason=None, recommendation=rec)
    raw = canonical(dict(model=body["model"], done=True, done_reason="stop",
                         message=dict(role="assistant", content=json.dumps(vote))))
    response = MagicMock()
    response.__enter__.return_value.read.return_value = raw
    return response


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.root, self.pins, self.runtime = self.enterContext(runtime_fixture())
        self.floor = dict(epoch=1, generation=1, head="11"*32, signer_spki=spki(ec.generate_private_key(ec.SECP256R1())),
                          policy_sha256="22"*32, prior_transition="00"*32, role_registry_sha256="33"*32,
                          retired_spki_sha256=[])

    def run_decision(self, **kwargs):
        def transport(request, **opts):
            return model_transport(request, **opts, **kwargs)
        with patch.object(d.planner, "_open_local_ollama", side_effect=transport) as call:
            try:
                return self.runtime.decide("Review the planner", self.root, "fixture", self.floor)
            finally:
                self.calls = call.call_count

    def test_host_controlled_transport_is_sufficient_in_local_lab(self):
        statement, proof, inputs = self.run_decision()
        self.assertEqual(self.calls, 2)
        self.assertEqual(statement["profile"], DECISION_OP)
        self.assertEqual(statement["payload_sha256"], sha(d.decision_payload(statement, self.pins, self.runtime.public, inputs)))
        key = ed25519.Ed25519PublicKey.from_public_bytes(bytes.fromhex(self.runtime.public))
        key.verify(bytes.fromhex(proof["signature"]), proof_message(d.ROLE, "APPROVE", statement))
        with self.assertRaises(InvalidSignature):
            key.verify(bytes.fromhex(proof["signature"]), proof_message(d.ROLE, "APPROVE", dict(statement, nonce="aa"*32)))

    def test_new_context_cannot_reuse_decision(self):
        st, _, inputs = self.run_decision()
        for changes in (dict(nonce="00"*32), dict(floor_sha256="44"*32), dict(identity="other"),
                        dict(generation=3), dict(expires_at=st["expires_at"]+1)):
            with self.subTest(changes=changes), self.assertRaisesRegex(Rejected, "REQUEST_BINDING"):
                d.decision_payload(dict(st, **changes), self.pins, self.runtime.public, inputs)
        for pins in (dict(self.pins, model_manifest_sha256="55"*32), dict(self.pins, source_sha256="55"*32)):
            with self.assertRaisesRegex(Rejected, "REQUEST_BINDING"):
                d.decision_payload(st, pins, self.runtime.public, inputs)
        with self.assertRaisesRegex(Rejected, "REQUEST_BINDING"):
            d.decision_payload(st, self.pins, "aa"*32, inputs)
        with self.assertRaisesRegex(Rejected, "DECISION_CONSUMED"):
            self.run_decision()

    def test_substituted_model_response(self):
        st, _, (report, ledger, raw) = self.run_decision()
        self.assertNotEqual(st["payload_sha256"], sha(d.decision_payload(
            st, self.pins, self.runtime.public, (report, ledger, raw+b" "))))
        changed = json.loads(raw)
        changed["done"] = False
        with self.assertRaisesRegex(Rejected, "VOTE_ENVELOPE"):
            d.decision_payload(st, self.pins, self.runtime.public, (report, ledger, canonical(changed)))

    def test_explicit_veto_is_terminal(self):
        with self.assertRaisesRegex(Rejected, "VETO_OR_UNRESOLVED"):
            self.run_decision(decision="VETO")
        self.assertEqual(self.calls, 2)
        with self.assertRaisesRegex(Rejected, "DECISION_CONSUMED"):
            self.run_decision()
        self.assertEqual(self.calls, 0)

    def test_planner_stop_never_requests_ballot(self):
        with self.assertRaises(d.planner.PlannerChoiceEnded):
            self.run_decision(stop=True)
        self.assertEqual(self.calls, 1)

    def test_unexpected_model_before_execution(self):
        def different_model(req, **opts):
            response = model_transport(req, **opts)
            stream = response.__enter__.return_value.read
            stream.return_value = canonical(dict(json.loads(stream.return_value), model="other"))
            return response
        with patch.object(d.planner, "_open_local_ollama", side_effect=different_model) as transport:
            with patch.object(d, "run_workflow") as executor, self.assertRaisesRegex(Rejected, "VOTE_ENVELOPE"):
                self.runtime.decide("Review the planner", self.root, "fixture", self.floor)
            executor.assert_not_called()
            self.assertEqual(transport.call_count, 1)

    def test_self_declared_attestation_is_rejected(self):
        with self.assertRaisesRegex(Rejected, "DECISION_PINS"):
            d.validate_pins(dict(self.pins, attested=True))

    def test_local_model_manifest_change_before_decision(self):
        (self.root / "synthetic-manifest").write_bytes(b"changed")
        with self.assertRaisesRegex(Rejected, "LOCAL_MEASUREMENT_CHANGED"):
            self.run_decision()
        self.assertEqual(self.calls, 0)
