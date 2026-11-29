"""Research-only causal consultation using the existing Issue 208 public API.

No private scorer, oracle, native execution or automatic experiment. Evidence
is explicitly synthetic exact-population input, never inferred from raw logs.
"""
from __future__ import annotations

from dataclasses import asdict
from fractions import Fraction
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from research import ario_mci_archive_v01 as archive
from research.ario_mci_archive_v02 import decode

ENGINE_COMMIT = "4f9a10deac4ef101ad51408df3fa7cc98bd6ed36"
ENGINE_SCHEMA = "ARIO_208_BLIND_V1"
SCHEMA = "ARIO-MCI/CAUSAL-CONSULTATION/1"
METHODS = ("bounds_only", "integrated")
MAX_WIRE = 32768


def _rational(value):
    if type(value) is not str or len(value) > 64:
        raise ValueError("invalid rational")
    number = Fraction(value)
    if str(number) != value:
        raise ValueError("noncanonical rational")
    return number


def _exact_fields(value, keys):
    if type(value) is not dict or set(value) != set(keys):
        raise ValueError("unexpected causal fields")


def _read_fixture(store, snapshot, ref, kind):
    raw = store.read_original(snapshot, ref)
    if len(raw) > MAX_WIRE:
        raise ValueError("causal source record too large")
    row = decode(raw)
    _exact_fields(row, ("schema", "kind", "domain", "evidence_type", "payload"))
    if (row["schema"] != "ARIO-MCI/CAUSAL-FIXTURE/1" or row["kind"] != kind
            or row["domain"] != "SYNTHETIC_BINARY_XY"
            or row["evidence_type"] != "DECLARED_EXACT_POPULATION_LAW"):
        raise ValueError("unsupported evidence; ordinary historical logs are not population laws")
    return row["payload"]


def _validate_case(case):
    _exact_fields(case, ("schema", "case_id", "observed", "cost_budget", "harm_budget", "commitment"))
    if (case["schema"] != ENGINE_SCHEMA or type(case["case_id"]) is not str
            or not 1 <= len(case["case_id"]) <= 100 or not archive._digest(case["commitment"])):
        raise ValueError("invalid public case")
    _exact_fields(case["observed"], ("00", "01", "10", "11"))
    cells = {k: _rational(v) for k,v in case["observed"].items()}
    if min(cells.values()) < 0 or sum(cells.values()) != 1 or not 0 < cells["00"]+cells["01"] < 1:
        raise ValueError("invalid population law")
    if (not 0 <= _rational(case["cost_budget"]) <= Fraction(3,32)
            or type(case["harm_budget"]) is not int or not 0 <= case["harm_budget"] <= 2):
        raise ValueError("invalid budget")


def _validate_measurement(row, case_sha):
    _exact_fields(row, ("case_digest", "query", "p_y1"))
    if row["case_digest"] != case_sha or row["query"] not in ("x0", "x1"):
        raise ValueError("measurement case mismatch")
    if not 0 <= _rational(row["p_y1"]) <= 1:
        raise ValueError("invalid interventional law")
    return {k: row[k] for k in ("query", "p_y1")}


def request(store, snapshot, case_ref, measurement_refs=(), *, method="bounds_only"):
    """Fresh exact reads from a nominated snapshot; no summary or index input."""
    if method not in METHODS or type(measurement_refs) is not tuple or len(measurement_refs) > 2:
        raise ValueError("unsupported method or transcript size")
    refs = (case_ref,) + measurement_refs
    if len(set(refs)) != len(refs):
        raise ValueError("duplicate source reference")
    case = _read_fixture(store, snapshot, case_ref, "PUBLIC_CASE")
    _validate_case(case)
    case_sha = archive.sha(archive.canonical(case))
    transcript = [_validate_measurement(_read_fixture(store, snapshot, ref, "MEASUREMENT"), case_sha)
                  for ref in measurement_refs]
    if len({x["query"] for x in transcript}) != len(transcript):
        raise ValueError("repeated exact query")
    value = {"schema": SCHEMA, "engine_commit": ENGINE_COMMIT,
             "source_id": snapshot.source_id, "head": snapshot.head,
             "refs": [asdict(ref) for ref in refs], "case": case,
             "method": method, "transcript": transcript}
    if len(archive.canonical(value)) > MAX_WIRE:
        raise ValueError("causal request too large")
    return value


class PinnedPublicEngine:
    """Separate trusted clean checkout of exact research commit; public CLI only.

    Not a security sandbox for hostile Python. The caller supplies the checkout;
    no downloads, network or private keys. Source worktree verified before call.
    """
    def __init__(self, checkout):
        self.root = Path(checkout).resolve()
        def git(*args):
            return subprocess.check_output(["git", "-C", str(self.root), *args],
                                           timeout=30).decode("utf-8").strip()
        if git("rev-parse", "--show-toplevel").replace("\\", "/").lower() != str(self.root).replace("\\", "/").lower():
            raise ValueError("engine path is not checkout root")
        if git("rev-parse", "HEAD") != ENGINE_COMMIT or git("status", "--porcelain", "--untracked-files=all"):
            raise ValueError("engine checkout does not match clean pin")
        self.cli = self.root / "research" / "issue208-finite-scm-v0.9" / "cli.py"
        if not self.cli.is_file():
            raise ValueError("pinned public CLI missing")

    def __call__(self, case, method, transcript):
        # Check again to detect cooperative worktree changes between calls.
        self.__init__(self.root)
        with tempfile.TemporaryDirectory(prefix="ario-mci-") as name:
            directory = Path(name)
            c, t = directory / "case.json", directory / "transcript.json"
            c.write_bytes(archive.canonical(case))
            t.write_bytes(archive.canonical(transcript))
            proc = subprocess.run([sys.executable, "-I", "-B", "-c",
                "import runpy,sys; p=sys.argv[1]; sys.argv=sys.argv[1:]; "
                "sys.path.insert(0,str(__import__('pathlib').Path(p).parent)); "
                "runpy.run_path(p,run_name='__main__')",
                str(self.cli), "step", str(c), method, str(t)],
                cwd=directory, capture_output=True, timeout=120, check=True)
            if len(proc.stdout) > MAX_WIRE:
                raise ValueError("engine response too large")
            return decode(proc.stdout)


def _validate_receipt(req, receipt):
    _exact_fields(receipt, ("record", "sha256"))
    row = receipt["record"]
    if type(row) is not dict or archive.sha(archive.canonical(row)) != receipt["sha256"]:
        raise ValueError("engine receipt digest mismatch")
    common = {"schema", "case_digest", "method", "transcript", "cost", "harm",
              "bounds", "preference", "revision_trace", "action_authorized", "status"}
    _exact_fields(row, common | ({"query"} if row.get("status") == "QUERY" else set()))
    if (row["schema"] != ENGINE_SCHEMA or row["case_digest"] != archive.sha(archive.canonical(req["case"]))
            or row["method"] != req["method"] or row["transcript"] != req["transcript"]
            or row["action_authorized"] is not False
            or row["status"] not in ("QUERY", "TERMINAL")
            or row["preference"] not in ("ACT", "NO_ACT", "UNRESOLVED")):
        raise ValueError("engine receipt/request mismatch")
    costs = {"x0": Fraction(1,32), "x1": Fraction(1,16)}
    used = {x["query"] for x in req["transcript"]}
    cost = sum((costs[x] for x in used), Fraction(0))
    harm = len(used)
    if (_rational(row["cost"]) != cost or _rational(row["harm"]) != harm
            or cost > _rational(req["case"]["cost_budget"]) or harm > req["case"]["harm_budget"]):
        raise ValueError("engine budget mismatch")
    if row["status"] == "QUERY":
        q = row["query"]
        if (q not in costs or q in used or cost+costs[q] > _rational(req["case"]["cost_budget"])
                or harm+1 > req["case"]["harm_budget"]):
            raise ValueError("invalid proposed experiment")
    if type(row["bounds"]) is not list or len(row["bounds"]) != 2:
        raise ValueError("missing causal interval")
    lo,hi = map(_rational,row["bounds"])
    if not -1 <= lo <= hi <= 1:
        raise ValueError("invalid causal interval")
    threshold = Fraction(3,8)
    preference = "ACT" if lo > threshold else "NO_ACT" if hi < threshold else "UNRESOLVED"
    if preference != row["preference"]:
        raise ValueError("preference inconsistent with interval")
    return row


def consult(store, snapshot, case_ref, measurement_refs=(), *, engine,
            method="bounds_only"):
    req = request(store, snapshot, case_ref, measurement_refs, method=method)
    # An injected callable enables transport tests; only the pinned public
    # checkout path is used by the real-engine acceptance test.
    receipt = engine(req["case"], req["method"], req["transcript"])
    row = _validate_receipt(req, receipt)
    value = {"schema": SCHEMA, "request": req, "request_sha256": archive.sha(archive.canonical(req)),
             "engine_receipt": receipt, "domain": "SYNTHETIC_BINARY_XY",
             "engine_execution": "PINNED_PUBLIC_CLI" if type(engine) is PinnedPublicEngine else "INJECTED_TEST_TRANSPORT",
             "candidate_set_completeness": "UNVERIFIED", "claim_truth": "UNKNOWN",
             "action_authorized": False}
    if len(archive.canonical(value)) > MAX_WIRE:
        raise ValueError("consultation exceeds bound")
    return value


def planner_view(value):
    """Bounded typed advisory only: no arbitrary raw source text in model context."""
    _exact_fields(value, ("schema", "request", "request_sha256", "engine_receipt", "domain",
                         "engine_execution", "candidate_set_completeness", "claim_truth", "action_authorized"))
    req = value["request"]
    if (value["schema"] != SCHEMA or value["domain"] != "SYNTHETIC_BINARY_XY"
            or value["action_authorized"] is not False or value["claim_truth"] != "UNKNOWN"
            or value["candidate_set_completeness"] != "UNVERIFIED"
            or archive.sha(archive.canonical(req)) != value["request_sha256"]
            or req.get("engine_commit") != ENGINE_COMMIT or req.get("method") not in METHODS
            or value["engine_execution"] not in ("PINNED_PUBLIC_CLI", "INJECTED_TEST_TRANSPORT")):
        raise ValueError("invalid causal consultation")
    _exact_fields(req, ("schema", "engine_commit", "source_id", "head", "refs",
                        "case", "method", "transcript"))
    if (req["schema"] != SCHEMA or not archive._digest(req["head"])
            or type(req["source_id"]) is not str or not archive.SOURCE.fullmatch(req["source_id"])
            or type(req["refs"]) is not list or type(req["transcript"]) is not list
            or not 1 <= len(req["refs"]) <= 3
            or len(req["refs"]) != len(req["transcript"])+1
            or len(archive.canonical(value)) > MAX_WIRE):
        raise ValueError("invalid consultation request shape")
    _validate_case(req["case"])
    case_sha = archive.sha(archive.canonical(req["case"]))
    for item in req["transcript"]:
        _validate_measurement({**item, "case_digest": case_sha}, case_sha)
    if len({x["query"] for x in req["transcript"]}) != len(req["transcript"]):
        raise ValueError("repeated exact query")
    row = _validate_receipt(req, value["engine_receipt"])
    return {"consultation_sha256": archive.sha(archive.canonical(value)),
            "request_sha256": value["request_sha256"], "engine_commit": ENGINE_COMMIT,
            "snapshot_head": req["head"], "method": req["method"], "bounds": row["bounds"],
            "preference_within_declared_fixture": row["preference"],
            "status": row["status"], "proposed_synthetic_query": row.get("query"),
            "domain": "SYNTHETIC_BINARY_XY", "claim_truth": "UNKNOWN",
            "candidate_set_completeness": "UNVERIFIED", "action_authorized": False,
            "engine_execution": value["engine_execution"]}


def retain_consultation(report_store, report_snapshot, value):
    """Separate append-only research report stream, never original evidence."""
    planner_view(value)
    if report_store.source_id == value["request"]["source_id"]:
        raise ValueError("report stream must differ from original source")
    return report_store.append_batch(report_snapshot, archive.canonical(value) + b"\n")


def rebind_consultation(store, snapshot, value):
    """Reject stale/replaced/missing originals before optional Planner use.

    Verifies exact source binding, not authenticity of arbitrary engine output.
    A new snapshot requires a new consultation; no automatic carry-forward.
    """
    planner_view(value)
    old = value["request"]
    if old["head"] != snapshot.head or old["source_id"] != snapshot.source_id:
        raise ValueError("stale consultation snapshot")
    refs = tuple(archive.SourceRef(**r) for r in old["refs"])
    current = request(store, snapshot, refs[0], refs[1:], method=old["method"])
    if current != old:
        raise ValueError("consultation original binding mismatch")
    return value


def plan_with_consultation(store, snapshot, value, goal, workspace, **kwargs):
    """Explicit research entry point using native Planner, not another Planner."""
    from ario_planner import request_plan
    if "causal_consultation" in kwargs or "deliberate" in kwargs:
        raise ValueError("reserved consultation arguments")
    verified = rebind_consultation(store, snapshot, value)
    return request_plan(goal, workspace, deliberate=True,
                        causal_consultation=verified, **kwargs)
