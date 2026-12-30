"""Synthetic tests for the research-only CHSH evidence auditor.

Run from implementation:
    python -m unittest tests.test_chsh_evidence_auditor -v

These tests cover bounded input, digest pinning and arithmetic only; they do
not authenticate IBM records or certify a loophole-free Bell test.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from research import chsh_evidence_auditor as auditor

FIELDS = list(auditor.EXPECTED_COLUMNS)
ROWS = [
    ["ARIO-CHSH-001", "A0B0", "dcp9emks3rfc73biusog", "ibm_kingston", "256", "114", "18", "17", "107", "0.7265625", "0.04", "Completed", auditor.EXPECTED_SOURCE],
    ["ARIO-CHSH-001", "A0B1", "dcp9tbm3bgfs73e16pqg", "ibm_kingston", "256", "113", "17", "29", "97", "0.640625", "0.04", "Completed", auditor.EXPECTED_SOURCE],
    ["ARIO-CHSH-001", "A1B0", "dcp9vc4s3rfc73bivg4g", "ibm_kingston", "256", "106", "23", "28", "99", "0.6015625", "0.04", "Completed", auditor.EXPECTED_SOURCE],
    ["ARIO-CHSH-001", "A1B1", "dcpa1lpkg2os73et2jvg", "ibm_kingston", "256", "27", "103", "108", "18", "-0.6484375", "0.04", "Completed", auditor.EXPECTED_SOURCE],
]


def write_csv(rows=None, fields=None):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(FIELDS if fields is None else fields)
    for row in ROWS if rows is None else rows:
        writer.writerow(row)
    tmp = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", suffix=".csv", delete=False)
    tmp.write(buffer.getvalue())
    tmp.close()
    return Path(tmp.name)


def pinned_audit(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return auditor.audit_csv(path, digest)


class ValidInputTests(unittest.TestCase):
    def test_known_dataset_recomputes_exact_chsh_value(self):
        path = write_csv()
        try:
            result = pinned_audit(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "PASS_PROCESS")
        self.assertEqual(result["chsh"]["exact_fraction"], "335/128")
        self.assertAlmostEqual(result["chsh"]["S"], 2.6171875)
        self.assertEqual(result["total_shots"], 1024)
        self.assertTrue(result["chsh"]["point_estimate_above_2"])
        self.assertEqual(result["content_integrity"], "MATCHES_CALLER_SUPPLIED_SHA256_PIN")

    def test_result_explicitly_does_not_authenticate_or_certify(self):
        path = write_csv()
        try:
            result = pinned_audit(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["authority"], "NONE")
        self.assertEqual(result["source_authentication"], "NOT_PERFORMED")
        self.assertIn("NOT_CERTIFIED", result["bell_test_certification"])
        self.assertEqual(result["ario_runtime_integration"], "NONE_RESEARCH_ONLY_STANDALONE_TOOL")

    def test_missing_pin_returns_hold(self):
        path = write_csv()
        try:
            result = auditor.audit_csv(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["reason"], "EXPECTED_SHA256_PIN_REQUIRED")

    def test_bad_pin_format_returns_hold(self):
        path = write_csv()
        try:
            result = auditor.audit_csv(path, "not-a-sha256")
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["reason"], "INVALID_EXPECTED_SHA256_PIN")

    def test_byte_tampering_after_pin_returns_hold(self):
        path = write_csv()
        try:
            original_pin = hashlib.sha256(path.read_bytes()).hexdigest()
            changed = [row.copy() for row in ROWS]
            changed[0][5:10] = ["115", "17", "17", "107", "0.734375"]
            path.write_text(
                "experiment_id,setting,job_id,backend,shots,outcome_00,outcome_01,outcome_10,outcome_11,correlation_E,usage_RU,status,raw_counts_source\n"
                + "\n".join(",".join(row) for row in changed),
                encoding="utf-8",
            )
            result = auditor.audit_csv(path, original_pin)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["reason"], "SHA256_PIN_MISMATCH")
        self.assertNotEqual(result["expected_sha256"], result["actual_sha256"])

    def test_recalculated_modified_data_with_new_pin_still_not_authenticated(self):
        path = write_csv()
        try:
            changed = [row.copy() for row in ROWS]
            changed[0][5:10] = ["115", "17", "17", "107", "0.734375"]
            path.write_text(
                "experiment_id,setting,job_id,backend,shots,outcome_00,outcome_01,outcome_10,outcome_11,correlation_E,usage_RU,status,raw_counts_source\n"
                + "\n".join(",".join(row) for row in changed),
                encoding="utf-8",
            )
            result = pinned_audit(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "PASS_PROCESS")
        self.assertEqual(result["source_authentication"], "NOT_PERFORMED")
        self.assertEqual(result["content_integrity"], "MATCHES_CALLER_SUPPLIED_SHA256_PIN")

    def test_counts_must_sum_to_declared_shots(self):
        rows = [row.copy() for row in ROWS]
        rows[0][5] = "115"
        path = write_csv(rows)
        try:
            result = pinned_audit(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("COUNTS_DO_NOT_SUM_TO_SHOTS", result["reason"])

    def test_reported_correlation_must_match_recomputed_counts(self):
        rows = [row.copy() for row in ROWS]
        rows[0][9] = "0.5"
        path = write_csv(rows)
        try:
            result = pinned_audit(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("REPORTED_CORRELATION_MISMATCH", result["reason"])

    def test_duplicate_setting_is_rejected(self):
        rows = [row.copy() for row in ROWS]
        rows[3][1] = "A1B0"
        path = write_csv(rows)
        try:
            result = pinned_audit(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("DUPLICATE_SETTING", result["reason"])

    def test_duplicate_job_id_is_rejected(self):
        rows = [row.copy() for row in ROWS]
        rows[1][2] = rows[0][2]
        path = write_csv(rows)
        try:
            result = pinned_audit(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("DUPLICATE_JOB_ID", result["reason"])

    def test_mixed_backend_is_rejected(self):
        rows = [row.copy() for row in ROWS]
        rows[2][3] = "ibm_fez"
        path = write_csv(rows)
        try:
            result = pinned_audit(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["reason"], "MIXED_BACKENDS")

    def test_non_completed_job_status_is_rejected(self):
        rows = [row.copy() for row in ROWS]
        rows[0][11] = "Queued"
        path = write_csv(rows)
        try:
            result = pinned_audit(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("JOB_STATUS_NOT_COMPLETED", result["reason"])

    def test_unknown_source_label_is_rejected(self):
        rows = [row.copy() for row in ROWS]
        rows[0][12] = "IBM_API_VERIFIED"
        path = write_csv(rows)
        try:
            result = pinned_audit(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("UNDECLARED_RAW_SOURCE", result["reason"])

    def test_wrong_header_is_rejected(self):
        path = write_csv(fields=FIELDS[:-1])
        try:
            result = pinned_audit(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["reason"], "HEADER_SCHEMA_MISMATCH")

    def test_cli_returns_nonzero_for_invalid_input(self):
        rows = [row.copy() for row in ROWS]
        rows[0][9] = "0"
        path = write_csv(rows)
        try:
            output = io.StringIO()
            with redirect_stdout(output):
                code = auditor.main([str(path), "--expected-sha256", hashlib.sha256(path.read_bytes()).hexdigest()])
            self.assertEqual(code, 2)
            self.assertEqual(json.loads(output.getvalue())["status"], "HOLD")
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
