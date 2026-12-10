"""Exercise the candidate entry point only with disposable CI fixtures."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import candidate
from synthetic_decision import model_transport


def fixture_consent(prompt):
    match = re.fullmatch(r"Type (APPROVE [0-9a-f]{64}) to authorize this receipt, or STOP:\n", prompt)
    if not match:
        raise AssertionError("unexpected challenge")
    return match[1]


class NativeCandidateTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.directory = self.root / "operation"

    def test_commit_replay_and_new_process_restore(self):
        result = candidate.run(self.directory, BRIDGE, ask=fixture_consent)
        records = [json.loads(row)["body"]["event"]["type"]
                   for row in (self.directory / "journal.jsonl").read_bytes().splitlines()]
        self.assertEqual(records.count("SIGN_ENTER"), 1)
        self.assertEqual(records.count("OPERATION_COMMITTED"), 1)
        dest = self.root / "recovered.json"
        subprocess.run([sys.executable, "-B", candidate.__file__, "recover", self.directory / "imc",
                        result["checkpoint"], result["evidence_sha256"], dest], check=True)
        self.assertEqual(dest.read_bytes(), (self.directory / "evidence.json").read_bytes())
        public_sample = os.environ.get("CANDIDATE_PUBLIC_EVIDENCE")
        if public_sample:
            candidate.archive.write_new(Path(public_sample), dest.read_bytes())
        with self.assertRaises(FileExistsError):
            candidate.run(self.directory, BRIDGE, ask=fixture_consent)

    def test_human_stop(self):
        with self.assertRaisesRegex(ValueError, "HUMAN_STOP"):
            candidate.run(self.directory, BRIDGE, ask=lambda _: "STOP")
        self.assertTrue((self.directory / "STOP").is_file())
        self.assertFalse((self.directory / "sign-entered").exists())

    def test_revocation_after_review(self):
        def revoke(prompt):
            candidate.stop(self.directory)
            return fixture_consent(prompt)
        with self.assertRaisesRegex(ValueError, "HUMAN_STOP"):
            candidate.run(self.directory, BRIDGE, ask=revoke)
        self.assertFalse((self.directory / "sign-entered").exists())
        self.assertNotIn(b'"type":"SIGN_ENTER"', (self.directory / "journal.jsonl").read_bytes())

    def test_stop_at_native_sign_boundary(self):
        guard = candidate.effect_guard
        def revoke_before_effect(directory, review):
            candidate.stop(directory)
            return guard(directory, review)
        with patch.object(candidate, "effect_guard", side_effect=revoke_before_effect):
            with self.assertRaisesRegex(ValueError, "HUMAN_STOP"):
                candidate.run(self.directory, BRIDGE, ask=fixture_consent)
        journal = (self.directory / "journal.jsonl").read_bytes()
        self.assertIn(b'"type":"OPERATION_RESERVED"', journal)
        self.assertNotIn(b'"type":"SIGN_ENTER"', journal)
        self.assertFalse((self.directory / "imc").exists())

    def test_modified_human_review_blocks_dispatch(self):
        def modify(prompt):
            path = self.directory / "review.json"
            original = path.read_bytes()
            path.write_bytes(original.replace(b"CONTINUE", b"DECLINED", 1))
            self.assertNotEqual(path.read_bytes(), original)
            return fixture_consent(prompt)
        with self.assertRaisesRegex(ValueError, "REVIEW_CHANGED"):
            candidate.run(self.directory, BRIDGE, ask=modify)
        self.assertFalse((self.directory / "sign-entered").exists())

    def test_ario_veto_ends_run(self):
        def veto(req, **opts):
            return model_transport(req, decision="VETO", **opts)
        with patch("synthetic_decision.model_transport", side_effect=veto), self.assertRaisesRegex(ValueError, "VETO"):
            candidate.run(self.directory, BRIDGE, ask=lambda _: self.fail("requested founder approval after veto"))
        self.assertFalse((self.directory / "sign-entered").exists())


if __name__ == "__main__":
    BRIDGE = Path(sys.argv.pop(1)).resolve(strict=True)
    unittest.main()
