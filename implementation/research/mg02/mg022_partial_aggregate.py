"""Additive read-only partial-cohort collector; frozen scorer unchanged."""
from collections import Counter
from research.mg02 import mg022_durable as durable


def normalize_partial_aggregate(result):
    """Retain the full denominator and distinguish missing-evidence categories."""
    out = dict(result)
    cells = [dict(row) for row in result["cells"]]
    missing = list(result.get("missing", []))
    assert [row["index"] for row in cells] == list(range(result["scheduled"]))
    assert len({row["index"] for row in missing}) == len(missing)
    for item in missing:
        i = item["index"]
        assert type(i) is int and 0 <= i < len(cells)
        assert cells[i]["host"] == "MISSING"
        assert item["status"] in {"UNKNOWN_COMPLETION", "UNSTARTED_OR_UNKNOWN", "INVALID_REMOTE_EVIDENCE"}
        cells[i]["host"] = item["status"]
    out["cells"] = cells
    out["host_counts"] = dict(Counter(row["host"] for row in cells))
    out["missing"] = missing
    assert sum(out["host_counts"].values()) == result["scheduled"]
    return out


def collect(ctx, token, *, read_remote=durable.remote, rows=None):
    """Verify claim-only artifacts too. Do not dispatch, retry generation or guess."""
    durable.check_mode(ctx)
    rows = durable.list_run(ctx, token) if rows is None else rows
    manifest = durable.read(durable.g.ROOT / "MG022_EXECUTION_MANIFEST.json")
    bundles, missing, errors = {}, [], {}
    for i, cell in enumerate(manifest["cells"]):
        candidates = {k: [r for r in rows if r["name"] == durable.name(ctx, i, k)]
                      for k in ("claim", "result")}
        status = None
        try:
            if not candidates["claim"] and not candidates["result"]:
                status = "UNSTARTED_OR_UNKNOWN"
            else:
                durable.need(len(candidates["claim"]) == 1 and len(candidates["result"]) <= 1,
                             "missing/duplicate claim or result")
                ca = candidates["claim"][0]
                raw, cr = read_remote(ctx, i, "claim", ca["id"], ca["digest"], token, ca)
                identity = durable.metadata(ctx, i, cell)
                durable.validate_claim(raw, identity)
                if not candidates["result"]:
                    status = "UNKNOWN_COMPLETION"
                else:
                    ra = candidates["result"][0]
                    packed, _ = read_remote(ctx, i, "result", ra["id"], ra["digest"], token, ra)
                    pub = durable.s.strict(durable.open_bundle(packed, identity)["publication.json"].decode())
                    durable.need(pub["identity"] == identity and pub["claim_receipt"] == cr, "result claim binding")
                    bundles[i] = packed
        except Exception as exc:
            errors[str(i)] = type(exc).__name__ + ": " + str(exc)
            status = "INVALID_REMOTE_EVIDENCE"
        if status is not None:
            missing.append({"index": i, "claim_exists": bool(candidates["claim"]), "status": status})
    result = durable.aggregate(ctx, bundles)
    result.update(missing=missing, invalid_remote=errors)
    return normalize_partial_aggregate(result)
