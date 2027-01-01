"""Disposable archive tests; no historical archive or model is opened."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import annotate_first_garden_day09_translations as annot


class AnnotationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.paths = {
            "DAY09": self.root,
            "TRANSLATION_PATH": self.root / "translations-fa.json",
            "SUMMARY_PATH": self.root / "summary.json",
            "EVENT_PATH": self.root / "world-events.jsonl",
            "DECISIONS_PATH": self.root / "day09-decisions.json",
        }
        self.addCleanup(patch.stopall)
        patch.multiple(annot, **self.paths).start()
        self.events = []
        self.decisions = []
        for i in range(1, 4):
            branch = f"branch-{i:04d}"
            message = f"Synthetic fixture {i}"
            event = self.event("AGENT_DECISION", branch, {
                "message": message, "consent_authority_applies": False,
            })
            self.decisions.append({
                "agent": branch, "seq": i, "step": 9, "message": message,
                "event_hash": event["event_hash"], "consent_authority_applies": False,
            })
        self.summary = {
            "status": "SAME_WORLD_DAY09_COMPLETED",
            "ledger_valid": True, "ledger_event_count": len(self.events),
            "ledger_sha256": self.events[-1]["event_hash"],
            "decision_event_hashes": {d["agent"]: d["event_hash"] for d in self.decisions},
        }
        self.write_events()
        self.write_json(annot.DECISIONS_PATH, self.decisions)
        self.write_json(annot.SUMMARY_PATH, self.summary)

    def event(self, kind, actor, payload):
        body = {
            "seq": len(self.events) + 1, "step": 9,
            "world_id": annot.base.WORLD_ID, "event_type": kind,
            "actor_id": actor, "payload": payload,
            "previous_hash": self.events[-1]["event_hash"] if self.events else "0" * 64,
        }
        event = {**body, "event_hash": annot.digest(annot.canonical(body))}
        self.events.append(event)
        return event

    def write_events(self):
        annot.EVENT_PATH.write_bytes(b"".join(annot.canonical(e) + b"\n" for e in self.events))

    @staticmethod
    def write_json(path, data):
        path.write_bytes(annot.canonical(data) + b"\n")

    def snapshot(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir()}

    def run_script(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(annot.main(), 0)
        return json.loads(out.getvalue())

    def assert_refused(self, pattern):
        before = self.snapshot()
        with self.assertRaisesRegex(RuntimeError, pattern):
            self.run_script()
        self.assertEqual(self.snapshot(), before)

    def test_exact_repeat_is_read_only(self):
        first = self.run_script()
        before = self.snapshot()
        second = self.run_script()
        self.assertEqual(second["status"], "DAY09_PERSIAN_TRANSLATIONS_ALREADY_RECORDED")
        self.assertEqual(first["translation_file_sha256"], second["translation_file_sha256"])
        self.assertEqual(self.snapshot(), before)
        events = annot.base.verify_jsonl_events(annot.EVENT_PATH)
        self.assertEqual(len(events), 4)
        self.assertEqual(events[-1]["payload"]["translation_file_sha256"],
                         annot.digest(annot.TRANSLATION_PATH.read_bytes()))

    def test_unbound_file_preserved(self):
        annot.TRANSLATION_PATH.write_bytes(b"interrupted")
        self.assert_refused("DAY09_ANNOTATION_INCOMPLETE_OR_DUPLICATE")

    def test_interrupted_after_event_before_summary(self):
        self.run_script()
        self.write_json(annot.SUMMARY_PATH, self.summary)
        self.assert_refused("DAY09_LEDGER_HEAD_MISMATCH")

    def test_missing_file_after_committed_receipt(self):
        self.run_script()
        annot.TRANSLATION_PATH.unlink()
        self.assert_refused("DAY09_ANNOTATION_INCOMPLETE_OR_DUPLICATE")

    def test_changed_artifact_preserved(self):
        self.run_script()
        annot.TRANSLATION_PATH.write_bytes(annot.TRANSLATION_PATH.read_bytes() + b" ")
        self.assert_refused("DAY09_ANNOTATION_CONFLICT")

    def test_summary_only_marker_fails_closed(self):
        self.summary["translation_status"] = "TRANSLATIONS_RECORDED"
        self.write_json(annot.SUMMARY_PATH, self.summary)
        self.assert_refused("DAY09_ANNOTATION_INCOMPLETE_OR_DUPLICATE")

    def test_wrong_decision_text_fails_before_write(self):
        self.decisions[0]["message"] = "Wrong source"
        self.write_json(annot.DECISIONS_PATH, self.decisions)
        self.assert_refused("DAY09_DECISION_SOURCE_MISMATCH")

    def test_wrong_summary_source_fails_before_write(self):
        self.summary["decision_event_hashes"]["branch-0001"] = "0"*64
        self.write_json(annot.SUMMARY_PATH, self.summary)
        self.assert_refused("DAY09_SUMMARY_SOURCE_MISMATCH")

    def test_duplicate_valid_chain_does_not_overwrite(self):
        self.run_script()
        self.events = annot.base.verify_jsonl_events(annot.EVENT_PATH)
        old = self.events[-1]
        duplicate = self.event(old["event_type"], None, old["payload"])
        self.write_events()
        summary = annot.base.load_json(annot.SUMMARY_PATH)
        summary.update(ledger_sha256=duplicate["event_hash"],
                       ledger_event_count=len(self.events),
                       translation_annotation_event_hash=duplicate["event_hash"])
        self.write_json(annot.SUMMARY_PATH, summary)
        self.assert_refused("DAY09_ANNOTATION_INCOMPLETE_OR_DUPLICATE")

    def test_conflicting_translation_with_consistent_receipts_refused(self):
        self.run_script()
        content = annot.base.load_json(annot.TRANSLATION_PATH)
        content["records"]["branch-0001"]["persian_translation"] = "changed"
        self.write_json(annot.TRANSLATION_PATH, content)
        self.events = annot.base.verify_jsonl_events(annot.EVENT_PATH)[:-1]
        payload = {
            **annot.base.verify_jsonl_events(annot.EVENT_PATH)[-1]["payload"],
            "translation_file_sha256": annot.digest(annot.TRANSLATION_PATH.read_bytes()),
        }
        event = self.event("PERSIAN_TRANSLATION_ANNOTATION_ADDED", None, payload)
        self.write_events()
        summary = annot.base.load_json(annot.SUMMARY_PATH)
        summary.update(ledger_sha256=event["event_hash"],
                       translation_file_sha256=payload["translation_file_sha256"],
                       translation_annotation_event_hash=event["event_hash"])
        self.write_json(annot.SUMMARY_PATH, summary)
        self.assert_refused("DAY09_ANNOTATION_CONFLICT")

    def test_exclusive_create_race_preserves_competing_file(self):
        original = Path.open
        def race(path, mode="r", *args, **kwargs):
            if path == annot.TRANSLATION_PATH and mode == "xb":
                with original(path, "wb") as stream:
                    stream.write(b"competing writer")
            return original(path, mode, *args, **kwargs)
        before = self.snapshot()
        with patch.object(Path, "open", race):
            with self.assertRaises(FileExistsError):
                self.run_script()
        new = self.snapshot()
        self.assertEqual(new.pop("translations-fa.json"), b"competing writer")
        self.assertEqual(new, before)


if __name__ == "__main__":
    unittest.main()
