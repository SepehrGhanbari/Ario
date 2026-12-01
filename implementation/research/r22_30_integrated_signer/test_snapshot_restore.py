"""Failure-injection tests for the disposable emulator restore helper only."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ario_r2230.tpm import LabError, restore_state


class FakeTpm:
    def __init__(self, base):
        self.state = base / "tpm-state"
        self.state.mkdir()
        (self.state / "state.bin").write_bytes(b"original")
        self.running = True
        self.stops = 0
        self.starts = 0
        self.fail_starts = 0
        self.fail_stop = False

    def stop(self):
        self.stops += 1
        if self.fail_stop:
            raise OSError("stop failed")
        self.running = False

    def start(self):
        self.starts += 1
        if self.fail_starts:
            self.fail_starts -= 1
            self.running = True  # model a partially started process
            raise OSError("start failed")
        if not (self.state / "state.bin").is_file():
            raise OSError("state missing")
        self.running = True


class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.tpm = FakeTpm(self.base)
        self.source = self.base / "snapshot"
        self.source.mkdir()
        (self.source / "state.bin").write_bytes(b"snapshot")

    def assert_state(self, value):
        self.assertEqual((self.tpm.state / "state.bin").read_bytes(), value)
        self.assertEqual((self.source / "state.bin").read_bytes(), b"snapshot")

    def workspaces(self):
        return list(self.base.glob(".restore-*"))

    def test_success_preserves_previous_and_source(self):
        restore_state(self.tpm, self.source)
        self.assert_state(b"snapshot")
        self.assertTrue(self.tpm.running)
        self.assertEqual((self.workspaces()[0] / "original/state.bin").read_bytes(), b"original")

    def test_partial_copy_does_not_stop_or_change_live_state(self):
        def partial_copy(source, destination):
            destination.mkdir()
            (destination / "state.bin").write_bytes(b"partial")
            raise OSError("copy failed")
        with patch("ario_r2230.tpm.shutil.copytree", side_effect=partial_copy):
            with self.assertRaisesRegex(OSError, "copy failed"):
                restore_state(self.tpm, self.source)
        self.assert_state(b"original")
        self.assertTrue(self.tpm.running)
        self.assertEqual(self.tpm.stops, 0)
        self.assertEqual(self.workspaces(), [])

    def test_promotion_failure_restores_original(self):
        rename = Path.rename
        def fail_promotion(path, target):
            if path.name == "staged":
                raise OSError("promotion failed")
            return rename(path, target)
        with patch.object(Path, "rename", fail_promotion):
            with self.assertRaisesRegex(OSError, "promotion failed"):
                restore_state(self.tpm, self.source)
        self.assert_state(b"original")
        self.assertTrue(self.tpm.running)

    def test_failed_start_stops_candidate_and_restores_original(self):
        self.tpm.fail_starts = 1
        with self.assertRaisesRegex(OSError, "start failed"):
            restore_state(self.tpm, self.source)
        self.assert_state(b"original")
        self.assertTrue(self.tpm.running)
        self.assertEqual(self.tpm.stops, 2)
        self.assertEqual(self.tpm.starts, 2)
        self.assertEqual((self.workspaces()[0] / "failed/state.bin").read_bytes(), b"snapshot")

    def test_recovery_failure_retains_original_and_candidate(self):
        self.tpm.fail_starts = 2
        with self.assertRaisesRegex(LabError, "restore and recovery failed"):
            restore_state(self.tpm, self.source)
        self.assert_state(b"original")
        self.assertEqual((self.workspaces()[0] / "failed/state.bin").read_bytes(), b"snapshot")

    def test_stop_failure_leaves_original_in_place(self):
        self.tpm.fail_stop = True
        with self.assertRaisesRegex(OSError, "stop failed"):
            restore_state(self.tpm, self.source)
        self.assert_state(b"original")
        self.assertEqual(self.tpm.starts, 0)
        self.assertEqual((self.workspaces()[0] / "staged/state.bin").read_bytes(), b"snapshot")

    def test_alias_or_nested_source_rejected_before_stop(self):
        for source in (self.tpm.state, self.base, self.tpm.state / "nested"):
            if source.name == "nested":
                source.mkdir()
            with self.subTest(source=source):
                with self.assertRaises(LabError):
                    restore_state(self.tpm, source)
        self.assert_state(b"original")
        self.assertEqual(self.tpm.stops, 0)


if __name__ == "__main__":
    unittest.main()
