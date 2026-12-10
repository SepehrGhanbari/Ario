"""Connect ARG-01 to actual execution observations without granting tool authority."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from candidate_dossier_builder import build_candidate_dossier
from ledger_observation_adapter import observe_ledger
from ledger_audit_bridge import verify_observation_manifest
from research import arg01_lineage_lab_v0_1 as lab


def inspect(ledger, tool, bindings):
    """Caller nominates exact role -> line/digest/fixture labels.

    A real ledger observation can resolve a locator, not authenticate the
    synthetic root labels or the truth of the event. No tool is invoked.
    """
    report = {"schema": "ARG01-OBSERVATION-ADAPTER-0.1", "status": "UNKNOWN",
              "authority": "NONE", "source_authentication": "UNKNOWN",
              "admission_decision": "NOT_EVALUATED", "roles": {}, "simulation": None}
    roles = lab._roles(tool)
    if roles is None or type(bindings) is not dict or not set(bindings) <= set(roles):
        return dict(report, reason="INVALID_BINDINGS")
    manifest = observe_ledger(ledger)
    if manifest["status"] != "OBSERVED":
        return dict(report, reason="LEDGER_UNAVAILABLE")
    report["ledger_sha256"] = manifest["sha256"]
    origins = {}
    for role in roles:
        item = bindings.get(role)
        origins[role] = None
        if (type(item) is not dict or set(item) != {"line", "record_sha256", "fixture_labels"}
                or type(item["line"]) is not int or type(item["record_sha256"]) is not str):
            report["roles"][role] = {"status": "MISSING_OR_INVALID_LOCATOR"}
            continue
        d = build_candidate_dossier(manifest, ledger, line=item["line"],
            claim_id="arg01-observation:"+role, claim_scope="The ledger records the nominated event",
            proposed_support_relation="Current observed bytes only; no external outcome or authority inferred")
        if d["status"] != "CANDIDATE" or d["observation_locator"]["record_sha256"] != item["record_sha256"]:
            report["roles"][role] = {"status": "UNRESOLVED_OR_MISMATCHED_LOCATOR"}
            continue
        labels = item["fixture_labels"]
        if (type(labels) is list and 0 < len(labels) <= 2 and all(type(x) is str for x in labels)
                and frozenset(labels) <= lab.ALLOWED_ORIGINS):
            origins[role] = frozenset(labels)
        report["roles"][role] = {"status":"OBSERVED_CANDIDATE", "candidate":d,
            "fixture_labels": sorted(origins[role]) if origins[role] else [],
            "label_origin":"CALLER_SUPPLIED_NOT_AUTHENTICATED"}
    if verify_observation_manifest(manifest, ledger)["status"] != "OBSERVED":
        return dict(report, status="UNKNOWN", reason="LEDGER_CHANGED_OR_UNAVAILABLE", simulation=None)
    sim = lab.evaluate_oracle_control(tool, origins)
    # Convert the toy set representation into portable data.
    sim["origin_sets"] = {k:sorted(v) if v else None for k,v in origins.items()}
    report.update(status="OBSERVED_SIMULATION", simulation=sim)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger")
    parser.add_argument("tool")
    parser.add_argument("bindings_json", help="Role bindings with exact line, digest and declared fixture labels")
    args = parser.parse_args(argv)
    if len(args.bindings_json.encode("utf-8")) > 8192:
        parser.error("binding size exceeds 8192 bytes")
    def unique(pairs):
        d = {}
        for k,v in pairs:
            if k in d:
                raise ValueError("duplicate key")
            d[k]=v
        return d
    try:
        result = inspect(Path(args.ledger), args.tool, json.loads(args.bindings_json, object_pairs_hook=unique))
    except (ValueError, OSError, RecursionError) as exc:
        result = {"status":"UNKNOWN", "reason":type(exc).__name__, "authority":"NONE", "admission_decision":"NOT_EVALUATED"}
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result["status"]=="OBSERVED_SIMULATION" else 2


if __name__ == "__main__":
    raise SystemExit(main())
