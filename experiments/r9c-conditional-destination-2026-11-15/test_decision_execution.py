import threading
import unittest
from concurrent.futures import ThreadPoolExecutor

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import test_r9c_conditional_destination as native
from decision_execution import broker, prepare, execute, recover
from r9c_conditional_destination import Hold
from r10_durable_monitor.monitor import DurableFixtureMonitor, fixture
from a15_r22_readonly_adapter_v1 import build_checkpoint

CHOICE = dict(actor="ARIO", role="REVIEW", origin="CURRENT", explicit_renewal=False,
              risk="LOW", authorization="ALLOWED", usefulness="USEFUL", evidence="SUFFICIENT",
              preference="ACCEPT", duration="BOUNDED")


def request(**changes):
    choice = dict(CHOICE, **changes)
    return broker.encode(dict(v=1, run_id="DEMO", attempt_id="ONE",
                              choice_json=broker.encode(choice), claimed_status="ACCEPT")).encode()


class Chain(unittest.TestCase):
    def setUp(self):
        self.issuer = Ed25519PrivateKey.generate()
        self.lab = native.R9CCases()
        self.lab.setUp()
        self.addCleanup(self.lab.tearDown)
        self.state = self.lab.p / "broker"
        broker.Journal(self.state, provision=True).conn.close()
        self.monitor = DurableFixtureMonitor(self.lab.p / "r10.db", self.lab.p / "floor.json")
        self.monitor.initialize_empty_lab()
        self.monitor.observe(fixture(1))
        self.lab.advance()

    def decide(self, raw=None):
        return prepare(self.state, self.monitor, self.lab.co, request() if raw is None else raw)

    def test_choice_is_not_a_permit_or_receipt(self):
        decision = self.decide()
        snapshot = build_checkpoint(self.state, "DEMO", enroll_genesis=True)
        self.assertEqual(snapshot["payload"]["broker_head"]["hash"], decision.event_hash)
        with self.assertRaisesRegex(Hold, "NO_MATCHING_LAB_PERMIT"):
            execute(self.state, self.monitor, self.lab.co, decision, permit_signature=self.issuer.sign(bytes(32)),
                    permit_public_key=self.issuer.public_key())
        with self.assertRaisesRegex(Hold, "EFFECT_UNKNOWN"):
            recover(self.lab.co, decision)
        self.assertEqual(self.lab.count(), 0)
        proof = self.apply(decision)
        self.assertEqual(proof["destination_receipt"]["body"]["payload_hash"], decision.commitment())
        self.assertEqual(proof["witness_index"], self.lab.co.heads()["idx"])
        self.assertEqual(recover(self.lab.co, decision), proof)
        self.assertEqual(self.apply(decision), proof)
        self.assertEqual(self.lab.count(), 1)

    def apply(self, decision):
        return execute(self.state, self.monitor, self.lab.co, decision,
                       permit_signature=self.issuer.sign(bytes.fromhex(decision.commitment())),
                       permit_public_key=self.issuer.public_key())

    def test_false_accept_claim(self):
        with self.assertRaisesRegex(Hold, "CHOICE_UNCONFIRMED"):
            self.decide(request(preference="DECLINE"))
        self.assertEqual(self.lab.count(), 0)

    def test_changed_epoch(self):
        decision = self.decide()
        self.lab.advance()
        with self.assertRaisesRegex(Hold, "STALE_EPOCH"):
            self.apply(decision)
        self.assertEqual(self.lab.count(), 0)

    def test_changed_observation(self):
        decision = self.decide()
        self.monitor.observe(fixture(2))
        with self.assertRaisesRegex(Hold, "OBSERVATION_CHANGED"):
            self.apply(decision)
        self.assertEqual(self.lab.count(), 0)

    def test_concurrent_conflicting_decisions(self):
        barrier = threading.Barrier(2)
        def run(role):
            barrier.wait(timeout=5)
            try:
                decision = self.decide(request(role=role))
                return self.apply(decision)["status"]
            except Hold as exc:
                return str(exc)
        with ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(run, ["REVIEW", "RESEARCH_DIALOGUE"]))
        self.assertCountEqual(outcomes, ["CHOICE_UNCONFIRMED", "CHECKPOINTED_SYNTHETIC_ROW"])
        self.assertEqual(self.lab.count(), 1)

    def test_process_loss_and_recovery(self):
        decision = self.decide()
        self.lab.kill("dest")
        with self.assertRaisesRegex(Hold, "UNCERTAIN_REMOTE_RESULT"):
            self.apply(decision)
        self.lab.start("dest", {"R9C_KILL_AFTER_COMMIT_OP": decision.operation()})
        with self.assertRaisesRegex(Hold, "EFFECT_UNKNOWN"):
            recover(self.lab.co, decision)
        with self.assertRaisesRegex(Hold, "UNCERTAIN_REMOTE_RESULT"):
            self.apply(decision)
        self.assertEqual(self.lab.count(), 1)
        self.lab.start("dest")
        self.lab.kill("witness")
        with self.assertRaisesRegex(Hold, "UNCERTAIN_REMOTE_RESULT"):
            recover(self.lab.co, decision)
        self.lab.start("witness")
        self.assertEqual(recover(self.lab.co, decision)["status"], "CHECKPOINTED_SYNTHETIC_ROW")
        self.assertEqual(self.lab.count(), 1)

    def test_partial_and_joint_restore(self):
        decision = self.decide()
        d, w = self.lab.ddb, self.lab.wdb
        # Quiescent SQLite DELETE-mode databases, no open transaction.
        saved = [p.read_bytes() for p in (d,w)]
        self.apply(decision)
        self.lab.kill("dest")
        d.write_bytes(saved[0])
        self.lab.start("dest")
        with self.assertRaisesRegex(Hold, "HISTORY_DIVERGED"):
            self.apply(decision)
        self.lab.kill("witness")
        w.write_bytes(saved[1])
        self.lab.start("witness")
        with self.assertRaisesRegex(Hold, "EFFECT_UNKNOWN"):
            recover(self.lab.co, decision)
        self.assertEqual(self.lab.count(), 0)
        self.assertEqual(self.apply(decision)["status"], "CHECKPOINTED_SYNTHETIC_ROW")
        # Expected negative: restoring both references allowed a second execution over time.
