"""Pure aggregate regression for a synthetic ten-cell interrupted cohort."""
from research.mg02.mg022_partial_aggregate import normalize_partial_aggregate

def test_partial_remote_aggregate_after_ten_terminal_cells_and_unknown_claim():
    # Shape emitted by the frozen readback collector: ten returned results,
    # one claim-only unknown cell, and 229 cells without a result/claim.
    missing=[{"index":10,"status":"UNKNOWN_COMPLETION"}]
    missing += [{"index":i,"status":"UNSTARTED_OR_UNKNOWN"} for i in range(11,240)]
    baseline={
        "mode":"synthetic","scheduled":240,"received":10,
        "host_counts":{"TERMINAL":10,"MISSING":230},
        "cells":[{"index":i,"host":"TERMINAL" if i<10 else "MISSING"} for i in range(240)],
        "missing":missing,
        "scores":{"primary":{"scheduled":192},"recognition":{"scheduled":48}},
    }
    result=normalize_partial_aggregate(baseline)
    assert result["scheduled"]==240 and result["received"]==10
    assert result["host_counts"]["UNKNOWN_COMPLETION"]==1
    assert result["host_counts"]["UNSTARTED_OR_UNKNOWN"]==229
    assert result["host_counts"]["TERMINAL"]==10
    assert sum(result["host_counts"].values())==240
    assert len(result["missing"])==230
    assert result["cells"][10]["host"]=="UNKNOWN_COMPLETION"
    assert all(result["cells"][i]["host"]=="UNSTARTED_OR_UNKNOWN" for i in range(11,240))
    assert result["scores"]["primary"]["scheduled"]==192
    assert result["scores"]["recognition"]["scheduled"]==48
    # Normalization is pure: it cannot dispatch or retry a cell.
    assert baseline["host_counts"]["MISSING"]==230
