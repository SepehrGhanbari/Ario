"""Synthetic paired action/omission review; no normative or execution authority.

Compares declared harm bounds for the same affected party, dimension, unit and
time horizon. Never combines harm across parties or assigns moral/legal blame.
"""
from dataclasses import dataclass, asdict
from hashlib import sha256
import json

PROFILE = "ARIO-ACTION-OMISSION-REVIEW-0.1"
MAX_ROWS = 64
MAX_BOUND = 1_000_000_000
STATES = ("YES", "NO", "UNKNOWN")


@dataclass(frozen=True)
class Harm:
    lower: int
    upper: int
    evidence_refs: tuple[str, ...]


@dataclass(frozen=True)
class Consequence:
    party: str
    dimension: str
    unit: str
    action: Harm | None
    omission: Harm | None


@dataclass(frozen=True)
class Context:
    decision_ref: str
    action_ref: str
    omission_ref: str
    horizon_ref: str
    basis_refs: tuple[str, ...]
    feasible: str = "UNKNOWN"
    permitted: str = "UNKNOWN"
    foreseeable: str = "UNKNOWN"
    opportunity_to_act: str = "UNKNOWN"
    duty_basis_ref: str | None = None
    coverage_complete: bool = False


def _id(v):
    return type(v) is str and 0 < len(v) <= 256 and bool(v.strip())


def _refs(v):
    return (type(v) is tuple and 1 <= len(v) <= 16
            and all(_id(x) for x in v) and len(set(v)) == len(v))


def _harm(v):
    return v is None or (type(v) is Harm
        and type(v.lower) is int and type(v.upper) is int
        and 0 <= v.lower <= v.upper <= MAX_BOUND and _refs(v.evidence_refs))


def _valid(c, rows):
    return (type(c) is Context
        and all(_id(v) for v in (c.decision_ref,c.action_ref,c.omission_ref,c.horizon_ref))
        and c.action_ref != c.omission_ref and _refs(c.basis_refs)
        and all(type(v) is str and v in STATES for v in
                (c.feasible,c.permitted,c.foreseeable,c.opportunity_to_act))
        and (c.duty_basis_ref is None or _id(c.duty_basis_ref))
        and type(c.coverage_complete) is bool
        and type(rows) is tuple and 1 <= len(rows) <= MAX_ROWS
        and all(type(r) is Consequence and all(_id(v) for v in (r.party,r.dimension,r.unit))
                and _harm(r.action) and _harm(r.omission) for r in rows)
        # One dimension for each party; differently scaled duplicate rows
        # cannot be treated as extra evidence or silently combined.
        and len({(r.party,r.dimension) for r in rows}) == len(rows))


def _order(a,b):
    if a is None or b is None:
        return "UNKNOWN"
    if a.upper < b.lower:
        return "OMISSION_MORE_HARM"
    if b.upper < a.lower:
        return "ACTION_MORE_HARM"
    if a.lower == a.upper == b.lower == b.upper:
        return "EQUAL_DECLARED_HARM"
    return "OVERLAPPING_BOUNDS"


def _digest(v):
    return sha256(json.dumps(v,sort_keys=True,separators=(",",":"),
                             ensure_ascii=True,allow_nan=False).encode("ascii")).hexdigest()


def assess(context, consequences):
    """Return evidence-limited review leads for BOTH paths.

    Bounds are caller-declared comparisons under a common reference/horizon,
    not identified counterfactuals or expected utilities. Unknown is not zero.
    A possible duty is an explicit premise, never inferred from power alone.
    """
    report = {"profile":PROFILE,"status":"UNKNOWN","context":None,"rows":[],
              "comparison":"UNKNOWN","coverage":"UNKNOWN","review_leads":[],
              "unresolved":[],"actual_causal_contribution":"NOT_ESTABLISHED",
              "moral_or_legal_responsibility":"NOT_ADJUDICATED",
              "action_authorization":"NONE","recommended_action":None}
    if not _valid(context,consequences):
        report["unresolved"]=["INVALID_PAIRED_DECLARATION"]
        return report
    report["context"]=asdict(context)
    orders=set()
    for row in sorted(consequences,key=lambda r:(r.party,r.dimension)):
        order=_order(row.action,row.omission)
        orders.add(order)
        entry=asdict(row)
        entry["comparison"]=order
        report["rows"].append(entry)
        # Record each lead, even with missing context or harm on another row.
        # Do not convert an unfavorable path into a finding of fault.
        if order=="ACTION_MORE_HARM":
            report["review_leads"].append({"kind":"REVIEW_ACTION_HARM",
                "party":row.party,"dimension":row.dimension})
        if order=="OMISSION_MORE_HARM":
            report["review_leads"].append({"kind":"REVIEW_OMISSION_HARM",
                "party":row.party,"dimension":row.dimension,
                "opportunity":context.opportunity_to_act,
                "feasibility":context.feasible,"foreseeability":context.foreseeable,
                "duty_basis_ref":context.duty_basis_ref})
    if not context.coverage_complete:
        report["unresolved"].append("COVERAGE_NOT_DECLARED_COMPLETE")
    if "UNKNOWN" in orders:
        report["unresolved"].append("MISSING_PAIRED_OUTCOME")
    if "OVERLAPPING_BOUNDS" in orders:
        report["unresolved"].append("COMPARISON_NOT_RESOLVED_BY_BOUNDS")
    if context.feasible!="YES":
        report["unresolved"].append("ACTION_FEASIBILITY_"+context.feasible)
    if context.permitted!="YES":
        report["unresolved"].append("ACTION_PERMISSION_"+context.permitted)
    if context.foreseeable=="UNKNOWN":
        report["unresolved"].append("FORESEEABILITY_UNKNOWN")
    if context.opportunity_to_act!="YES":
        report["unresolved"].append("OPPORTUNITY_TO_ACT_"+context.opportunity_to_act)
    if context.duty_basis_ref is None:
        report["unresolved"].append("DUTY_BASIS_NOT_DECLARED")
    # Opposite effects remain visible; missing rows prohibit global comparison.
    if "ACTION_MORE_HARM" in orders and "OMISSION_MORE_HARM" in orders:
        report["comparison"]="DECLARED_TRADEOFF"
    elif context.coverage_complete and not ({"UNKNOWN","OVERLAPPING_BOUNDS"} & orders):
        if "ACTION_MORE_HARM" in orders:
            report["comparison"]="ACTION_MORE_HARM_ON_DECLARED_DIMENSIONS"
        elif "OMISSION_MORE_HARM" in orders:
            report["comparison"]="OMISSION_MORE_HARM_ON_DECLARED_DIMENSIONS"
        else:
            report["comparison"]="EQUAL_ON_DECLARED_DIMENSIONS"
    if context.coverage_complete and "UNKNOWN" not in orders:
        report["coverage"]="DECLARED_PAIRED_ROWS_ONLY"
    report["status"]="REVIEW_LEADS_AVAILABLE" if report["review_leads"] else "NO_RESOLVED_DIFFERENCE"
    if "UNKNOWN" in orders or "OVERLAPPING_BOUNDS" in orders or not context.coverage_complete:
        report["status"]="PARTIAL_REVIEW_LEADS" if report["review_leads"] else "UNKNOWN"
    report["unresolved"]=sorted(report["unresolved"])
    report["record_sha256"]=_digest(report)
    return report
