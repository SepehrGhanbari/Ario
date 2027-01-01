"""Fail-closed local credit reservations; no provider/network calls."""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
from typing import Any

from research.reviewer_provider import ReviewRequest, Usage, canonical_json_bytes


class BudgetHold(RuntimeError):
    pass


class DuplicateReservation(RuntimeError):
    pass


class _DirectoryLock:
    def __init__(self, path: Path, timeout: float = 2.0) -> None:
        self.path = path
        self.timeout = timeout

    def __enter__(self):
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                self.path.mkdir()
                return self
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise BudgetHold("budget lock is busy; fail closed")
                time.sleep(0.01)

    def __exit__(self, exc_type, exc, tb):
        self.path.rmdir()
        return False


@dataclass(frozen=True)
class PriceSnapshot:
    snapshot_id: str
    input_credits_per_million: str
    output_credits_per_million: str
    credit_unit: str
    verified: bool = False

    def validate(self) -> None:
        if not self.snapshot_id or not self.credit_unit or not self.verified:
            raise BudgetHold("price snapshot or credit unit is unverified")
        try:
            input_price = Decimal(self.input_credits_per_million)
            output_price = Decimal(self.output_credits_per_million)
            if (
                not input_price.is_finite() or not output_price.is_finite()
                or input_price < 0 or output_price < 0
            ):
                raise ValueError
        except Exception as exc:
            raise BudgetHold("invalid price snapshot") from exc


@dataclass(frozen=True)
class CostQuote:
    review_id: str
    maximum_input_tokens: int
    maximum_output_tokens: int
    maximum_cost: str
    credit_unit: str
    pricing_snapshot_id: str


@dataclass(frozen=True)
class Reconciliation:
    review_id: str
    status: str
    provider_reported_cost: str | None
    calculated_cost: str | None
    discrepancy: bool


def _ceil(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.00000001"), rounding=ROUND_CEILING)


class ReviewBudget:
    def __init__(self, root: str | Path, *, ceiling: str) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.ceiling = Decimal(ceiling)
        if not self.ceiling.is_finite() or self.ceiling <= 0:
            raise ValueError("budget ceiling must be positive")
        self.lock_path = self.root / ".budget-lock"

    def preflight(
        self, request: ReviewRequest, price: PriceSnapshot, *,
        maximum_input_tokens: int | None,
    ) -> CostQuote:
        request.validate()
        price.validate()
        if price.snapshot_id != request.pricing_snapshot_id:
            raise BudgetHold("request and price snapshot IDs differ")
        if (
            maximum_input_tokens is None
            or type(maximum_input_tokens) is not int
            or maximum_input_tokens < 0
        ):
            raise BudgetHold("input-token ceiling is unknown")
        input_cost = (
            Decimal(maximum_input_tokens) * Decimal(price.input_credits_per_million)
            / Decimal(1_000_000)
        )
        output_cost = (
            Decimal(request.max_output_tokens) * Decimal(price.output_credits_per_million)
            / Decimal(1_000_000)
        )
        maximum = _ceil(input_cost + output_cost)
        return CostQuote(
            request.review_id, maximum_input_tokens, request.max_output_tokens,
            str(maximum), price.credit_unit, price.snapshot_id,
        )

    def _records(self) -> list[dict[str, Any]]:
        records = []
        for path in self.root.glob("*.json"):
            try:
                records.append(json.loads(path.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError) as exc:
                raise BudgetHold("corrupt reservation record; fail closed") from exc
        return records

    @staticmethod
    def _safe_review_id(review_id: str) -> str:
        if not isinstance(review_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", review_id):
            raise BudgetHold("unsafe review ID")
        if review_id in {".", ".."}:
            raise BudgetHold("unsafe review ID")
        return review_id

    def reserve(self, quote: CostQuote) -> dict[str, Any]:
        safe_id = self._safe_review_id(quote.review_id)
        try:
            maximum_cost = Decimal(quote.maximum_cost)
        except Exception as exc:
            raise BudgetHold("invalid quote cost") from exc
        if not maximum_cost.is_finite() or maximum_cost < 0 or not quote.credit_unit:
            raise BudgetHold("invalid quote")
        with _DirectoryLock(self.lock_path):
            records = self._records()
            if any(row.get("review_id") == quote.review_id for row in records):
                raise DuplicateReservation(quote.review_id)
            held = sum(
                (
                    Decimal(row.get("calculated_cost", "0"))
                    if row.get("status") == "RECONCILED"
                    else Decimal(row["reserved_cost"])
                    for row in records
                    if row.get("status") != "RELEASED"
                ),
                Decimal("0"),
            )
            if held + maximum_cost > self.ceiling:
                raise BudgetHold("hard credit ceiling would be exceeded")
            record = {
                "review_id": quote.review_id,
                "reserved_cost": quote.maximum_cost,
                "credit_unit": quote.credit_unit,
                "pricing_snapshot_id": quote.pricing_snapshot_id,
                "status": "RESERVED",
            }
            path = self.root / f"{safe_id}.json"
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(canonical_json_bytes(record))
                stream.flush()
                os.fsync(stream.fileno())
            return record

    def reconcile(
        self, review_id: str, usage: Usage, price: PriceSnapshot, *,
        provider_reported_cost: str | None = None,
        provider_request_id: str | None = None,
    ) -> Reconciliation:
        usage.validate()
        safe_id = self._safe_review_id(review_id)
        path = self.root / f"{safe_id}.json"
        try:
            price.validate()
            price_valid = True
        except BudgetHold:
            # Invalid or unverified pricing must never be treated as zero cost.
            price_valid = False
        with _DirectoryLock(self.lock_path):
            if not path.exists():
                raise BudgetHold("reservation not found")
            record = json.loads(path.read_text(encoding="utf-8"))
            if (
                usage.source != "PROVIDER_REPORTED"
                or usage.input_tokens is None or usage.output_tokens is None
                or (usage.cached_input_tokens not in (None, 0))
                or (usage.other_billable_units not in (None, 0))
                or not price_valid
                or price.snapshot_id != record["pricing_snapshot_id"]
                or price.verified is not True
                or not provider_request_id
                or provider_reported_cost is None
            ):
                record["status"] = "COST_UNKNOWN"
                self._write_record(path, record)
                return Reconciliation(
                    review_id, "COST_UNKNOWN", provider_reported_cost, None, False
                )
            calculated = _ceil(
                Decimal(usage.input_tokens) * Decimal(price.input_credits_per_million)
                / Decimal(1_000_000)
                + Decimal(usage.output_tokens) * Decimal(price.output_credits_per_million)
                / Decimal(1_000_000)
            )
            try:
                reported = Decimal(provider_reported_cost)
                if reported is not None and (not reported.is_finite() or reported < 0):
                    raise ValueError("reported cost must be finite and non-negative")
            except Exception:
                record["status"] = "COST_UNKNOWN"
                self._write_record(path, record)
                return Reconciliation(
                    review_id, "COST_UNKNOWN", provider_reported_cost, str(calculated), True
                )
            reservation_ceiling = Decimal(record["reserved_cost"])
            over_reservation = calculated > reservation_ceiling
            discrepancy = (
                (reported is not None and reported != calculated)
                or over_reservation
            )
            record["status"] = "COST_UNKNOWN" if discrepancy else "RECONCILED"
            record["over_reservation"] = over_reservation
            record["calculated_cost"] = str(calculated)
            record["provider_reported_cost"] = provider_reported_cost
            record["provider_request_id"] = provider_request_id
            self._write_record(path, record)
            return Reconciliation(
                review_id, record["status"], provider_reported_cost,
                str(calculated), discrepancy,
            )

    @staticmethod
    def _write_record(path: Path, record: dict[str, Any]) -> None:
        temporary = path.with_suffix(".tmp")
        with temporary.open("wb") as stream:
            stream.write(canonical_json_bytes(record))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)

    def hold_unknown(self, review_id: str, reason: str) -> None:
        safe_id = self._safe_review_id(review_id)
        path = self.root / f"{safe_id}.json"
        with _DirectoryLock(self.lock_path):
            if not path.exists():
                raise BudgetHold("reservation not found")
            record = json.loads(path.read_text(encoding="utf-8"))
            record["status"] = "COST_UNKNOWN"
            record["unknown_reason"] = reason
            self._write_record(path, record)
