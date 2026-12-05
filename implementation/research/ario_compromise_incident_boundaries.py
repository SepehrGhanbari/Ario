"""TB-004 v0.3 incident-aware synthetic assessment; legacy source remains intact."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from typing import Any

import witness_compromise_recovery_experiment_v0_2 as legacy
from witness_compromise_recovery_experiment_v0_2 import (
    RecoveryCase, RecoveryReport, FrozenReference, LAB, _validate, _f, _affected,
    _canonical, _case_digest, _id, _invalid,
)

PROFILE = "ARIO-TB004-INCIDENT-BOUNDARIES-0.3"


@dataclass(frozen=True)
class IncidentBinding:
    observation_id: str
    incident_id: str
    onset_id: str
    origin: str = LAB


@dataclass(frozen=True)
class IncidentWindow:
    incident_id: str
    onset_id: str
    observation_ids: tuple[str, ...]
    earliest: int | None
    latest: int
    contradictory: bool


@dataclass(frozen=True)
class IncidentEvaluation:
    evaluation_id: str
    evidence_digest: str
    artifact_id: str
    sequence: int
    usability: str
    legacy_previous_evaluation_id: str | None
    reason_codes: tuple[str, ...]
    profile: str = PROFILE


@dataclass(frozen=True)
class IncidentReport:
    legacy_report: RecoveryReport
    assessment: RecoveryReport
    windows: tuple[IncidentWindow, ...] = ()
    unbound_observations: tuple[str, ...] = ()
    evaluation: IncidentEvaluation | None = None
    profile: str = PROFILE


def evaluate_incidents(case: RecoveryCase, bindings: tuple[IncidentBinding, ...]) -> IncidentReport:
    """Group only by explicit LAB (incident_id, onset_id), not by target or overlap."""
    old = legacy.evaluate_recovery(case)
    if old.new_evaluation is None:
        return IncidentReport(old, old)
    ids = {o.observation_id for o in case.observations}
    if (type(bindings) is not tuple or len(bindings) > legacy.MAX_OBSERVATIONS
            or any(type(b) is not IncidentBinding
                   or not all(_id(x) for x in (b.observation_id, b.incident_id, b.onset_id))
                   or not legacy._origin(b.origin) or b.observation_id not in ids
                   for b in bindings)
            or len({b.observation_id for b in bindings}) != len(bindings)):
        return IncidentReport(old, _invalid("INVALID_INCIDENT_BINDINGS", case))
    return _assess(case, bindings, old)


def _group(confirmed, bindings):
    by_id = {b.observation_id: b for b in bindings if b.origin == LAB}
    groups = {}
    unbound = []
    for o in confirmed:
        b = by_id.get(o.observation_id)
        if b is None:
            unbound.append(o.observation_id)
            continue
        groups.setdefault((b.incident_id, b.onset_id), []).append(o)
    windows = []
    for (incident, onset), observations in sorted(groups.items()):
        lower = [o.earliest_onset_sequence for o in observations
                 if o.earliest_onset_sequence is not None]
        upper = min(o.confirmed_by_sequence for o in observations)
        contradictory = bool(lower and max(lower) > upper)
        earliest = max(lower) if len(lower) == len(observations) else None
        windows.append(IncidentWindow(incident, onset,
                       tuple(sorted(o.observation_id for o in observations)),
                       earliest, upper, contradictory))
    return tuple(windows), tuple(sorted(unbound))


def _assess(case, bindings, old):
    """Return a deterministic NEW lab assessment, preserving all supplied records."""
    epochmap = {x.epoch_id:x for x in case.epochs}
    artmap = {x.artifact_id:x for x in case.artifacts}
    art = artmap[case.target_artifact_id]
    epoch = epochmap[art.epoch_id]
    activeobs = tuple(sorted((o for o in case.observations if o.discovery_sequence <= case.evaluation_sequence),
                             key=lambda x:x.observation_id))
    supported = tuple(o for o in activeobs if o.origin == LAB)
    unsupported = tuple(sorted(o.observation_id for o in activeobs if o.origin != LAB))
    directly_relevant = tuple(o for o in supported if _affected(o,epoch))
    refutations = {o.refutes_observation_id for o in directly_relevant if o.kind == "REFUTATION"}
    # Refutations of suspected claims are scoped; no refutation of a CONFIRMED
    # event silently restores the prior epoch or erases the historical claim.
    pending = tuple(o for o in directly_relevant if o.kind == "SUSPECTED" and o.observation_id not in refutations)
    confirmed = tuple(o for o in directly_relevant if o.kind == "CONFIRMED_WINDOW")
    confirmed_refuted = any(o.observation_id in refutations for o in confirmed)
    conflicts: set[str] = set()
    incident_windows, unbound = _group(confirmed, bindings)
    if any(w.contradictory for w in incident_windows):
        conflicts.add("INCOMPATIBLE_CONFIRMED_ONSET_WINDOWS_WITHIN_GROUP")
    if confirmed_refuted:
        conflicts.add("CONFIRMED_COMPROMISE_REFUTATION_CONFLICT")
    multiple_refutations = [o.refutes_observation_id for o in directly_relevant if o.kind == "REFUTATION"]
    if len(multiple_refutations)!=len(set(multiple_refutations)):
        conflicts.add("MULTIPLE_REFUTATIONS_OF_SAME_OBSERVATION")
    if case.controller_compromised:
        knowledge = _f("UNKNOWN","CONTROLLER_COMPROMISED")
    elif conflicts:
        knowledge = _f("CONTRADICTORY_EVIDENCE","CONFLICTING_LAB_COMPROMISE_OBSERVATIONS",*sorted(conflicts))
    elif unbound:
        knowledge = _f("UNKNOWN","UNRESOLVED_INCIDENT_BINDING",*unbound)
    elif confirmed:
        knowledge = _f("CONFIRMED_BY_LAB_CONTROL","LAB_COMPROMISE_OBSERVATION_ONLY",*(o.observation_id for o in confirmed))
    elif pending:
        knowledge = _f("SUSPECTED","UNRESOLVED_LAB_SUSPICION",*(o.observation_id for o in pending))
    elif not case.complete_compromise_inventory or case.completeness_origin != LAB:
        knowledge = _f("UNKNOWN","INCOMPLETE_COMPROMISE_INVENTORY")
    else:
        knowledge = _f("NOT_ESTABLISHED","NO_ACTIVE_LAB_COMPROMISE_OBSERVATION")

    # Every relevant onset must follow capture and the same eligible reference.
    # The minimum group lower bound is the all-groups pre-onset threshold.
    earliest = (min(w.earliest for w in incident_windows)
                if incident_windows and not unbound
                and all(w.earliest is not None for w in incident_windows) else None)
    latest = (min(w.latest for w in incident_windows)
              if incident_windows and not unbound else None)
    if conflicts:
        window = _f("UNKNOWN","CONFLICTING_COMPROMISE_WINDOWS")
    elif unbound:
        window = _f("UNKNOWN","UNRESOLVED_INCIDENT_BINDING",*unbound)
    elif not confirmed:
        window = _f("UNKNOWN","NO_CONFIRMED_ONSET_WINDOW")
    elif latest is not None and art.capture_sequence >= latest:
        window = _f("AFTER_CONFIRMED_ONSET","CAPTURE_NOT_BEFORE_ANY_PLAUSIBLE_ONSET")
    elif earliest is not None and art.capture_sequence < earliest:
        window = _f("BEFORE_POSSIBLE_ONSET","LAB_CAPTURE_STRICTLY_PRECEDES_EARLIEST_ONSET")
    else:
        window = _f("WITHIN_OR_UNBOUNDED_WINDOW","CAPTURE_COMPROMISE_RELATION_UNRESOLVED")

    applicable = tuple(sorted((r for r in case.frozen_references if r.artifact_id == art.artifact_id),
                              key=lambda x:x.reference_id))
    preservation_flags: set[str] = set()
    valid_refs: list[FrozenReference] = []
    for r in applicable:
        if r.origin != LAB or r.checkpoint_sha256 != art.checkpoint_sha256:
            preservation_flags.add("UNTRUSTED_OR_DIFFERENT_REFERENCE")
            continue
        if r.retention_sequence < art.capture_sequence or r.retention_sequence > case.evaluation_sequence:
            preservation_flags.add("INVALID_OR_FUTURE_RETENTION_ORDER")
            continue
        if (r.custody_control_root == epoch.control_root or not r.control_surface_complete or
            r.control_relation != "LAB_CONDITIONALLY_SEPARATE"):
            preservation_flags.add("REFERENCE_INDEPENDENCE_NOT_ESTABLISHED")
            continue
        ref_compromised = any(_affected(o,epoch,root=r.custody_control_root) and o.kind in ("SUSPECTED","CONFIRMED_WINDOW")
                              for o in supported)
        if ref_compromised:
            preservation_flags.add("REFERENCE_CUSTODIAN_COMPROMISED")
            continue
        valid_refs.append(r)
    # A frozen, controller-origin *independently retained* contradicting digest
    # is an explicit comparison mismatch. Neither matching refs nor vote counts
    # may override this bounded contradictory observation.
    conflicting_pins = [r for r in applicable if r.origin == LAB and
        r.checkpoint_sha256 != art.checkpoint_sha256 and
        r.retention_sequence >= art.capture_sequence and
        r.retention_sequence <= case.evaluation_sequence and
        r.control_surface_complete and
        r.control_relation == "LAB_CONDITIONALLY_SEPARATE" and
        r.custody_control_root != epoch.control_root and
        not any(_affected(o,epoch,root=r.custody_control_root) and
                o.kind in ("SUSPECTED","CONFIRMED_WINDOW") for o in supported)]
    if conflicting_pins:
        conflicts.add("PRESERVED_CHECKPOINT_DIGEST_CONFLICT")
    if case.controller_compromised:
        preservation = _f("UNKNOWN","CONTROLLER_COMPROMISED")
    elif conflicting_pins:
        preservation = _f("MISMATCH","PRESERVED_REFERENCE_DIFFERS",*(r.reference_id for r in conflicting_pins))
    elif valid_refs:
        preservation = _f("LAB_CONDITIONAL_REFERENCE_PRESENT","CONTROLLER_DECLARED_EXTERNAL_REFERENCE",*(r.reference_id for r in valid_refs))
    else:
        preservation = _f("UNKNOWN","NO_SUPPORTED_INDEPENDENT_LAB_REFERENCE",*sorted(preservation_flags))

    suspensions = [s for s in case.suspensions if s.epoch_id==epoch.epoch_id and s.origin==LAB
                   and s.sequence <= case.evaluation_sequence]
    # Fresh succession is considered only for the successor epoch. The old
    # epoch is NEVER revived by a recovery proposal.
    relevant_proposals = tuple(sorted((p for p in case.recovery_proposals if
                                      p.successor_epoch_id==epoch.epoch_id and p.sequence <= case.evaluation_sequence),
                                     key=lambda x:x.proposal_id))
    def predecessor_frozen_by(sequence: int, previous: legacy.WitnessEpoch) -> bool:
        return (any(s.epoch_id == previous.epoch_id and s.origin == LAB and s.sequence <= sequence
                    for s in case.suspensions) or
                any(o.origin == LAB and o.kind in ("SUSPECTED", "CONFIRMED_WINDOW") and
                    o.discovery_sequence <= sequence and _affected(o,previous)
                    for o in case.observations))

    candidates = tuple(p for p in relevant_proposals if p.origin==LAB and p.enrollment_origin==LAB
                       and p.complete_control_surface and p.control_separation=="LAB_CONDITIONALLY_SEPARATE"
                       and epoch.control_root != epochmap[p.predecessor_epoch_id].control_root
                       and predecessor_frozen_by(p.sequence,epochmap[p.predecessor_epoch_id]))
    failed_recovery = bool(relevant_proposals) and not candidates
    compromised_successor = bool(pending or confirmed or suspensions)
    if epoch.predecessor_epoch_id is None:
        recovery = _f("NOT_APPLICABLE","BOOTSTRAP_EPOCH_NO_RECOVERY")
    elif len(relevant_proposals)>1:
        recovery = _f("UNKNOWN","CONFLICTING_RECOVERY_PROPOSALS",*(p.proposal_id for p in relevant_proposals))
        conflicts.add("CONFLICTING_RECOVERY_PROPOSALS")
    elif len(candidates)==1 and not case.controller_compromised and not compromised_successor:
        parent=epochmap[epoch.predecessor_epoch_id]
        # Recovery of an untainted predecessor is permitted as a lab scenario
        # but cannot be authenticated, nor be promoted to historical authority.
        recovery = _f("LAB_CONDITIONALLY_RECOVERED","SEPARATE_SUCCESSOR_LAB_EPOCH_ONLY",candidates[0].proposal_id,parent.epoch_id)
    elif failed_recovery:
        recovery = _f("UNKNOWN","RECOVERY_REQUIREMENTS_UNSATISFIED",*(p.proposal_id for p in relevant_proposals))
    else:
        recovery = _f("UNKNOWN","NO_SUPPORTED_RECOVERY_PROPOSAL")

    successors = [e for e in case.epochs if e.predecessor_epoch_id == epoch.epoch_id]
    has_successor = any(p.predecessor_epoch_id == epoch.epoch_id and p.successor_epoch_id == e.epoch_id and
                        p.sequence <= case.evaluation_sequence and p.origin == LAB and p.enrollment_origin == LAB and
                        p.complete_control_surface and p.control_separation == "LAB_CONDITIONALLY_SEPARATE" and
                        e.control_root != epoch.control_root and predecessor_frozen_by(p.sequence,epoch)
                        for e in successors for p in case.recovery_proposals)
    if case.controller_compromised:
        lifecycle = _f("UNKNOWN","CONTROLLER_COMPROMISED")
    elif has_successor:
        lifecycle = _f("EPOCH_SUPERSEDED_IN_LAB_MODEL","SUCCESSOR_LAB_EPOCH_RECORDED")
    elif confirmed or pending or suspensions:
        lifecycle = _f("EPOCH_FROZEN_IN_LAB_MODEL","RELEVANT_COMPROMISE_OR_SUSPENSION")
    elif epoch.predecessor_epoch_id is not None and recovery.status != "LAB_CONDITIONALLY_RECOVERED":
        lifecycle = _f("EPOCH_PROPOSED","RECOVERY_NOT_CONDITIONALLY_ESTABLISHED")
    else:
        lifecycle = _f("EPOCH_ACTIVE_IN_LAB_MODEL","NO_RELEVANT_LAB_FREEZE")

    can_use = preservation.status == "LAB_CONDITIONAL_REFERENCE_PRESENT"
    inventory = case.complete_compromise_inventory and case.completeness_origin == LAB
    retention_pre_onset = any(r.retention_sequence < earliest for r in valid_refs) if earliest is not None else False
    if case.controller_compromised:
        use = _f("INSUFFICIENT_SUPPORT","CONTROLLER_COMPROMISED")
    elif "PRESERVED_CHECKPOINT_DIGEST_CONFLICT" in conflicts:
        use = _f("REJECTED_FOR_NAMED_USE","FROZEN_REFERENCE_DIGEST_DISCREPANCY")
    elif conflicts:
        use = _f("SUSPENDED","CONTRADICTORY_TRUST_EVIDENCE")
    elif unbound:
        use = _f("SUSPENDED","UNRESOLVED_INCIDENT_BINDING")
    elif confirmed:
        if window.status == "BEFORE_POSSIBLE_ONSET" and retention_pre_onset and can_use and inventory and not pending:
            use = _f("CONDITIONALLY_USABLE_FOR_NAMED_COMPARISON","PINNED_PRE_COMPROMISE_LAB_REFERENCE_ONLY")
        else:
            use = _f("SUSPENDED","CONFIRMED_COMPROMISE_AFFECTS_USE")
    elif pending or suspensions:
        use = _f("SUSPENDED","UNRESOLVED_SUSPICION_OR_SUSPENSION")
    elif epoch.predecessor_epoch_id is not None and recovery.status != "LAB_CONDITIONALLY_RECOVERED":
        use = _f("INSUFFICIENT_SUPPORT","RECOVERY_NOT_ESTABLISHED")
    elif can_use and inventory and lifecycle.status == "EPOCH_ACTIVE_IN_LAB_MODEL":
        use = _f("CONDITIONALLY_USABLE_FOR_NAMED_COMPARISON","PINNED_LAB_COMPARISON_ONLY")
    else:
        use = _f("INSUFFICIENT_SUPPORT","NO_COMPLETE_LAB_SUPPORT_FOR_AFFIRMATIVE_USE")
    if use.status == "CONDITIONALLY_USABLE_FOR_NAMED_COMPARISON" and case.controller_compromised:
        raise AssertionError("unreachable unsafe promotion")

    reasons=tuple(sorted(set(x.reason for x in (knowledge,window,preservation,use,lifecycle,recovery)) |
                         set(conflicts) | set(preservation_flags) |
                         {"UNSUPPORTED_OBSERVATION:"+o for o in unsupported}))
    # Domain-separated record binds the complete legacy case and all supplied
    # bindings, including unrelated/future declarations. It is not a signature.
    evidence_digest = sha256(_canonical({
        "domain": "ARIO-TB004-INCIDENT-CASE-0.3",
        "legacy_case_digest": _case_digest(case),
        "bindings": [asdict(b) for b in sorted(bindings, key=lambda b:b.observation_id)],
    })).hexdigest()
    previous = old.new_evaluation.supersedes_evaluation_id
    identity = sha256(_canonical({
        "domain": "ARIO-TB004-INCIDENT-EVALUATION-0.3", "evidence_digest": evidence_digest,
        "artifact": art.artifact_id, "sequence": case.evaluation_sequence,
        "status": use.status, "reasons": reasons, "legacy_previous": previous,
    })).hexdigest()
    evaluation = IncidentEvaluation("TB4-V03-EVAL-"+identity, evidence_digest,
                 art.artifact_id, case.evaluation_sequence, use.status, previous, reasons)
    assessment = RecoveryReport(knowledge,window,preservation,use,lifecycle,recovery,
                        tuple(sorted(conflicts)),unsupported,case.artifacts,case.prior_evaluations,
                        None,reasons)
    return IncidentReport(old, assessment, incident_windows, unbound, evaluation)
