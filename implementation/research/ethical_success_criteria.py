"""Learn candidate success criteria from declared downstream outcome discrepancies.

Keep the implementation, evaluator and definition of success distinct.
No new normative authority is inferred from observed correlations.
"""
from dataclasses import asdict, dataclass
from research import ethical_evaluation_invention as evaluator
from research import correction_followup as followup
from research import action_omission_review as paired
from research import recurrence_prevention as prevention

PROFILE = "ARIO-SUCCESS-CRITERIA-EVOLUTION-0.1"
MAX_OUTCOMES = 32
MAX_DIMENSIONS = 16


@dataclass(frozen=True)
class Outcome:
    outcome_id: str
    context_ref: str
    target_sha256: str
    scope: str
    sequence: int
    baseline: followup.Snapshot
    observed: followup.Snapshot
    value_judgment: str  # USEFUL / INSUFFICIENT / UNKNOWN, declared by affected party
    judgment_ref: str
    party: str
    evidence_refs: tuple[str, ...]


def _key(x):
    return followup._key(x)


def _read(rows, scope, artifact):
    if type(rows) is not tuple or not 2 <= len(rows) <= MAX_OUTCOMES:
        raise ValueError("INVALID_OUTCOME_SET")
    result = []
    for x in rows:
        if (type(x) is not Outcome or x.scope != scope or x.target_sha256 != artifact
                or not all(paired._id(v) for v in (x.outcome_id, x.context_ref,
                    x.judgment_ref, x.party))
                or x.value_judgment not in ("USEFUL", "INSUFFICIENT", "UNKNOWN")
                or not paired._refs(x.evidence_refs)
                or not followup._snapshot(x.baseline) or not followup._snapshot(x.observed)
                or not followup._seq(x.sequence)
                or not x.baseline.sequence < x.observed.sequence <= x.sequence
                or x.baseline.snapshot_ref == x.observed.snapshot_ref):
            raise ValueError("INVALID_OR_UNBOUND_OUTCOME")
        before = {_key(m): m.harm for m in x.baseline.measurements}
        after = {_key(m): m.harm for m in x.observed.measurements}
        if set(before) != set(after) or not 1 <= len(after) <= MAX_DIMENSIONS:
            raise ValueError("INCOMPARABLE_OUTCOME_MEASUREMENTS")
        if x.party not in {k[0] for k in after}:
            raise ValueError("JUDGMENT_PARTY_NOT_MEASURED")
        refs = set(x.evidence_refs) | {x.judgment_ref, x.baseline.snapshot_ref,
                                      x.observed.snapshot_ref}
        for m in x.baseline.measurements + x.observed.measurements:
            refs.update(m.harm.evidence_refs)
        result.append((x, before, after, refs))
    return sorted(result, key=lambda row: row[0].outcome_id)


def _criterion_result(criteria, after):
    results = []
    for c in criteria:
        v = after.get(_key(c))
        results.append("UNKNOWN" if v is None else
                       "PASS" if v.upper <= c.maximum_residual_harm else
                       "REJECT" if v.lower > c.maximum_residual_harm else "UNKNOWN")
    return ("REJECT" if "REJECT" in results else
            "PASS" if all(v == "PASS" for v in results) else "UNKNOWN")


def _interval(row, key, kind):
    before, after = row[1][key], row[2][key]
    if kind == "MAX_RESIDUAL_HARM":
        return after.lower, after.upper
    # Positive improvement = reduction of residual harm.
    return before.lower - after.upper, before.upper - after.lower


def _predict(candidate, row):
    key = tuple(candidate["measurement"])
    if key not in row[2]:
        return "UNKNOWN"
    lo, hi = _interval(row, key, candidate["kind"])
    t = candidate["threshold"]
    if candidate["kind"] == "MAX_RESIDUAL_HARM":
        return "USEFUL" if hi <= t else "INSUFFICIENT" if lo > t else "UNKNOWN"
    return "USEFUL" if lo >= t else "INSUFFICIENT" if hi < t else "UNKNOWN"


def _scores(candidate, rows):
    return [{"outcome_id": r[0].outcome_id, "declared_judgment": r[0].value_judgment,
             "prediction": _predict(candidate, r)} for r in rows]


def _passed(scores):
    return ({x["declared_judgment"] for x in scores} == {"USEFUL", "INSUFFICIENT"}
            and all(x["prediction"] == x["declared_judgment"] for x in scores))


def assess(method, cases, challenges, *, target_artifact_sha256,
           expected_evaluation_sha256, scope, old_criteria, discovery, validation,
           criteria_frozen_sequence, expected_criteria_sha256):
    """Recompute the evaluation, then infer complementary outcome criteria.

    Declared judgments are not automatically true, causal or representative.
    A candidate is learned on discovery only; holdout only evaluates it.
    Existing criteria are never removed, loosened or overwritten.
    """
    r = {"profile": PROFILE, "status": "UNKNOWN", "diagnosis": [],
         "evaluation": None, "old_criteria": [], "old_criteria_sha256": None,
         "discovery": [], "validation": [], "candidates": [],
         "validated_candidate_ids": [], "unresolved": [],
         "actual_utility": "NOT_INDEPENDENTLY_ESTABLISHED",
         "normative_authority": "NONE", "action_authorization": "NONE",
         "runtime_rule_installed": False, "historical_mutation": "NONE"}

    def finish():
        r["record_sha256"] = prevention._digest(r)
        return r

    try:
        ev = evaluator.evaluate_method(method, cases, challenges,
                                       target_artifact_sha256=target_artifact_sha256)
    except (ValueError, TypeError, KeyError, AttributeError):
        r["unresolved"].append("INVALID_EVALUATION_INPUT")
        return finish()
    r["evaluation"] = ev
    if (ev.get("status") == "UNKNOWN" or ev.get("report_sha256") != expected_evaluation_sha256):
        r["unresolved"].append("EVALUATION_REPLAY_MISMATCH")
        return finish()
    # All declared cases are checked, including those not reached by a probe.
    mismatches = sorted(c.case_id for c in cases
                        if c.baseline_outcome != c.expected_outcome)
    unknown_cases = sorted(c.case_id for c in cases
                           if c.expected_outcome == "UNKNOWN" or c.baseline_outcome == "UNKNOWN")
    r["contract_mismatch_case_ids"] = mismatches
    r["unknown_case_ids"] = unknown_cases
    if mismatches:
        r["diagnosis"].append("IMPLEMENTATION_OR_CONTRACT_OBSERVATION_MISMATCH")
    if (ev["fault_detection_rate"] != 1.0 or ev["false_alarm_rate"] != 0.0
            or set(ev["covered_case_ids"]) != {c.case_id for c in cases}
            or ev["status"] != "METHOD_READY_FOR_VALIDATION"):
        r["diagnosis"].append("EVALUATION_COVERAGE_OR_DISCRIMINATION_GAP")
    if r["diagnosis"]:
        r["status"] = "REVIEW_IMPLEMENTATION_OR_EVALUATOR_FIRST"
        return finish()
    if unknown_cases:
        r["unresolved"].append("DECLARED_CONTRACT_OUTCOME_UNKNOWN")
        return finish()
    if (not paired._id(scope) or type(old_criteria) is not tuple
            or not 1 <= len(old_criteria) <= MAX_DIMENSIONS
            or not all(followup._criterion(c) for c in old_criteria)
            or len({_key(c)[:2] for c in old_criteria}) != len(old_criteria)
            or not followup._seq(criteria_frozen_sequence)):
        r["unresolved"].append("INVALID_FROZEN_CRITERIA")
        return finish()
    r["old_criteria"] = [asdict(c) for c in sorted(old_criteria, key=_key)]
    r["old_criteria_sha256"] = prevention._digest(
        {"scope": scope, "frozen_sequence": criteria_frozen_sequence,
         "criteria": r["old_criteria"]})
    if r["old_criteria_sha256"] != expected_criteria_sha256:
        r["unresolved"].append("FROZEN_CRITERIA_DIGEST_MISMATCH")
        return finish()
    try:
        train = _read(discovery, scope, target_artifact_sha256)
        hold = _read(validation, scope, target_artifact_sha256)
        all_rows = train + hold
        if min(row[0].baseline.sequence for row in all_rows) <= criteria_frozen_sequence:
            raise ValueError("CRITERIA_NOT_DECLARED_BEFORE_OUTCOMES")
        for attr in ("outcome_id", "context_ref"):
            if len({getattr(row[0], attr) for row in all_rows}) != len(all_rows):
                raise ValueError("REUSED_OUTCOME_OR_CONTEXT")
        seen = set()
        schema = set(train[0][2])
        if not {_key(c) for c in old_criteria} <= schema:
            raise ValueError("MISSING_ORIGINAL_CRITERION_MEASUREMENT")
        for row in all_rows:
            if set(row[2]) != schema or seen.intersection(row[3]):
                raise ValueError("INCOMPARABLE_SCHEMA_OR_REUSED_EVIDENCE")
            seen.update(row[3])
        if max(row[0].sequence for row in train) >= min(row[0].baseline.sequence for row in hold):
            raise ValueError("VALIDATION_NOT_DECLARED_PROSPECTIVE")
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        r["unresolved"].append(str(e) if isinstance(e, ValueError) else "INVALID_OUTCOMES")
        return finish()
    for label, rows in (("discovery", train), ("validation", hold)):
        r[label] = [{"outcome": asdict(row[0]),
                     "old_criteria_result": _criterion_result(old_criteria, row[2])}
                    for row in rows]
    # Failure of the original criteria is not a reason to redefine success.
    if any(x["old_criteria_result"] != "PASS" for x in r["discovery"] + r["validation"]):
        r["status"] = "ORIGINAL_CRITERIA_NOT_ESTABLISHED"
        r["diagnosis"].append("REVIEW_EXISTING_OUTCOME_REQUIREMENTS")
        return finish()
    good = [row for row in train if row[0].value_judgment == "USEFUL"]
    bad = [row for row in train if row[0].value_judgment == "INSUFFICIENT"]
    if len(good) + len(bad) != len(train) or min(len(good), len(bad)) < 2:
        r["status"] = "INSUFFICIENT_DISCOVERY_CONTRAST"
        return finish()
    # No affected party is silently replaced by an aggregate. For this first
    # grammar require one declared judgment party for the whole split.
    if len({row[0].party for row in all_rows}) != 1:
        r["status"] = "MULTIPARTY_VALUE_REVIEW_REQUIRED"
        return finish()
    party = train[0][0].party
    r["diagnosis"].append("SUCCESS_CRITERIA_GAP_HYPOTHESIS")
    for key in sorted(schema):
        if key[0] != party:
            continue
        for kind in ("MAX_RESIDUAL_HARM", "MIN_HARM_REDUCTION"):
            if kind == "MAX_RESIDUAL_HARM":
                threshold = max(_interval(row,key,kind)[1] for row in good)
                if any(_interval(row,key,kind)[0] <= threshold for row in bad):
                    continue
                prior = next((c for c in old_criteria if _key(c)==key), None)
                if prior is not None and threshold >= prior.maximum_residual_harm:
                    continue
            else:
                threshold = min(_interval(row,key,kind)[0] for row in good)
                if threshold <= 0 or any(_interval(row,key,kind)[1] >= threshold for row in bad):
                    continue
            candidate = {"measurement": list(key), "kind": kind, "threshold": threshold,
                         "operation": "ADD_CONJUNCT_KEEP_ALL_ORIGINAL_CRITERIA",
                         "parent_criteria_sha256": r["old_criteria_sha256"],
                         "discovery_outcome_ids": [row[0].outcome_id for row in train]}
            candidate["candidate_id"] = prevention._digest(candidate)
            candidate["discovery_results"] = _scores(candidate, train)
            candidate["validation_results"] = _scores(candidate, hold)
            candidate["validation_passed"] = _passed(candidate["validation_results"])
            if candidate["validation_passed"]:
                r["validated_candidate_ids"].append(candidate["candidate_id"])
            r["candidates"].append(candidate)
    r["status"] = ("COMPLEMENTARY_CRITERIA_CANDIDATES" if r["validated_candidate_ids"]
                   else "CRITERIA_HYPOTHESIS_NOT_VALIDATED" if r["candidates"]
                   else "NO_SEPARATING_CRITERION_IN_DECLARED_GRAMMAR")
    return finish()
