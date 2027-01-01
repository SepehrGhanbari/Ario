"""Offline-safe contracts for optional, single-attempt research reviewers.

This module deliberately contains no HTTP client and grants no Planner,
Agent, Workflow, memory, or production authority.
"""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Protocol


def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ReviewState(str, Enum):
    PREPARED_NOT_SENT = "PREPARED_NOT_SENT"
    BUDGET_RESERVED = "BUDGET_RESERVED"
    SEND_INTENT_DURABLE = "SEND_INTENT_DURABLE"
    SENT_COMPLETION_UNKNOWN = "SENT_COMPLETION_UNKNOWN"
    RESPONSE_RECEIVED = "RESPONSE_RECEIVED"
    RESPONSE_RECEIVED_UNPERSISTED = "RESPONSE_RECEIVED_UNPERSISTED"
    RESPONSE_PERSISTED = "RESPONSE_PERSISTED"
    RESPONSE_VALID = "RESPONSE_VALID"
    RESPONSE_INVALID = "RESPONSE_INVALID"
    COST_RECONCILED = "COST_RECONCILED"
    COST_UNKNOWN = "COST_UNKNOWN"
    EVIDENCE_PUBLISHED = "EVIDENCE_PUBLISHED"
    EVIDENCE_VERIFIED = "EVIDENCE_VERIFIED"
    CANCELLED_BEFORE_SEND = "CANCELLED_BEFORE_SEND"
    BUDGET_HOLD = "BUDGET_HOLD"
    PRIVACY_HOLD = "PRIVACY_HOLD"
    PROVIDER_DISABLED = "PROVIDER_DISABLED"
    PUBLISH_FAILED = "PUBLISH_FAILED"


@dataclass(frozen=True)
class ReviewRequest:
    review_id: str
    work_item_id: str
    provider: str
    model_id: str
    packet_path: str
    packet_sha256: str
    packet_bytes: int
    packet_version: str
    request_body_sha256: str
    request_bytes: int
    schema_version: str
    adapter_version: str
    pricing_snapshot_id: str
    max_output_tokens: int
    timeout_seconds: int
    created_at_utc: str = field(default_factory=utc_now)

    @property
    def idempotency_key(self) -> str:
        # Local duplicate-scheduling key only; not provider-side idempotency.
        return self.review_id

    def validate(self) -> None:
        if not self.review_id or not self.work_item_id or not self.provider or not self.model_id:
            raise ValueError("review identity fields must be non-empty")
        for name, digest in (
            ("packet_sha256", self.packet_sha256),
            ("request_body_sha256", self.request_body_sha256),
        ):
            if not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError(f"{name} must be a lowercase SHA-256 digest")
        if min(self.packet_bytes, self.request_bytes) < 0:
            raise ValueError("byte counts must be non-negative")
        if self.max_output_tokens <= 0 or self.timeout_seconds <= 0:
            raise ValueError("output-token and timeout limits must be positive")


@dataclass(frozen=True)
class Usage:
    input_tokens: int | None
    output_tokens: int | None
    cached_input_tokens: int | None = None
    other_billable_units: int | None = None
    source: str = "UNKNOWN"
    raw_usage_sha256: str | None = None

    def validate(self) -> None:
        if self.source not in {"PROVIDER_REPORTED", "LOCAL_ESTIMATE", "UNKNOWN"}:
            raise ValueError("invalid usage source")
        for value in (
            self.input_tokens, self.output_tokens,
            self.cached_input_tokens, self.other_billable_units,
        ):
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError("usage values must be non-negative integers or null")


@dataclass(frozen=True)
class PreparedProviderRequest:
    request: ReviewRequest
    body: bytes
    headers: dict[str, str] = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class ProviderExchange:
    status_code: int | None
    raw_body: bytes | None
    headers: dict[str, str] = field(default_factory=dict)
    provider_request_id: str | None = None
    usage: Usage = field(default_factory=lambda: Usage(None, None))
    finish_reason: str | None = None
    error_code: str | None = None
    transmitted: bool = True


@dataclass(frozen=True)
class TransportOutcome:
    state: ReviewState
    exchange: ProviderExchange | None
    reason: str | None = None


class ReviewerProvider(Protocol):
    def prepare(self, request: ReviewRequest, packet: bytes) -> PreparedProviderRequest: ...
    def send_once(self, prepared: PreparedProviderRequest) -> ProviderExchange: ...
    def classify_transport(self, exchange: ProviderExchange) -> TransportOutcome: ...


def new_review_id() -> str:
    return str(uuid.uuid4())


def request_record(request: ReviewRequest) -> dict[str, Any]:
    request.validate()
    return asdict(request)
