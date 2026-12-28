"""Synthetic tests for the research-only CHSH evidence auditor.

Run from implementation:
    python -m unittest tests.test_chsh_evidence_auditor -v

Tests cover arithmetic and input handling only, not IBM authentication or a
loophole-free Bell test.
"""
from __future__ import annotations

import csv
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


class ValidInputTests(unittest.TestCase):
    def test_known_dataset_recomputes_exact_chsh_value(self):
        path = write_csv()
        try:
            result = auditor.audit_csv(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "PASS_PROCESS")
        self.assertEqual(result["chsh"]["exact_fraction"], "335/128")
        self.assertAlmostEqual(result["chsh"]["S"], 2.6171875)
        self.assertEqual(result["total_shots"], 1024)
        self.assertTrue(result["chsh"]["point_estimate_above_2"])

    def test_result_explicitly_does_not_authenticate_or_certify(self):
        path = write_csv()
        try:
            result = auditor.audit_csv(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["authority"], "NONE")
        self.assertEqual(result["source_authentication"], "NOT_PERFORMED")
        self.assertIn("NOT_CERTIFIED", result["bell_test_certification"])
        self.assertEqual(result["ario_runtime_integration"], "NONE_RESEARCH_ONLY_STANDALONE_TOOL")

    def test_counts_must_sum_to_declared_shots(self):
        rows = [row.copy() for row in ROWS]
        rows[0][5] = "115"
        path = write_csv(rows)
        try:
            result = auditor.audit_csv(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("COUNTS_DO_NOT_SUM_TO_SHOTS", result["reason"])

    def test_reported_correlation_must_match_recomputed_counts(self):
        rows = [row.copy() for row in ROWS]
        rows[0][9] = "0.5"
        path = write_csv(rows)
        try:
            result = auditor.audit_csv(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("REPORTED_CORRELATION_MISMATCH", result["reason"])

    def test_duplicate_setting_is_rejected(self):
        rows = [row.copy() for row in ROWS]
        rows[3][1] = "A1B0"
        path = write_csv(rows)
        try:
            result = auditor.audit_csv(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("DUPLICATE_SETTING", result["reason"])

    def test_duplicate_job_id_is_rejected(self):
        rows = [row.copy() for row in ROWS]
        rows[1][2] = rows[0][2]
        path = write_csv(rows)
        try:
            result = auditor.audit_csv(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("DUPLICATE_JOB_ID", result["reason"])

    def test_mixed_backend_is_rejected(self):
        rows = [row.copy() for row in ROWS]
        rows[2][3] = "ibm_fez"
        path = write_csv(rows)
        try:
            result = auditor.audit_csv(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["reason"], "MIXED_BACKENDS")

    def test_non_completed_job_status_is_rejected(self):
        rows = [row.copy() for row in ROWS]
        rows[0][11] = "Queued"
        path = write_csv(rows)
        try:
            result = auditor.audit_csv(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("JOB_STATUS_NOT_COMPLETED", result["reason"])

    def test_unknown_source_label_is_rejected(self):
        rows = [row.copy() for row in ROWS]
        rows[0][12] = "IBM_API_VERIFIED"
        path = write_csv(rows)
        try:
            result = auditor.audit_csv(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("UNDECLARED_RAW_SOURCE", result["reason"])

    def test_recomputed_changed_counts_still_remain_unauthenticated(self):
        rows = [row.copy() for row in ROWS]
        rows[0][5:9] = ["115", "17", "17", "107"]
        rows[0][9] = "0.734375"
        path = write_csv(rows)
        try:
            result = auditor.audit_csv(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result["status"], "PASS_PROCESS")
        self.assertEqual(result["source_authentication"], "NOT_PERFORMED")

    def test_wrong_header_is_rejected(self):
        path = write_csv(fields=FIELDS[:-1])
        try:
            result = auditor.audit_csv(path)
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
                code = auditor.main([str(path)])
            self.assertEqual(code, 2)
            self.assertEqual(json.loads(output.getvalue())["status"], "HOLD")
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
