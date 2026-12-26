"""Opt-in local Planner experience adapter. Reports are not attestations."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Reserves derived for two-stage source review (implementation + tests).
# SCM one-stage path remains supported with smaller budgets.
REVIEW_EVENT_RESERVE = 12
REVIEW_LEDGER_RESERVE = 32  # covers two stages + workflow bookends
SOURCE_REVIEW_MAX_READS = 16


@dataclass
class Experience:
    """Bounded, opt-in local experience surface for planner reviews."""

    goal: str
    recommendation: dict[str, Any]
    workspace: Path
    fingerprint: str
    conditions: dict[str, Any]

    @classmethod
    def begin(
        cls,
        goal: str,
        recommendation: dict[str, Any] | None = None,
        workspace: str | Path | None = None,
        *,
        stages: list | None = None,
    ) -> "Experience | None":
        """Open an experience record when source-review structure is present.

        Supports two-stage (READ_IMPLEMENTATION + READ_TESTS) and legacy SCM
        one-stage shapes. Returns None when experience is not opted in or the
        structure is unrecognized.
        """
        if recommendation is None:
            return None
        root = Path(workspace) if workspace is not None else Path(".")
        impl = recommendation.get("implementation_path")
        test = recommendation.get("test_path")
        if not isinstance(impl, str) or not isinstance(test, str):
            return None
        # Fingerprint binds goal + pair paths (not contents).
        raw = json.dumps(
            {"goal": goal, "implementation_path": impl, "test_path": test},
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        fingerprint = hashlib.sha256(raw).hexdigest()
        conditions = {
            "pair": (impl, test),
            "two_stage": True,
            "max_reads": SOURCE_REVIEW_MAX_READS,
            "ledger_reserve": REVIEW_LEDGER_RESERVE,
            "event_reserve": REVIEW_EVENT_RESERVE,
        }
        if stages is not None and len(stages) == 1:
            # SCM one-stage compatibility path.
            conditions["two_stage"] = False
            conditions["ledger_reserve"] = REVIEW_EVENT_RESERVE + 8
        return cls(
            goal=goal,
            recommendation=dict(recommendation),
            workspace=root,
            fingerprint=fingerprint,
            conditions=conditions,
        )

    def record(self, event: str, **payload: Any) -> None:
        """No-op by default; subclasses or adapters may persist."""
        return None

    def close(self, status: str) -> None:
        return None


# Back-compat aliases used by tests and planner handoff.
def experience_begin(*args, **kwargs):
    return Experience.begin(*args, **kwargs)
