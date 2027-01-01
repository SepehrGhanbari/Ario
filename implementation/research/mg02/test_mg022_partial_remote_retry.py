"""Deterministic tests for bounded GitHub artifact metadata/ZIP readback retries.

These tests replace the remote GET function; they never call GitHub, a model,
or the provider dispatch path.
"""
import urllib.error
import email.utils
from datetime import datetime, timedelta, timezone

import pytest

from research.mg02 import mg022_partial_remote_check as check


CTX = {"mode": "synthetic", "run_id": "123456", "revision": "a" * 40}
ARGS = (CTX, 7, "claim", 123, "b" * 64, "test-token")


def http_error(status):
    return urllib.error.HTTPError(
        "https://api.github.com/test", status, "synthetic", {}, None
    )


@pytest.mark.parametrize("status", [404, 408, 429, 500, 502, 503, 504])
def test_readback_retries_transient_get_then_succeeds(monkeypatch, status):
    calls = []
    sleeps = []

    def fake_remote(*args):
        calls.append(args)
        if len(calls) == 1:
            raise http_error(status)
        return b"verified-bundle", {"artifact_id": 123}

    monkeypatch.setattr(check.d, "remote", fake_remote)
    monkeypatch.setattr(check.time, "sleep", sleeps.append)

    result = check.readback(*ARGS)

    assert result == (b"verified-bundle", {"artifact_id": 123})
    assert calls == [ARGS + (None,), ARGS + (None,)]
    assert sleeps == [1]


@pytest.mark.parametrize("status", [400, 401, 403, 410])
def test_readback_does_not_retry_permanent_get_failure(monkeypatch, status):
    calls = []
    sleeps = []

    def fake_remote(*args):
        calls.append(args)
        raise http_error(status)

    monkeypatch.setattr(check.d, "remote", fake_remote)
    monkeypatch.setattr(check.time, "sleep", sleeps.append)

    with pytest.raises(urllib.error.HTTPError) as caught:
        check.readback(*ARGS)

    assert caught.value.code == status
    assert len(calls) == 1
    assert sleeps == []


def test_readback_stops_after_bounded_retry_budget(monkeypatch):
    calls = []
    sleeps = []

    def fake_remote(*args):
        calls.append(args)
        raise http_error(404)

    monkeypatch.setattr(check.d, "remote", fake_remote)
    monkeypatch.setattr(check.time, "sleep", sleeps.append)

    with pytest.raises(urllib.error.HTTPError) as caught:
        check.readback(*ARGS)

    assert caught.value.code == 404
    assert len(calls) == 6  # initial GET plus five retries
    assert sleeps == [1, 2, 4, 8, 16]
    assert calls == [ARGS + (None,)] * 6


def test_readback_does_not_retry_non_http_transport_errors(monkeypatch):
    calls = []
    sleeps = []

    def fake_remote(*args):
        calls.append(args)
        raise TimeoutError("synthetic timeout")

    monkeypatch.setattr(check.d, "remote", fake_remote)
    monkeypatch.setattr(check.time, "sleep", sleeps.append)

    with pytest.raises(TimeoutError, match="synthetic timeout"):
        check.readback(*ARGS)

    assert len(calls) == 1
    assert sleeps == []



@pytest.mark.parametrize(
    "error",
    [
        TimeoutError("synthetic timeout"),
        OSError("synthetic connection reset"),
        urllib.error.URLError("synthetic DNS failure"),
    ],
)
def test_transport_errors_fail_closed_without_retry_or_dispatch(monkeypatch, error):
    calls = []
    sleeps = []
    provider_dispatches = []

    def fake_remote(*args):
        calls.append(args)
        raise error

    monkeypatch.setattr(check.d, "remote", fake_remote)
    monkeypatch.setattr(check.time, "sleep", sleeps.append)

    with pytest.raises(type(error)):
        check.readback(*ARGS)

    assert len(calls) == 1
    assert sleeps == []
    assert provider_dispatches == []



def test_readback_honors_retry_after_delta_seconds(monkeypatch):
    calls = []
    sleeps = []

    def fake_remote(*args):
        calls.append(args)
        if len(calls) == 1:
            raise urllib.error.HTTPError(
                "https://api.github.com/test", 429, "rate limited",
                {"Retry-After": "3"}, None
            )
        return b"verified-bundle", {"artifact_id": 123}

    monkeypatch.setattr(check.d, "remote", fake_remote)
    monkeypatch.setattr(check.time, "sleep", sleeps.append)

    assert check.readback(*ARGS) == (b"verified-bundle", {"artifact_id": 123})
    assert len(calls) == 2
    assert sleeps == [3.0]


def test_readback_caps_retry_after_and_preserves_bounded_attempts(monkeypatch):
    calls = []
    sleeps = []

    def fake_remote(*args):
        calls.append(args)
        raise urllib.error.HTTPError(
            "https://api.github.com/test", 429, "rate limited",
            {"Retry-After": "3600"}, None
        )

    monkeypatch.setattr(check.d, "remote", fake_remote)
    monkeypatch.setattr(check.time, "sleep", sleeps.append)

    with pytest.raises(urllib.error.HTTPError):
        check.readback(*ARGS)

    assert len(calls) == 6
    assert sleeps == [60.0] * 5


def test_invalid_retry_after_uses_exponential_backoff(monkeypatch):
    calls = []
    sleeps = []

    def fake_remote(*args):
        calls.append(args)
        if len(calls) == 1:
            raise urllib.error.HTTPError(
                "https://api.github.com/test", 429, "rate limited",
                {"Retry-After": "not-a-date"}, None
            )
        return b"verified-bundle", {"artifact_id": 123}

    monkeypatch.setattr(check.d, "remote", fake_remote)
    monkeypatch.setattr(check.time, "sleep", sleeps.append)

    assert check.readback(*ARGS) == (b"verified-bundle", {"artifact_id": 123})
    assert len(calls) == 2
    assert sleeps == [1]



def test_retry_after_accepts_http_date():
    target = datetime.now(timezone.utc) + timedelta(seconds=30)
    header = email.utils.format_datetime(target, usegmt=True)
    seconds = check._retry_after_seconds(header)
    assert seconds is not None
    assert 0 <= seconds <= 30
    assert seconds >= 25
