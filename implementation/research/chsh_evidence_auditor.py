"""Offline, research-only CHSH CSV and integrity-pin auditor.

Checks arithmetic and verifies that the input bytes match a caller-supplied
SHA-256 pin. It does not authenticate IBM, independently retrieve results,
certify a Bell test, or integrate with Ario runtime.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path
from typing import Any

EXPECTED_COLUMNS = (
    "experiment_id", "setting", "job_id", "backend", "shots",
    "outcome_00", "outcome_01", "outcome_10", "outcome_11",
    "correlation_E", "usage_RU", "status", "raw_counts_source",
)
EXPECTED_SETTINGS = ("A0B0", "A0B1", "A1B0", "A1B1")
EXPECTED_SOURCE = "OPERATOR_TRANSCRIBED_FROM_IBM_UI"
JOB_ID_RE = re.compile(r"^[A-Za-z0-9]{12,64}$")
INTEGER_RE = re.compile(r"^(0|[1-9][0-9]*)$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class AuditInputError(ValueError):
    """Raised when input does not satisfy the bounded CSV contract."""


def _strict_int(value: str, field: str, *, positive: bool = False) -> int:
    if not isinstance(value, str) or not INTEGER_RE.fullmatch(value):
        raise AuditInputError(f"INVALID_INTEGER:{field}")
    result = int(value)
    if positive and result <= 0:
        raise AuditInputError(f"NON_POSITIVE:{field}")
    return result


def _strict_decimal(value: str, field: str) -> Decimal:
    try:
        result = Decimal(value)
    except (InvalidOperation, TypeError):
        raise AuditInputError(f"INVALID_DECIMAL:{field}") from None
    if not result.is_finite():
        raise AuditInputError(f"NON_FINITE_DECIMAL:{field}")
    return result


def _as_fraction(value: Fraction) -> str:
    return f"{value.numerator}/{value.denominator}"


def _load_rows(raw: bytes) -> list[dict[str, str]]:
    if len(raw) > 65536:
        raise AuditInputError("INPUT_TOO_LARGE")
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise AuditInputError("INPUT_NOT_UTF8") from None

    try:
        reader = csv.DictReader(content.splitlines())
        if reader.fieldnames is None:
            raise AuditInputError("MISSING_HEADER")
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise AuditInputError("DUPLICATE_HEADER")
        if tuple(reader.fieldnames) != EXPECTED_COLUMNS:
            raise AuditInputError("HEADER_SCHEMA_MISMATCH")
        rows: list[dict[str, str]] = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise AuditInputError("ROW_WIDTH_MISMATCH")
            rows.append(dict(row))
    except csv.Error:
        raise AuditInputError("CSV_PARSE_ERROR") from None
    if len(rows) != 4:
        raise AuditInputError("EXPECTED_EXACTLY_FOUR_ROWS")
    return rows


def audit_csv(
    path: str | Path,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    """Check bytes against an external pin, then recompute data consistency.

    PASS_PROCESS means caller-pinned byte integrity plus internal consistency.
    It is not source authentication, IBM verification, or scientific certification.
    """
    try:
        try:
            raw = Path(path).read_bytes()
        except OSError as exc:
            raise AuditInputError(f"INPUT_UNREADABLE:{type(exc).__name__}") from None

        actual_sha256 = hashlib.sha256(raw).hexdigest()
        if expected_sha256 is None:
            raise AuditInputError("EXPECTED_SHA256_PIN_REQUIRED")
        if not isinstance(expected_sha256, str) or not SHA256_RE.fullmatch(expected_sha256):
            raise AuditInputError("INVALID_EXPECTED_SHA256_PIN")
        if actual_sha256 != expected_sha256:
            return {
                "schema": "ARIO-CHSH-EVIDENCE-AUDIT-0.2",
                "status": "HOLD",
                "reason": "SHA256_PIN_MISMATCH",
                "authority": "NONE",
                "content_integrity": "MISMATCH",
                "expected_sha256": expected_sha256,
                "actual_sha256": actual_sha256,
                "source_authentication": "NOT_PERFORMED",
                "bell_test_certification": "NOT_CERTIFIED",
                "ario_runtime_integration": "NONE_RESEARCH_ONLY_STANDALONE_TOOL",
            }

        rows = _load_rows(raw)
        by_setting: dict[str, dict[str, Any]] = {}
        seen_jobs: set[str] = set()
        experiment_ids: set[str] = set()
        backends: set[str] = set()
        usage_values: list[Decimal] = []

        for index, row in enumerate(rows, start=1):
            setting = row["setting"]
            if setting not in EXPECTED_SETTINGS:
                raise AuditInputError(f"UNKNOWN_SETTING:ROW_{index}")
            if setting in by_setting:
                raise AuditInputError(f"DUPLICATE_SETTING:{setting}")

            experiment_id = row["experiment_id"].strip()
            job_id = row["job_id"].strip()
            backend = row["backend"].strip()
            if not experiment_id:
                raise AuditInputError(f"MISSING_EXPERIMENT_ID:{setting}")
            if not JOB_ID_RE.fullmatch(job_id):
                raise AuditInputError(f"INVALID_JOB_ID_SHAPE:{setting}")
            if job_id in seen_jobs:
                raise AuditInputError(f"DUPLICATE_JOB_ID:{setting}")
            if not backend:
                raise AuditInputError(f"MISSING_BACKEND:{setting}")
            if row["status"].strip() != "Completed":
                raise AuditInputError(f"JOB_STATUS_NOT_COMPLETED:{setting}")
            if row["raw_counts_source"].strip() != EXPECTED_SOURCE:
                raise AuditInputError(f"UNDECLARED_RAW_SOURCE:{setting}")

            shots = _strict_int(row["shots"], f"shots:{setting}", positive=True)
            counts = {
                outcome: _strict_int(row[f"outcome_{outcome}"], f"outcome_{outcome}:{setting}")
                for outcome in ("00", "01", "10", "11")
            }
            if sum(counts.values()) != shots:
                raise AuditInputError(f"COUNTS_DO_NOT_SUM_TO_SHOTS:{setting}")

            numerator = counts["00"] + counts["11"] - counts["01"] - counts["10"]
            computed_e = Fraction(numerator, shots)
            reported_e = _strict_decimal(row["correlation_E"], f"correlation_E:{setting}")
            exact_e = Decimal(computed_e.numerator) / Decimal(computed_e.denominator)
            if abs(reported_e - exact_e) > Decimal("0.0000000005"):
                raise AuditInputError(f"REPORTED_CORRELATION_MISMATCH:{setting}")

            usage = _strict_decimal(row["usage_RU"], f"usage_RU:{setting}")
            if usage < 0:
                raise AuditInputError(f"NEGATIVE_USAGE:{setting}")

            experiment_ids.add(experiment_id)
            seen_jobs.add(job_id)
            backends.add(backend)
            usage_values.append(usage)
            by_setting[setting] = {
                "setting": setting,
                "job_id": job_id,
                "backend": backend,
                "shots": shots,
                "counts": counts,
                "correlation_fraction": _as_fraction(computed_e),
                "correlation_E": float(computed_e),
                "reported_correlation_E": str(reported_e),
                "usage_RU": str(usage),
                "status": "Completed",
                "raw_counts_source": EXPECTED_SOURCE,
            }

        if set(by_setting) != set(EXPECTED_SETTINGS):
            raise AuditInputError("SETTING_SET_INCOMPLETE")
        if len(experiment_ids) != 1:
            raise AuditInputError("MIXED_EXPERIMENT_IDS")
        if len(backends) != 1:
            raise AuditInputError("MIXED_BACKENDS")

        ordered = [by_setting[name] for name in EXPECTED_SETTINGS]
        correlations = [Fraction(item["correlation_fraction"]) for item in ordered]
        s_value = correlations[0] + correlations[1] + correlations[2] - correlations[3]
        s_float = float(s_value)
        standard_error = math.sqrt(sum(
            (1.0 - float(value) ** 2) / item["shots"]
            for value, item in zip(correlations, ordered)
        ))
        return {
            "schema": "ARIO-CHSH-EVIDENCE-AUDIT-0.2",
            "status": "PASS_PROCESS",
            "reason": "PINNED_BYTES_MATCH_AND_COUNTS_AND_ARITHMETIC_INTERNALLY_CONSISTENT",
            "authority": "NONE",
            "content_integrity": "MATCHES_CALLER_SUPPLIED_SHA256_PIN",
            "expected_sha256": expected_sha256,
            "actual_sha256": actual_sha256,
            "source_authentication": "NOT_PERFORMED",
            "raw_source": EXPECTED_SOURCE,
            "job_status_authentication": "NOT_PERFORMED_CSV_ASSERTION_ONLY",
            "experiment_id": next(iter(experiment_ids)),
            "backend": next(iter(backends)),
            "settings": ordered,
            "total_shots": sum(item["shots"] for item in ordered),
            "reported_total_usage_RU": str(sum(usage_values, Decimal("0"))),
            "chsh": {
                "formula": "E_A0B0 + E_A0B1 + E_A1B0 - E_A1B1",
                "exact_fraction": _as_fraction(s_value),
                "S": s_float,
                "classical_local_bound": 2.0,
                "ideal_quantum_reference": 2.0 * math.sqrt(2.0),
                "point_estimate_above_2": s_value > 2,
                "shot_noise_standard_error_approx": standard_error,
                "normal_95_percent_interval_approx": [
                    s_float - 1.96 * standard_error,
                    s_float + 1.96 * standard_error,
                ],
                "uncertainty_scope": "SHOT_NOISE_ONLY; SYSTEMATIC_ERROR_AND_DRIFT_NOT_MODELED",
            },
            "bell_test_certification": "NOT_CERTIFIED_DEVICE_INDEPENDENT_OR_LOOPHOLE_FREE",
            "ario_runtime_integration": "NONE_RESEARCH_ONLY_STANDALONE_TOOL",
            "limitations": [
                "The SHA-256 pin must come from a separately retained/reviewed reference; a digest supplied alongside a changed file provides no independent tamper protection.",
                "A matching digest proves byte equality to the supplied pin only, not that the pinned bytes originated from IBM.",
                "Job identifiers, statuses, backend metadata and RU values are CSV assertions; no IBM API re-query is performed.",
                "A point estimate above 2 is not by itself a loophole-free or device-independent Bell-test certification.",
                "Shot-noise uncertainty excludes systematic error, calibration drift and possible cross-job effects.",
                "No inference about Ario cognition, identity, memory or consciousness is supported.",
            ],
        }
    except AuditInputError as exc:
        return {
            "schema": "ARIO-CHSH-EVIDENCE-AUDIT-0.2",
            "status": "HOLD",
            "reason": str(exc),
            "authority": "NONE",
            "content_integrity": "NOT_ESTABLISHED",
            "source_authentication": "NOT_PERFORMED",
            "bell_test_certification": "NOT_CERTIFIED",
            "ario_runtime_integration": "NONE_RESEARCH_ONLY_STANDALONE_TOOL",
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counts_csv", help="CHSH counts CSV to audit (read-only)")
    parser.add_argument(
        "--expected-sha256",
        required=True,
        help="SHA-256 pin copied from a separately retained/reviewed reference",
    )
    args = parser.parse_args(argv)
    result = audit_csv(args.counts_csv, args.expected_sha256)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if result["status"] == "PASS_PROCESS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
