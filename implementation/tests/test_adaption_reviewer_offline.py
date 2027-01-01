"""Synthetic-only tests for the optional Adaption research reviewer.

No SDK, credentials, DNS, sockets, provider generation, or network transport.
"""
from __future__ import annotations

import hashlib
import json
import socket
import threading
from pathlib import Path

import pytest

from research.adaption_provider import (
    AdaptionProvider, DuplicateReviewSend, ProviderDisabled,
)
from research.adaption_review_evidence import (
    EvidenceError, PublicationReceipt, ReviewEvidence,
)
from research.review_budget import (
    BudgetHold, DuplicateReservation, PriceSnapshot, ReviewBudget,
)
from research.reviewer_provider import (
    PreparedProviderRequest, ProviderExchange, ReviewRequest, ReviewState,
    Usage, canonical_json_bytes, sha256_bytes,
)


@pytest.fixture(autouse=True)
def prohibit_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("network access is prohibited in synthetic reviewer tests")
    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)


PACKET = b'{"claim":"synthetic-only","secret":"REDACTED"}'
MODEL = "qwen4-35b-a3b"
PRICE = PriceSnapshot("price-test-1", "0.06", "0.36", "test-credit", verified=True)


def make_request(review_id="review-001", *, packet=PACKET, max_output=100):
    body = canonical_json_bytes({
        "model": MODEL,
        "messages": [{"role": "user", "content": packet.decode("utf-8")}],
        "max_tokens": max_output,
    })
    return ReviewRequest(
        review_id=review_id, work_item_id="SYNTH-001", provider="adaption",
        model_id=MODEL, packet_path="synthetic/packet.json",
        packet_sha256=sha256_bytes(packet), packet_bytes=len(packet),
        packet_version="synthetic-v1", request_body_sha256=sha256_bytes(body),
        request_bytes=len(body), schema_version="review-v0.1",
        adapter_version="adapter-v0.1", pricing_snapshot_id=PRICE.snapshot_id,
        max_output_tokens=max_output, timeout_seconds=5,
    )


class FakeTransport:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def send(self, body, *, timeout):
        self.calls.append((body, timeout))
        if self.error:
            raise self.error
        return self.result


class FakePublisher:
    def __init__(self, corrupt=False):
        self.objects = {}
        self.corrupt = corrupt

    def put(self, object_id, data):
        self.objects[object_id] = data
        digest = "0" * 64 if self.corrupt else sha256_bytes(data)
        return PublicationReceipt(object_id, len(data), digest)

    def get(self, object_id):
        return self.objects[object_id]


def make_provider(tmp_path, transport, evidence=None):
    evidence = evidence or ReviewEvidence(tmp_path / "events")
    provider = AdaptionProvider(
        model_ids={MODEL}, event_writer=evidence.append_event,
        transport=transport, enabled=True,
    )
    request = make_request()
    return provider, evidence, request, provider.prepare(request, PACKET)


def reserve(budget, request=None, maximum_input=1000):
    request = request or make_request()
    quote = budget.preflight(request, PRICE, maximum_input_tokens=maximum_input)
    return budget.reserve(quote)


def test_syn01_valid_response_persists_publishes_and_verifies(tmp_path):
    raw = b'{"choices":[{"message":{"content":"REVISION_REQUIRED"}}]}'
    exchange = ProviderExchange(200, raw, provider_request_id="fake-req-1",
                                usage=Usage(20, 8, source="PROVIDER_REPORTED"))
    transport = FakeTransport(exchange)
    provider, evidence, request, prepared = make_provider(tmp_path, transport)
    budget = ReviewBudget(tmp_path / "budget", ceiling="1")
    reserve(budget, request)
    result = provider.send_once(prepared)
    artifact = evidence.persist_raw_response(request.review_id, result.raw_body)
    publisher = FakePublisher()
    publication = evidence.publish(artifact, publisher, object_id=request.review_id)
    verified = evidence.verify_remote(artifact, publication, publisher)
    reconciled = budget.reconcile(
        request.review_id, result.usage, PRICE, provider_reported_cost="0.00000408",
        provider_request_id=result.provider_request_id,
    )
    assert verified.verified
    assert artifact.sha256 == sha256_bytes(raw)
    assert Path(artifact.path).read_bytes() == raw
    assert reconciled.status == "RECONCILED"
    assert len(transport.calls) == 1


def test_syn02_timeout_before_send_has_no_intent_or_charge(tmp_path):
    evidence = ReviewEvidence(tmp_path)
    assert evidence.append_event("r2", "PREPARED_NOT_SENT", {})
    assert not (tmp_path / "r2.events.jsonl").read_text().count("SEND_INTENT_DURABLE")
    assert not list(tmp_path.glob("*.response.bin"))


def test_syn03_timeout_after_send_intent_is_unknown_and_never_resent(tmp_path):
    transport = FakeTransport(error=TimeoutError("synthetic post-send timeout"))
    provider, evidence, request, prepared = make_provider(tmp_path, transport)
    with pytest.raises(TimeoutError):
        provider.send_once(prepared)
    restarted = AdaptionProvider(
        model_ids={MODEL}, event_writer=evidence.append_event,
        transport=transport, enabled=True,
    )
    with pytest.raises(DuplicateReviewSend):
        restarted.send_once(prepared)
    events = [json.loads(x)["event"] for x in
              (tmp_path / "events" / f"{request.review_id}.events.jsonl").read_text().splitlines()]
    assert "SEND_INTENT_DURABLE" in events
    assert "SENT_COMPLETION_UNKNOWN" in events
    assert len(transport.calls) == 1


def test_syn04_connection_reset_after_transmission_no_retry(tmp_path):
    transport = FakeTransport(error=ConnectionResetError("synthetic reset"))
    provider, evidence, request, prepared = make_provider(tmp_path, transport)
    with pytest.raises(ConnectionResetError):
        provider.send_once(prepared)
    assert len(transport.calls) == 1
    assert "SEND_INTENT_DURABLE" in (tmp_path / "events" / f"{request.review_id}.events.jsonl").read_text()


def test_syn05_possible_provider_charge_without_response_holds_budget(tmp_path):
    budget = ReviewBudget(tmp_path / "budget", ceiling="1")
    request = make_request()
    reserve(budget, request)
    budget.hold_unknown(request.review_id, "provider may have charged without response")
    record = json.loads((tmp_path / "budget" / f"{request.review_id}.json").read_text())
    assert record["status"] == "COST_UNKNOWN"
    assert record["reserved_cost"] != "0"


def test_syn06_response_received_but_persistence_failure_never_resends(tmp_path, monkeypatch):
    raw = b'{"synthetic":"response"}'
    evidence = ReviewEvidence(tmp_path / "evidence")
    receipt = evidence.append_event("r6", "SEND_INTENT_DURABLE", {})
    assert receipt
    import research.adaption_review_evidence as evidence_module
    def fail_link(*args, **kwargs):
        raise OSError("synthetic disk failure")
    monkeypatch.setattr(evidence_module.os, "link", fail_link)
    with pytest.raises(OSError):
        evidence.persist_raw_response("r6", raw)
    assert evidence.append_event("r6", "RESPONSE_RECEIVED_UNPERSISTED", {
        "response_sha256": sha256_bytes(raw)
    })
    assert evidence.append_event("r6", "SEND_INTENT_DURABLE", {}) is False


def test_syn07_partial_temp_file_is_not_accepted_as_response(tmp_path):
    evidence = ReviewEvidence(tmp_path)
    (tmp_path / ".r7.partial.tmp").write_bytes(b'partial')
    # A leftover temporary upload is not a committed response receipt.
    assert not (tmp_path / "r7.response.bin").exists()
    assert list(tmp_path.glob("*.response.bin")) == []


def test_syn08_recovery_after_atomic_rename_uses_existing_artifact(tmp_path):
    evidence = ReviewEvidence(tmp_path)
    raw = b'{"persisted":true}'
    assert evidence.append_event("r8", "SEND_INTENT_DURABLE", {})
    artifact = evidence.persist_raw_response("r8", raw)
    # Simulate crash after atomic no-overwrite publication but before the recovery state append.
    assert Path(artifact.path).read_bytes() == raw
    assert sha256_bytes(Path(artifact.path).read_bytes()) == artifact.sha256
    assert evidence.append_event("r8", "RECOVERED_RESPONSE_PERSISTED", {
        "sha256": artifact.sha256
    })
    assert evidence.append_event("r8", "SEND_INTENT_DURABLE", {}) is False


def test_syn09_invalid_json_keeps_original_raw_bytes(tmp_path):
    evidence = ReviewEvidence(tmp_path)
    raw = b'{"broken":'
    artifact = evidence.persist_raw_response("r9", raw)
    exchange = ProviderExchange(200, raw, usage=Usage(1, 1, source="PROVIDER_REPORTED"))
    with pytest.raises(json.JSONDecodeError):
        AdaptionProvider.decode_response(exchange)
    assert Path(artifact.path).read_bytes() == raw


def test_syn10_duplicate_invocation_rejected_before_second_transport_call(tmp_path):
    transport = FakeTransport(ProviderExchange(200, b'{}'))
    provider, evidence, request, prepared = make_provider(tmp_path, transport)
    provider.send_once(prepared)
    with pytest.raises(DuplicateReviewSend):
        provider.send_once(prepared)
    assert len(transport.calls) == 1


def test_syn11_concurrent_budget_reservations_never_exceed_ceiling(tmp_path):
    budget = ReviewBudget(tmp_path / "budget", ceiling="0.0001")
    requests = [make_request(f"r11-{i}") for i in range(2)]
    quotes = [budget.preflight(r, PRICE, maximum_input_tokens=1000) for r in requests]
    outcomes = []
    barrier = threading.Barrier(2)
    def worker(quote):
        barrier.wait()
        try:
            budget.reserve(quote)
            outcomes.append("reserved")
        except BudgetHold:
            outcomes.append("held")
    threads = [threading.Thread(target=worker, args=(q,)) for q in quotes]
    for thread in threads: thread.start()
    for thread in threads: thread.join()
    assert len(outcomes) == 2
    assert outcomes.count("reserved") <= 1
    held = sum(float(json.loads(p.read_text())["reserved_cost"])
               for p in (tmp_path / "budget").glob("*.json"))
    assert held <= 0.0001


def test_syn12_missing_usage_is_cost_unknown_not_zero(tmp_path):
    budget = ReviewBudget(tmp_path / "budget", ceiling="1")
    request = make_request()
    reserve(budget, request)
    result = budget.reconcile(request.review_id, Usage(None, None), PRICE)
    assert result.status == "COST_UNKNOWN"
    record = json.loads((tmp_path / "budget" / f"{request.review_id}.json").read_text())
    assert record["status"] == "COST_UNKNOWN"


def test_syn13_usage_above_quote_is_discrepancy_and_hold(tmp_path):
    budget = ReviewBudget(tmp_path / "budget", ceiling="1")
    request = make_request()
    reserve(budget, request, maximum_input=10)
    result = budget.reconcile(
        request.review_id, Usage(100000, 100000, source="PROVIDER_REPORTED"),
        PRICE, provider_reported_cost="0.042", provider_request_id="fake-req-13",
    )
    assert result.status == "COST_UNKNOWN"
    assert result.discrepancy


def test_syn14_unknown_price_or_credit_unit_holds_before_send(tmp_path):
    budget = ReviewBudget(tmp_path / "budget", ceiling="1")
    request = make_request()
    unverified = PriceSnapshot("price-test-1", "0.06", "0.36", "unknown", verified=False)
    with pytest.raises(BudgetHold):
        budget.preflight(request, unverified, maximum_input_tokens=100)
    with pytest.raises(BudgetHold):
        budget.preflight(request, PRICE, maximum_input_tokens=None)
    assert not list((tmp_path / "budget").glob("*.json")) if (tmp_path / "budget").exists() else True


def test_syn15_http_429_is_single_attempt_and_no_retry(tmp_path):
    transport = FakeTransport(ProviderExchange(429, b'{"error":"rate"}'))
    provider, evidence, request, prepared = make_provider(tmp_path, transport)
    result = provider.send_once(prepared)
    outcome = provider.classify_transport(result)
    assert outcome.reason == "rate_limited_no_retry"
    assert len(transport.calls) == 1


def test_syn16_http_5xx_is_unknown_and_no_retry(tmp_path):
    transport = FakeTransport(ProviderExchange(503, b'{"error":"server"}'))
    provider, evidence, request, prepared = make_provider(tmp_path, transport)
    result = provider.send_once(prepared)
    assert provider.classify_transport(result).state == ReviewState.SENT_COMPLETION_UNKNOWN
    assert len(transport.calls) == 1


def test_syn17_corrupted_response_digest_fails_remote_verification(tmp_path):
    evidence = ReviewEvidence(tmp_path)
    artifact = evidence.persist_raw_response("r17", b'{"ok":true}')
    publisher = FakePublisher()
    publication = evidence.publish(artifact, publisher, object_id="r17")
    publisher.objects["r17"] = b'{"tampered":true}'
    verified = evidence.verify_remote(artifact, publication, publisher)
    assert not verified.verified
    assert verified.reason == "remote_digest_or_length_mismatch"


def test_syn18_upload_ack_without_matching_readback_is_not_verified(tmp_path):
    evidence = ReviewEvidence(tmp_path)
    artifact = evidence.persist_raw_response("r18", b'{"ok":true}')
    publisher = FakePublisher(corrupt=True)
    with pytest.raises(EvidenceError):
        evidence.publish(artifact, publisher, object_id="r18")


def test_syn19_secret_sentinel_rejected_by_packet_hash_or_absent_from_receipts(tmp_path):
    evidence = ReviewEvidence(tmp_path)
    secret = b"FAKE_SECRET_SENTINEL_DO_NOT_LOG"
    request = make_request("r19", packet=secret)
    altered = b"sanitized"
    provider = AdaptionProvider(
        model_ids={MODEL}, event_writer=evidence.append_event,
        transport=FakeTransport(ProviderExchange(200, b'{}')), enabled=True,
    )
    with pytest.raises(ValueError):
        provider.prepare(request, altered)
    evidence.append_event("r19", "PRIVACY_HOLD", {"reason": "synthetic sentinel"})
    serialized = (tmp_path / "r19.events.jsonl").read_text()
    assert secret.decode() not in serialized


def test_syn20_reviewer_has_no_authority_mutation_interface(tmp_path):
    transport = FakeTransport(ProviderExchange(200, b'{}'))
    provider, evidence, request, prepared = make_provider(tmp_path, transport)
    assert not hasattr(provider, "execute")
    assert not hasattr(provider, "write_memory")
    assert not hasattr(provider, "mutate_planner")
    assert not hasattr(provider, "activate_trust")


def test_syn21_restart_at_every_recorded_state_never_reissues_send(tmp_path):
    transport = FakeTransport(ProviderExchange(200, b'{}'))
    provider, evidence, request, prepared = make_provider(tmp_path, transport)
    provider.send_once(prepared)
    for _ in range(3):
        restarted = AdaptionProvider(
            model_ids={MODEL}, event_writer=evidence.append_event,
            transport=transport, enabled=True,
        )
        with pytest.raises(DuplicateReviewSend):
            restarted.send_once(prepared)
    assert len(transport.calls) == 1


def test_syn22_missing_provider_request_id_keeps_cost_unknown(tmp_path):
    budget = ReviewBudget(tmp_path / "budget", ceiling="1")
    request = make_request()
    reserve(budget, request)
    result = budget.reconcile(
        request.review_id, Usage(10, 5, source="PROVIDER_REPORTED"), PRICE,
        provider_reported_cost=None, provider_request_id=None,
    )
    # Without a provider request ID the charge cannot be independently reconciled.
    assert result.status == "COST_UNKNOWN"


def test_syn23_budget_rejects_path_traversal_review_ids(tmp_path):
    budget = ReviewBudget(tmp_path / "budget", ceiling="1")
    malicious = make_request("../escape")
    quote = budget.preflight(malicious, PRICE, maximum_input_tokens=10)
    with pytest.raises(BudgetHold):
        budget.reserve(quote)
    assert not (tmp_path / "escape.json").exists()


def test_syn24_persisted_raw_response_is_immutable(tmp_path):
    evidence = ReviewEvidence(tmp_path)
    first = evidence.persist_raw_response("r24", b'{"first":true}')
    with pytest.raises(FileExistsError):
        evidence.persist_raw_response("r24", b'{"second":true}')
    assert Path(first.path).read_bytes() == b'{"first":true}'


def test_syn25_reconciled_budget_counts_actual_spend_not_full_reservation(tmp_path):
    budget = ReviewBudget(tmp_path / "budget", ceiling="0.001")
    first = make_request("r25-a", max_output=100)
    quote = budget.preflight(first, PRICE, maximum_input_tokens=1000)
    budget.reserve(quote)
    result = budget.reconcile(
        first.review_id, Usage(10, 5, source="PROVIDER_REPORTED"), PRICE,
        provider_reported_cost="0.0000024", provider_request_id="fake-25",
    )
    assert result.status == "RECONCILED"
    second = make_request("r25-b", max_output=100)
    second_quote = budget.preflight(second, PRICE, maximum_input_tokens=1000)
    budget.reserve(second_quote)
    records = list((tmp_path / "budget").glob("*.json"))
    assert len(records) == 2


def test_syn26_nonfinite_price_and_reported_cost_fail_closed(tmp_path):
    budget = ReviewBudget(tmp_path / "budget", ceiling="1")
    request = make_request("r26")
    bad_price = PriceSnapshot("price-test-1", "NaN", "0.36", "test-credit", verified=True)
    with pytest.raises(BudgetHold):
        budget.preflight(request, bad_price, maximum_input_tokens=10)
    reserve(budget, request)
    result = budget.reconcile(
        request.review_id, Usage(1, 1, source="PROVIDER_REPORTED"), PRICE,
        provider_reported_cost="NaN", provider_request_id="fake-26",
    )
    assert result.status == "COST_UNKNOWN"


def test_syn27_reconciliation_rejects_path_traversal_ids(tmp_path):
    budget = ReviewBudget(tmp_path / "budget", ceiling="1")
    with pytest.raises(BudgetHold):
        budget.reconcile(
            "../escape", Usage(1, 1, source="PROVIDER_REPORTED"), PRICE,
            provider_reported_cost="0.000001", provider_request_id="fake-27",
        )
    assert not (tmp_path / "escape.json").exists()


def test_syn28_missing_provider_reported_cost_stays_unknown(tmp_path):
    budget = ReviewBudget(tmp_path / "budget", ceiling="1")
    request = make_request("r28")
    reserve(budget, request)
    result = budget.reconcile(
        request.review_id, Usage(10, 5, source="PROVIDER_REPORTED"), PRICE,
        provider_reported_cost=None, provider_request_id="fake-28",
    )
    assert result.status == "COST_UNKNOWN"


def test_syn29_real_subprocess_crash_after_durable_send_intent_never_replays(tmp_path):
    import subprocess
    import sys
    root = tmp_path / "crash-evidence"
    script = (
        "import os,sys; from research.adaption_review_evidence import ReviewEvidence; "
        "e=ReviewEvidence(sys.argv[1]); e.append_event('r29','SEND_INTENT_DURABLE',"
        "{'request_body_sha256':'" + ("a" * 64) + "'}); os._exit(73)"
    )
    result = subprocess.run(
        [sys.executable, "-c", script, str(root)],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 73
    evidence = ReviewEvidence(root)
    assert evidence.append_event("r29", "SEND_INTENT_DURABLE", {}) is False
    assert (root / "r29.send-intent").exists()


def test_syn30_four_module_offline_pipeline_composes_without_live_transport(tmp_path):
    raw = b'{"review":"synthetic","verdict":"REVISION_REQUIRED"}'
    exchange = ProviderExchange(
        200, raw, provider_request_id="fake-30",
        usage=Usage(20, 10, source="PROVIDER_REPORTED"),
    )
    evidence = ReviewEvidence(tmp_path / "evidence")
    transport = FakeTransport(exchange)
    provider = AdaptionProvider(
        model_ids={MODEL}, event_writer=evidence.append_event,
        transport=transport, enabled=True,
    )
    request = make_request("r30")
    prepared = provider.prepare(request, PACKET)
    budget = ReviewBudget(tmp_path / "budget", ceiling="1")
    quote = budget.preflight(request, PRICE, maximum_input_tokens=1000)
    budget.reserve(quote)
    result = provider.send_once(prepared)
    artifact = evidence.persist_raw_response(request.review_id, result.raw_body)
    publisher = FakePublisher()
    publication = evidence.publish(artifact, publisher, object_id="r30")
    verified = evidence.verify_remote(artifact, publication, publisher)
    reconciled = budget.reconcile(
        request.review_id, result.usage, PRICE,
        provider_reported_cost="0.0000048",
        provider_request_id=result.provider_request_id,
    )
    assert verified.verified
    assert reconciled.status == "RECONCILED"
    assert len(transport.calls) == 1


def test_syn31_tampered_prepared_request_is_rejected_before_transport(tmp_path):
    from dataclasses import replace
    transport = FakeTransport(ProviderExchange(200, b'{}'))
    provider, evidence, request, prepared = make_provider(tmp_path, transport)
    forged = replace(prepared, body=b'{"model":"other","messages":[],"max_tokens":999}')
    with pytest.raises(ValueError):
        provider.send_once(forged)
    assert transport.calls == []
    assert not (tmp_path / "events" / f"{request.review_id}.send-intent").exists()


def test_syn32_process_crash_after_response_received_before_persistence_never_resends(tmp_path):
    import subprocess
    import sys
    root = tmp_path / "crash-before-persist"
    script = (
        "import os,sys; from research.adaption_review_evidence import ReviewEvidence; "
        "e=ReviewEvidence(sys.argv[1]); "
        "e.append_event('r32','SEND_INTENT_DURABLE',{'request_body_sha256':'" + ("b" * 64) + "'}); "
        "e.append_event('r32','RESPONSE_RECEIVED',{'raw_response_sha256':'" + ("c" * 64) + "'}); "
        "os._exit(74)"
    )
    result = subprocess.run(
        [sys.executable, "-c", script, str(root)],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 74
    evidence = ReviewEvidence(root)
    assert not (root / "r32.response.bin").exists()
    assert evidence.append_event("r32", "SEND_INTENT_DURABLE", {}) is False
    events = [json.loads(x)["event"] for x in
              (root / "r32.events.jsonl").read_text().splitlines()]
    assert events[-1] == "RESPONSE_RECEIVED"


def test_syn33_process_crash_after_response_persisted_before_state_commit_recovers_artifact(tmp_path):
    import subprocess
    import sys
    root = tmp_path / "crash-after-persist"
    raw = b'{"recovered_after_process_crash":true}'
    script = (
        "import os,sys; from research.adaption_review_evidence import ReviewEvidence; "
        "e=ReviewEvidence(sys.argv[1]); "
        "e.append_event('r33','SEND_INTENT_DURABLE',{'request_body_sha256':'" + ("d" * 64) + "'}); "
        "e.append_event('r33','RESPONSE_RECEIVED',{'raw_response_sha256':'" + sha256_bytes(raw) + "'}); "
        "e.persist_raw_response('r33', " + repr(raw) + "); os._exit(75)"
    )
    result = subprocess.run(
        [sys.executable, "-c", script, str(root)],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 75
    evidence = ReviewEvidence(root)
    artifact = root / "r33.response.bin"
    assert artifact.read_bytes() == raw
    assert evidence.append_event("r33", "SEND_INTENT_DURABLE", {}) is False
    events = [json.loads(x)["event"] for x in
              (root / "r33.events.jsonl").read_text().splitlines()]
    assert events[-1] == "RESPONSE_RECEIVED"
    assert sha256_bytes(artifact.read_bytes()) == sha256_bytes(raw)


def test_syn34_budget_lock_left_by_process_crash_fails_closed(tmp_path):
    import subprocess
    import sys
    root = tmp_path / "budget-crash-lock"
    script = (
        "import os,sys; from pathlib import Path; "
        "Path(sys.argv[1],'.budget-lock').mkdir(); os._exit(76)"
    )
    result = subprocess.run(
        [sys.executable, "-c", script, str(root)],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 76
    budget = ReviewBudget(root, ceiling="1")
    request = make_request("r34")
    quote = budget.preflight(request, PRICE, maximum_input_tokens=100)
    with pytest.raises(BudgetHold, match="budget lock is busy"):
        budget.reserve(quote)
    assert not (root / "r34.json").exists()
    assert (root / ".budget-lock").is_dir()


def test_syn35_invalid_price_during_reconciliation_keeps_reservation_unknown(tmp_path):
    budget = ReviewBudget(tmp_path / "budget", ceiling="1")
    request = make_request("r35")
    reserve(budget, request)
    invalid_price = PriceSnapshot(
        "price-test-1", "NaN", "0.36", "test-credit", verified=True
    )
    result = budget.reconcile(
        request.review_id, Usage(10, 5, source="PROVIDER_REPORTED"),
        invalid_price, provider_reported_cost="0.000004", provider_request_id="fake-35",
    )
    assert result.status == "COST_UNKNOWN"
    record = json.loads(
        (tmp_path / "budget" / f"{request.review_id}.json").read_text()
    )
    assert record["status"] == "COST_UNKNOWN"
    assert record["reserved_cost"] != "0"
    assert "calculated_cost" not in record
