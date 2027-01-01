"""Additive partial-cohort status normalization; frozen MG-02.2 driver untouched."""
from research.mg02 import mg022_durable as durable

def normalize_partial_aggregate(result):
    """Separate claim-only UNKNOWN from never-claimed cells without changing denominators."""
    out=dict(result)
    counts=dict(result.get("host_counts",{}))
    cells=[dict(row) for row in result.get("cells",[])]
    missing=result.get("missing",[])
    counts["MISSING"]=counts.get("MISSING",0)-len(missing)
    if counts["MISSING"]<=0:
        counts.pop("MISSING",None)
    for item in missing:
        status=item["status"]
        counts[status]=counts.get(status,0)+1
        if 0<=item["index"]<len(cells):
            cells[item["index"]]["host"]=status
    out["host_counts"]=counts
    out["cells"]=cells
    out["missing"]=missing
    return out

def collect(ctx,token):
    # The frozen collector performs read-only remote verification and scoring.
    # This wrapper only refines the status labels after that readback.
    return normalize_partial_aggregate(durable.collect(ctx,token))
