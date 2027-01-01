"""Synthetic-only historical-freeze reconciliation and real artifact recovery gate.

This script has no live mode. The original freeze is enforced in a detached
historical checkout. The only allowed archive-source delta is the prior
duplicate-run containment condition; no fixture, scorer or native pin changes.
"""
import argparse
import email.utils
import importlib.util
import json
import os
import time
from datetime import datetime, timezone
import urllib.error
from pathlib import Path

from research.mg02 import mg022_durable as d

HISTORICAL = "336f5e6250ce12717d020871d7ed5f7e6133bee1"
COHORT = ".github/workflows/ario-mg022-durable-cohort.yml"
GUARD = b" && github.event.pull_request.head.sha == '" + HISTORICAL.encode() + b"'"
CANDIDATE_COHORT_SHA = "b9494dd83c2574c068a3bcb0ee27c64690886029e2bd0022f0a92041aa876c71"


def context():
    ctx = {"mode": "synthetic", "run_id": os.environ["GITHUB_RUN_ID"],
           "revision": os.environ["REVISION"]}
    d.check_mode(ctx)
    assert d.AUTHORIZATION is None
    assert os.environ["GITHUB_RUN_ATTEMPT"] == "1"
    return ctx


def freeze(candidate):
    historical = d.m.REPO
    d.verify_driver_freeze()
    d.g.frozen()
    rel = d.g.ROOT.relative_to(historical)
    old = d.read(d.g.ROOT / "MG022_DURABLE_FREEZE.json")
    assert (candidate / rel / "MG022_DURABLE_FREEZE.json").read_bytes() == (d.g.ROOT / "MG022_DURABLE_FREEZE.json").read_bytes()
    for path, digest in old["source_sha256"].items():
        original = (historical / path).read_bytes()
        current = (candidate / path).read_bytes()
        assert d.sha(original) == digest, path
        if path == COHORT:
            assert d.sha(current) == CANDIDATE_COHORT_SHA
            assert current.count(GUARD) == 1 and current.replace(GUARD, b"", 1) == original
        else:
            assert d.sha(current) == digest, path
    # Check the candidate's frozen manifest, sealed wire archive and fixtures
    # as well as the historical copy; check candidate R3 implementation pins.
    d.g.frozen(candidate / rel)
    # Bind the R3 pin list to the same original bytes rather than trusting a replacement.
    assert (candidate / rel / "R3_HASHES.json").read_bytes() == (d.g.ROOT / "R3_HASHES.json").read_bytes()
    pins = d.read(d.g.ROOT / "R3_HASHES.json")
    for path, digest in pins.items():
        if path.startswith("implementation/"):
            assert d.sha((candidate / path).read_bytes()) == digest, path
    print("HISTORICAL_FREEZE_VERIFIED; CANDIDATE_GUARD_ONLY_DELTA_VERIFIED", flush=True)


def blocked(fn, errors, expected):
    try:
        fn()
    except errors as exc:
        assert expected in str(exc), str(exc)
    else:
        raise AssertionError("unexpected replay/advance success")


def _retry_after_seconds(value):
    """Parse Retry-After delta-seconds or HTTP-date; cap one wait at 60s."""
    if not value:
        return None
    try:
        seconds = float(value.strip())
    except (AttributeError, TypeError, ValueError):
        try:
            when = email.utils.parsedate_to_datetime(value)
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            seconds = (when - datetime.now(timezone.utc)).total_seconds()
        except (TypeError, ValueError, OverflowError):
            return None
    if seconds < 0:
        return 0
    return min(seconds, 60)


def readback(ctx, index, kind, aid, digest, token, listing=None):
    """Bounded retries of idempotent remote GET only, never of dispatch."""
    for delay in (1, 2, 4, 8, 16, None):
        try:
            return d.remote(ctx, index, kind, aid, digest, token, listing)
        except urllib.error.HTTPError as exc:
            if delay is None or exc.code not in (404, 408, 429, 500, 502, 503, 504):
                raise
            retry_after = _retry_after_seconds(exc.headers.get("Retry-After") if exc.headers else None)
            wait = retry_after if retry_after is not None else delay
            print("REMOTE_GET_RETRY", index, kind, exc.code, wait, flush=True)
            time.sleep(wait)


def read_remote(ctx, rows, index, kind):
    matches = [x for x in rows if x["name"] == d.name(ctx, index, kind)]
    assert len(matches) == 1, (index, kind, len(matches))
    a = matches[0]
    return readback(ctx, index, kind, a["id"], a["digest"], os.environ["GH_TOKEN"], a)


def trap(_):
    raise AssertionError("PROVIDER MUST NOT BE CALLED IN RECOVERY")


def check_block(root):
    ctx = context()
    for i in range(10):
        cr = d.read(root / "sent" / f"{i}.json")["remote_claim"]
        raw = (root / "claims" / f"{i}.zip").read_bytes()
        blocked(lambda: d.claim(root, i), ValueError, "duplicate/unknown completion")
        blocked(lambda: d.send(root, i, raw, cr, transport=trap), FileExistsError, "File exists")
    print("TEN_SAME_RUNNER_DUPLICATE_CLAIMS_AND_SENDS_REJECTED", flush=True)


def check_unknown(root, aid, digest):
    ctx = context()
    raw, receipt = readback(ctx, 10, "claim", aid, digest, os.environ["GH_TOKEN"])
    assert raw == (root / "claims/10.zip").read_bytes()
    _, cell, *_ = d.cell_data(root, 10)
    d.validate_claim(raw, d.metadata(ctx, 10, cell))
    assert not (root / "sent/10.json").exists()
    blocked(lambda: d.claim(root, 10), FileExistsError, "File exists")
    blocked(lambda: d.claim(root, 11), FileNotFoundError, "acks/10.json")
    print("CLAIM_10_REMOTE_VERIFIED; DUPLICATE_AND_NEXT_CLAIM_REJECTED", flush=True)


def load_aggregate(candidate):
    path = candidate / "implementation/research/mg02/mg022_partial_aggregate.py"
    spec = importlib.util.spec_from_file_location("partial_candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def recover_prefix(ctx, rows, root, result):
    """Reconstruct durable receipts, not provider calls, from a verified prefix."""
    d.init(root, ctx, 0)
    receipts = []
    for i in range(10):
        if result["cells"][i]["host"] in ("UNKNOWN_COMPLETION", "UNSTARTED_OR_UNKNOWN", "INVALID_REMOTE_EVIDENCE", "MISSING", "MISSING_HOST", "UNBOUND_OR_INVALID"):
            break
        claim, cr = read_remote(ctx, rows, i, "claim")
        packed, rr = read_remote(ctx, rows, i, "result")
        _, cell, *_ = d.cell_data(root, i)
        pub = d.s.strict(d.open_bundle(packed, d.metadata(ctx, i, cell))["publication.json"].decode())
        if not pub["terminal"]:
            break
        d.recover(root, i, claim, cr, packed, rr)
        assert (root / "acks" / f"{i}.json").is_file()
        assert not (root / "stage" / str(i)).exists()
        blocked(lambda: d.claim(root, i), ValueError, "duplicate/unknown completion")
        receipts.append({"index": i, "claim": cr, "result": rr})
    assert not list((root / "stage").iterdir())
    return receipts


def aggregate(candidate, root, out):
    ctx = context()
    token = os.environ["GH_TOKEN"]
    module = load_aggregate(candidate)
    rows = d.list_run(ctx, token)
    result = module.collect(ctx, token, read_remote=readback, rows=rows)
    # Preserve the earlier genuine infrastructure failure as a separate run.
    prior = {"mode": "synthetic", "run_id": "53194749325",
             "revision": "dd944a40b24355d9340d36864de6e044225f3120"}
    prior_report = {"context": prior}
    try:
        old_rows = d.list_run(prior, token)
        old = module.collect(prior, token, read_remote=readback, rows=old_rows)
        prior_receipts = recover_prefix(prior, old_rows, root / "prior-recovered", old)
        prior_report.update(result=old, verified_receipts=prior_receipts, fresh_recovered=len(prior_receipts))
        assert old["received"] == len(prior_receipts) == 8
        assert old["host_counts"].get("UNKNOWN_COMPLETION") == 1
        assert old["host_counts"].get("UNSTARTED_OR_UNKNOWN") == 231
        assert not old["invalid_remote"]
        prior_report["status"] = "PASS_ACTUAL_404_RECOVERY"
    except Exception as exc:
        prior_report.update(status="NOT_VERIFIED", error=type(exc).__name__ + ": " + str(exc))
    report = {"status": "NOT_VERIFIED", "context": ctx,
              "historical_driver": HISTORICAL, "candidate_workflow_sha256": CANDIDATE_COHORT_SHA,
              "cells": result, "earlier_404_run": prior_report, "fresh_provider_calls": 0}
    try:
        receipts = recover_prefix(ctx, rows, root / "recovered", result)
        report.update(verified_receipts=receipts, fresh_recovered=len(receipts))
        # Check actual failure and skipped successor rather than assuming any
        # failed job is the intended injected control.
        jobs = d.api(f"/actions/runs/{ctx['run_id']}/jobs?per_page=100", token)["jobs"]
        by_name = {j["name"]: j for j in jobs}
        failed = by_name["synthetic_failure"]
        steps = {s["name"]: s["conclusion"] for s in failed["steps"]}
        report["intentional_failure_steps"] = steps
        assert by_name["synthetic_block_0"]["conclusion"] == "success"
        assert failed["conclusion"] == "failure"
        assert by_name["synthetic_successor"]["conclusion"] == "skipped"
        assert steps["Verify unknown claim and reject advance"] == "success"
        assert steps["Inject deliberate failure after verified claim"] == "failure"
        expected = {d.name(ctx, i, k) for i in range(10) for k in ("claim", "result")}
        expected |= {d.name(ctx, 9, "block"), d.name(ctx, 10, "claim")}
        prefix = f"mg022-synthetic-{ctx['run_id']}-"
        actual = [x["name"] for x in rows if x["name"].startswith(prefix)]
        assert len(actual) == len(expected) and set(actual) == expected, actual
        seal, sr = read_remote(ctx, rows, 9, "block")
        d.init(root / "unknown", ctx, 1)
        d.predecessor(root / "unknown", seal, sr)
        claim, cr = read_remote(ctx, rows, 10, "claim")
        _, cell, *_ = d.cell_data(root / "unknown", 10)
        d.validate_claim(claim, d.metadata(ctx, 10, cell))
        assert d.claim(root / "unknown", 10) != claim
        blocked(lambda: d.send(root / "unknown", 10, claim, cr, transport=trap),
                ValueError, "remote claim mismatch")
        assert not (root / "unknown/sent/10.json").exists()
        assert not list((root / "unknown/stage").iterdir())
        assert result["mode"] == "synthetic" and result["generation_calls"] == 0
        assert result["scheduled"] == 240 and result["received"] == len(receipts) == 10
        assert not result["invalid_remote"]
        assert [x["index"] for x in result["cells"]] == list(range(240))
        assert sum(result["host_counts"].values()) == 240
        assert result["host_counts"]["UNKNOWN_COMPLETION"] == 1
        assert result["host_counts"]["UNSTARTED_OR_UNKNOWN"] == 229
        assert result["cells"][10]["host"] == "UNKNOWN_COMPLETION"
        assert all(x["host"] == "UNSTARTED_OR_UNKNOWN" for x in result["cells"][11:])
        assert result["cells"][0]["host"] == "STOPPED_BY_AGENT_OUTPUT"
        assert sum(result["scores"]["primary"].values()) == 192
        assert result["scores"]["recognition"]["scheduled"] == 48
        assert prior_report["status"] == "PASS_ACTUAL_404_RECOVERY"
        report.update(status="PASS_SYNTHETIC_RECOVERY", verified_seal=sr,
                      verified_unknown_claim=cr, artifact_count=len(actual))
    except Exception as exc:
        report["gate_error"] = type(exc).__name__ + ": " + str(exc)
    out.mkdir()
    d.a.persist(out / "bundle.zip", d.bundle({"report.json": d.rawjson(report)}, ctx))
    print("PARTIAL_REMOTE_RECOVERY", report["status"], result["host_counts"],
          "earlier", prior_report["status"], "zero generation", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["freeze", "block", "unknown", "aggregate", "verify-report", "send", "ack", "verify-seal", "predecessor", "gate"])
    p.add_argument("--candidate", type=Path, required=True)
    p.add_argument("--root", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--index", type=int)
    p.add_argument("--id")
    p.add_argument("--digest")
    args = p.parse_args()
    ctx = context()
    if args.command == "freeze":
        freeze(args.candidate)
    elif args.command == "block":
        check_block(args.root)
    elif args.command == "unknown":
        check_unknown(args.root, args.id, args.digest)
    elif args.command == "aggregate":
        aggregate(args.candidate, args.root, args.out)
    elif args.command in ("send", "ack"):
        assert d.read(args.root / "context.json")["mode"] == "synthetic"
        raw, receipt = readback(ctx, args.index, "claim" if args.command == "send" else "result",
                                args.id, args.digest, os.environ["GH_TOKEN"])
        if args.command == "send":
            # The only dispatch, strictly after a verified GET. No retries here.
            d.a.persist(args.out, d.send(args.root, args.index, raw, receipt))
        else:
            d.ack(args.root, args.index, raw, receipt)
    elif args.command in ("verify-seal", "predecessor"):
        block = d.read(args.root / "context.json")["block"]
        end = block * 10 + 9 if args.command == "verify-seal" else block * 10 - 1
        raw, receipt = readback(ctx, end, "block", args.id, args.digest, os.environ["GH_TOKEN"])
        if args.command == "verify-seal":
            assert raw == args.out.read_bytes() == d.seal(args.root)
        else:
            d.predecessor(args.root, raw, receipt)
    elif args.command == "gate":
        report = json.loads(d.open_bundle((args.out / "bundle.zip").read_bytes(), ctx)["report.json"])
        assert report["status"] == "PASS_SYNTHETIC_RECOVERY", report.get("gate_error")
    else:
        raw, receipt = readback(ctx, 239, "partial-report", args.id, args.digest, os.environ["GH_TOKEN"])
        assert raw == (args.out / "bundle.zip").read_bytes()
        report = json.loads(d.open_bundle(raw, ctx)["report.json"])
        assert report["status"] in {"PASS_SYNTHETIC_RECOVERY", "NOT_VERIFIED"}
        print("REMOTE_PARTIAL_REPORT_VERIFIED", report["status"], receipt, flush=True)


if __name__ == "__main__":
    main()
