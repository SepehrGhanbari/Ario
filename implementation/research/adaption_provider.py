"""Adaption adapter boundary. Network transport must be explicitly injected.

Production SDK construction is intentionally absent. Unit tests use fake
transports; live transport is a separately gated future change.
"""
from __future__ import annotations

import json
from typing import Any, Callable

from research.reviewer_provider import (
    PreparedProviderRequest, ProviderExchange, ReviewRequest, ReviewState,
    TransportOutcome, canonical_json_bytes, sha256_bytes,
)


class DuplicateReviewSend(RuntimeError):
    pass


class ProviderDisabled(RuntimeError):
    pass


class AdaptionProvider:
    def __init__(
        self, *, model_ids: set[str],
        event_writer: Callable[[str, str, dict[str, Any]], Any],
        transport: Any | None = None, enabled: bool = False,
    ) -> None:
        self._model_ids = frozenset(model_ids)
        self._event_writer = event_writer
        self._transport = transport
        self._enabled = enabled

    def prepare(self, request: ReviewRequest, packet: bytes) -> PreparedProviderRequest:
        request.validate()
        if request.provider != "adaption":
            raise ValueError("provider must be 'adaption'")
        if request.model_id not in self._model_ids:
            raise ValueError("model ID is not in the explicitly supplied allowlist")
        if sha256_bytes(packet) != request.packet_sha256 or len(packet) != request.packet_bytes:
            raise ValueError("sanitized packet identity mismatch")
        body = canonical_json_bytes({
            "model": request.model_id,
            "messages": [{"role": "user", "content": packet.decode("utf-8")}],
            "max_tokens": request.max_output_tokens,
        })
        if sha256_bytes(body) != request.request_body_sha256 or len(body) != request.request_bytes:
            raise ValueError("canonical request body identity mismatch")
        return PreparedProviderRequest(request=request, body=body)

    def send_once(self, prepared: PreparedProviderRequest) -> ProviderExchange:
        if not self._enabled or self._transport is None:
            raise ProviderDisabled("Adaption transport is disabled; no request sent")
        rid = prepared.request.review_id
        created = self._event_writer(rid, "SEND_INTENT_DURABLE", {
            "request_body_sha256": sha256_bytes(prepared.body),
        })
        if created is False:
            raise DuplicateReviewSend(f"review {rid} already has a send intent")
        try:
            exchange = self._transport.send(
                prepared.body, timeout=prepared.request.timeout_seconds
            )
        except Exception as exc:
            self._event_writer(rid, "SENT_COMPLETION_UNKNOWN", {
                "error_type": type(exc).__name__,
            })
            raise
        if not isinstance(exchange, ProviderExchange):
            self._event_writer(rid, "SENT_COMPLETION_UNKNOWN", {
                "reason": "invalid_transport_result",
            })
            raise TypeError("transport must return ProviderExchange")
        self._event_writer(rid, "RESPONSE_RECEIVED", {
            "status_code": exchange.status_code,
            "provider_request_id": exchange.provider_request_id,
            "raw_response_sha256": (
                sha256_bytes(exchange.raw_body) if exchange.raw_body is not None else None
            ),
        })
        return exchange

    @staticmethod
    def classify_transport(exchange: ProviderExchange) -> TransportOutcome:
        if not exchange.transmitted:
            return TransportOutcome(ReviewState.PREPARED_NOT_SENT, exchange, "not_transmitted")
        if exchange.raw_body is None:
            return TransportOutcome(
                ReviewState.SENT_COMPLETION_UNKNOWN, exchange, "response_body_unavailable"
            )
        if exchange.status_code == 429:
            return TransportOutcome(
                ReviewState.SENT_COMPLETION_UNKNOWN, exchange, "rate_limited_no_retry"
            )
        if exchange.status_code is None or exchange.status_code >= 500:
            return TransportOutcome(
                ReviewState.SENT_COMPLETION_UNKNOWN, exchange, "provider_failure_no_retry"
            )
        return TransportOutcome(ReviewState.RESPONSE_RECEIVED, exchange)

    @staticmethod
    def decode_response(exchange: ProviderExchange) -> dict[str, Any]:
        if exchange.raw_body is None:
            raise ValueError("raw response body unavailable")
        parsed = json.loads(exchange.raw_body.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("provider response must be a JSON object")
        exchange.usage.validate()
        return parsed
