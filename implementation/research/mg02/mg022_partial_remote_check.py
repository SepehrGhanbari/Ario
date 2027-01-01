"""Synthetic-only historical-freeze reconciliation and real artifact recovery gate.

This script has no live mode. The original freeze is enforced in a detached
historical checkout. The only allowed archive-source delta is the prior
duplicate-run containment condition; no fixture, scorer or native pin changes.
"""
import argparse
import importlib.util
import json
import os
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


def read_remote(ctx, rows, index, kind):
    matches = [x for x in rows if x["name"] == d.name(ctx, index, kind)]
    assert len(matches) == 1, (index, kind, len(matches))
    a = matches[0]
    return d.remote(ctx, index, kind, a["id"], a["digest"], os.environ["GH_TOKEN"], a)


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
    raw, receipt = d.remote(ctx, 10, "claim", aid, digest, os.environ["GH_TOKEN"])
    assert raw == (root / "claims/10.zip").read_bytes()
    _, cell, *_ = d.cell_data(root, 10)
    d.validate_claim(raw, d.metadata(ctx, 10, cell))
    assert not (root / "sent/10.json").exists()
    blocked(lambda: d.claim(root, 10), FileExistsError, "File exists")
    blocked(lambda: d.claim(root, 11), FileNotFoundError, "acks/10.json")
    print("CLAIM_10_REMOTE_VERIFIED; DUPLICATE_AND_NEXT_CLAIM_REJECTED", flush=True)


def aggregate(candidate, root, out):
    ctx = context()
    token = os.environ["GH_TOKEN"]
    rows = d.list_run(ctx, token)
    # Establish the actual failure was the deliberate injected step.
    jobs = d.api(f"/actions/runs/{ctx['run_id']}/jobs?per_page=100", token)["jobs"]
    failed = [j for j in jobs if j["name"] == "synthetic_failure"]
    assert len(failed) == 1 and failed[0]["conclusion"] == "failure", failed
    steps = {s["name"]: s["conclusion"] for s in failed[0]["steps"]}
    assert steps["Verify unknown claim and reject advance"] == "success", steps
    assert steps["Inject deliberate failure after verified claim"] == "failure", steps
    expected = {d.name(ctx, i, k) for i in range(10) for k in ("claim", "result")}
    expected |= {d.name(ctx, 9, "block"), d.name(ctx, 10, "claim")}
    prefix = f"mg022-synthetic-{ctx['run_id']}-"
    actual = [x["name"] for x in rows if x["name"].startswith(prefix)]
    assert len(actual) == len(expected) and set(actual) == expected, actual
    # Recover all ten terminal cells on a completely fresh runner using only
    # the published claim and result archives. Never call the provider.
    d.init(root / "recovered", ctx, 0)
    recovered = root / "recovered"
    receipts = []
    for i in range(10):
        claim, cr = read_remote(ctx, rows, i, "claim")
        result, rr = read_remote(ctx, rows, i, "result")
        d.recover(recovered, i, claim, cr, result, rr)
        assert (recovered / "acks" / f"{i}.json").is_file()
        assert not (recovered / "stage" / str(i)).exists()
        blocked(lambda: d.claim(recovered, i), ValueError, "duplicate/unknown completion")
        receipts.append({"index": i, "claim": cr, "result": rr})
    assert not list((recovered / "stage").iterdir())
    seal, sr = read_remote(ctx, rows, 9, "block")
    d.init(root / "unknown", ctx, 1)
    d.predecessor(root / "unknown", seal, sr)
    claim, cr = read_remote(ctx, rows, 10, "claim")
    _, cell, *_ = d.cell_data(root / "unknown", 10)
    d.validate_claim(claim, d.metadata(ctx, 10, cell))
    # A new local nonce does not match the previously published claim. Even
    # with a matching artifact identity, replay is rejected before transport.
    assert d.claim(root / "unknown", 10) != claim
    blocked(lambda: d.send(root / "unknown", 10, claim, cr, transport=trap),
            ValueError, "remote claim mismatch")
    assert not (root / "unknown/sent/10.json").exists()
    assert not list((root / "unknown/stage").iterdir())
    # Import only the additive candidate wrapper, not a modified historical driver.
    path = candidate / "implementation/research/mg02/mg022_partial_aggregate.py"
    spec = importlib.util.spec_from_file_location("partial_candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.collect(ctx, token)
    assert result["mode"] == "synthetic" and result["generation_calls"] == 0
    assert result["scheduled"] == 240 and result["received"] == 10
    assert not result["invalid_remote"]
    assert [x["index"] for x in result["cells"]] == list(range(240))
    assert sum(result["host_counts"].values()) == 240
    assert result["host_counts"]["UNKNOWN_COMPLETION"] == 1
    assert result["host_counts"]["UNSTARTED_OR_UNKNOWN"] == 229
    assert result["cells"][10]["host"] == "UNKNOWN_COMPLETION"
    assert all(x["host"] == "UNSTARTED_OR_UNKNOWN" for x in result["cells"][11:])
    assert all(x["host"] not in ("MISSING", "MISSING_HOST", "UNBOUND_OR_INVALID", "UNKNOWN_COMPLETION", "UNSTARTED_OR_UNKNOWN") for x in result["cells"][:10])
    assert result["cells"][0]["host"] == "STOPPED_BY_AGENT_OUTPUT"
    assert sum(result["scores"]["primary"].values()) == 192
    assert result["scores"]["recognition"]["scheduled"] == 48
    report = {"status": "PASS_SYNTHETIC_RECOVERY", "context": ctx,
              "historical_driver": HISTORICAL, "candidate_workflow_sha256": CANDIDATE_COHORT_SHA,
              "cells": result, "verified_receipts": receipts, "verified_seal": sr,
              "verified_unknown_claim": cr, "fresh_recovered": 10, "fresh_provider_calls": 0,
              "intentional_failure_steps": steps, "artifact_count": len(actual)}
    out.mkdir()
    d.a.persist(out / "bundle.zip", d.bundle({"report.json": d.rawjson(report)}, ctx))
    print("PARTIAL_REMOTE_RECOVERY_PASS", result["host_counts"], "zero generation", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["freeze", "block", "unknown", "aggregate", "verify-report"])
    p.add_argument("--candidate", type=Path, required=True)
    p.add_argument("--root", type=Path)
    p.add_argument("--out", type=Path)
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
    else:
        raw, receipt = d.remote(ctx, 239, "partial-report", args.id, args.digest, os.environ["GH_TOKEN"])
        assert raw == (args.out / "bundle.zip").read_bytes()
        report = json.loads(d.open_bundle(raw, ctx)["report.json"])
        assert report["status"] == "PASS_SYNTHETIC_RECOVERY"
        print("REMOTE_PARTIAL_REPORT_VERIFIED", receipt, flush=True)


if __name__ == "__main__":
    main()
