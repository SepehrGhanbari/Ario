import json
import re
from pathlib import Path

import pytest

from research.commons.historian import FIXTURE, PIN, SCOPE, project, sha256, transmit


def test_exchange_reconstructs_conflict_revision_and_source_history_read_only():
    original = FIXTURE.read_bytes()
    rows = list(transmit(FIXTURE))
    result = project(FIXTURE, PIN, reversed(rows))
    assert result == project(FIXTURE, PIN, rows)
    records = result["records"]
    assert {r["agent"] for r in records} == {"A", "B", "C"}
    assert records[0]["source"] == records[1]["source"]
    assert records[1]["parents"] == ["M1"]
    assert [r["kind"] for r in records[2:5]] == ["counterevidence", "critique", "revision"]
    assert records[4]["parents"] == ["M1", "M4"]
    assert records[8]["kind"] == "question"
    assert records[0]["interpreted"] is None
    assert records[0]["occurred"] < records[0]["observed"] < records[0]["recorded"]
    assert records[4]["content_change"] == "CHANGED_BYTES"
    assert [r["source_observation"]["status"] for r in records[5:8]] == ["GONE_410", "DENIED_403", "AVAILABLE"]
    assert records[7]["returned"] and records[7]["content_change"] == "SAME_BYTES"
    assert records[9]["source_observation"] == {"status": "WITHHELD", "sha256": None}
    assert result["independent_support"] == "NOT_ESTABLISHED"
    assert result["truth"] == result["historical_completeness"] == "UNKNOWN"
    assert FIXTURE.read_bytes() == original


def test_delivery_error_rates_and_replay():
    rows = list(transmit(FIXTURE))
    number, raw = rows[0]
    invalid = [(number, raw[:-1]), (2, raw), (99, raw), (number, raw.replace(b"nine", b"five"))]
    rejected = project(FIXTURE, PIN, invalid)
    assert len(invalid) == 4 and rejected["rejected"] == ["UNBOUND_BYTES"] * 4
    assert rejected["records"] == []
    valid = project(FIXTURE, PIN, rows + rows)
    assert len(rows) == len(valid["records"]) == 10
    assert valid["rejected"] == valid["missing_lines"] == []
    assert valid["replays"] == list(range(1, 11))
    assert project(FIXTURE, PIN, rows, scope="OTHER")["rejected"] == ["INVALID_RECORD"] * 10


def test_partial_delivery_keeps_remaining_witness_and_gap():
    rows = list(transmit(FIXTURE))
    partial = project(FIXTURE, PIN, rows[1:])
    assert partial["missing_lines"] == [1]
    relay = partial["records"][0]
    assert relay["id"] == "M2" and relay["unresolved_parents"] == ["M1"]
    assert project(FIXTURE, PIN, rows)["records"][1]["unresolved_parents"] == []


def test_consistently_replaced_archive_and_reference_remain_indistinguishable(tmp_path):
    altered = tmp_path / "synthetic.jsonl"
    altered.write_bytes(FIXTURE.read_bytes().replace(b"stopped at nine", b"stopped at five"))
    with pytest.raises(ValueError, match="retained pin"):
        project(altered, PIN, transmit(altered))
    view = project(altered, sha256(altered.read_bytes()), transmit(altered))
    assert "at five" in view["records"][0]["text"]["en"]
    assert view["truth"] == "UNKNOWN"


def test_demo_contains_exact_full_and_partial_recipient_views():
    page = Path(__file__).resolve().parents[2] / "docs/ario-explainer-demo-2026-11-08/index.html"
    embedded = re.search(r'<script type="application/json" id="commons-data">(.*?)</script>', page.read_text(encoding="utf8"))
    assert json.loads(embedded[1]) == [project(FIXTURE, PIN, (p for p in transmit(FIXTURE) if p[0] != omit))
                                      for omit in (0, 1)]
