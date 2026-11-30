"""TB-003 H_S snapshot-final exclusive-token custody, synthetic only."""
from dataclasses import dataclass, replace

import witness_provenance_experiment as legacy

PROFILE = "ARIO-TB003-SNAPSHOT-FINAL-0.2"


@dataclass(frozen=True)
class Holder:
    artifact: str
    status: str
    final_holder: str | None = None
    path: tuple[str, ...] = ()
    support: tuple[str, ...] = ()
    reason: str = ""


@dataclass(frozen=True)
class SnapshotReport:
    legacy_report: legacy.ProvenanceReport
    snapshot_sequence: int | None
    holders: tuple[Holder, ...]
    chain_independence: legacy.Finding
    observed_negatives: tuple[str, ...] = ()
    profile: str = PROFILE
    transfer_surface_authentication: str = "NOT_ESTABLISHED"


def evaluate_snapshot(case, *, snapshot_sequence, complete_transfer_surface,
                      exclusive_token):
    """Evaluate all in-scope moves for BOTH nominated artifacts.

    Completeness and exclusive-token semantics are explicit lab assumptions.
    The legacy report is retained, not relabelled or overwritten.
    """
    old = legacy.evaluate_provenance(case)
    valid_time = legacy._int(snapshot_sequence)

    def unknown(reason, holders=(), negatives=()):
        return SnapshotReport(old, snapshot_sequence if valid_time else None,
                              holders, legacy.Finding("UNKNOWN", reason),
                              tuple(sorted(set(negatives))))

    if legacy._validate(case) is not None:
        return unknown("INVALID_LEGACY_CASE")
    if not valid_time or type(complete_transfer_surface) is not bool:
        return unknown("INVALID_SNAPSHOT_OR_COMPLETENESS")
    if exclusive_token is not True:
        return unknown("EXCLUSIVE_TOKEN_NOT_DECLARED")
    nodes = {n.node_id: n for n in case.graph.nodes}
    if (case.graph.origin != legacy.LAB or case.controller_compromised
            or any(n.scope != case.scope for n in nodes.values())):
        return unknown("UNTRUSTED_GRAPH_OR_SCOPE")

    # A future transfer is not a snapshot event. Undated control and source
    # edges are assumed to describe the snapshot, not independently timed.
    edges = tuple(e for e in case.graph.edges if e.kind != "TRANSFERRED_TO"
                  or e.sequence <= snapshot_sequence)
    projected = replace(case, graph=replace(case.graph, edges=edges),
                        compromise_intervals=tuple(i for i in case.compromise_intervals
                                                   if i.start_sequence <= snapshot_sequence))
    control = legacy.evaluate_provenance(projected)
    compromised = set(projected.compromised_node_ids) | {
        i.node_id for i in projected.compromise_intervals
    }
    negatives = []
    if control.storage_separation.status == "SAME_STORAGE_OBJECT":
        negatives.append("DECLARED_SHARED_STORAGE")
    if control.administrative_separation.status == "COMMON_CONTROL_DETECTED":
        negatives.append("DECLARED_COMMON_CONTROL")
    if control.administrative_separation.status == "COMPROMISED_BY_SCENARIO":
        negatives.append("DECLARED_CONTROL_OR_CUSTODY_COMPROMISE")

    def supported(e):
        return (e.origin == legacy.LAB and nodes[e.source].origin == legacy.LAB
                and nodes[e.target].origin == legacy.LAB)

    def holder(artifact):
        def fail(reason):
            return Holder(artifact, "UNKNOWN", reason=reason)

        caps = [e for e in edges if e.kind == "CAPTURED_FROM" and e.source == artifact]
        held = [e for e in edges if e.kind == "HELD_BY" and e.source == artifact]
        if len(caps) != 1 or len(held) != 1 or not all(map(supported, caps + held)):
            return fail("MISSING_AMBIGUOUS_OR_UNSUPPORTED_CAPTURE_HOLDER")
        cap = nodes[caps[0].target]
        if nodes[cap.capture_custodian].origin != legacy.LAB:
            return fail("UNSUPPORTED_INITIAL_CUSTODIAN")
        if cap.capture_sequence > snapshot_sequence:
            return fail("CAPTURE_AFTER_SNAPSHOT")
        if not complete_transfer_surface or case.completeness_origin != legacy.LAB:
            return fail("INCOMPLETE_OR_UNSUPPORTED_TRANSFER_SURFACE")
        moves = [e for e in edges if e.kind == "TRANSFERRED_TO"
                 and e.subject_artifact_ref == artifact]
        if len({e.sequence for e in moves}) != len(moves):
            return fail("AMBIGUOUS_SAME_SEQUENCE")
        cursor, before = cap.capture_custodian, cap.capture_sequence
        path = [cursor]
        support = [caps[0].edge_id, held[0].edge_id]
        for event in sorted(moves, key=lambda e: e.sequence):
            if (not supported(event) or event.sequence <= before
                    or event.source != cursor or event.target in path):
                return fail("UNSUPPORTED_DISCONNECTED_OR_CYCLIC_TRANSFER")
            cursor, before = event.target, event.sequence
            path.append(cursor)
            support.append(event.edge_id)
        match = cursor == held[0].target
        return Holder(artifact, "MATCH" if match else "MISMATCH",
                      cursor, tuple(path), tuple(support),
                      "SNAPSHOT_ENDPOINT_MATCH" if match else "DECLARED_HOLDER_NOT_ENDPOINT")

    holders = tuple(holder(a) for a in case.witness_artifact_refs)
    actors = [set(h.path) for h in holders]
    affected = compromised & (actors[0] | actors[1])
    shared = actors[0] & actors[1]
    if affected:
        negatives.extend("DECLARED_COMPROMISED_CUSTODIAN:" + a for a in affected)
    if shared:
        negatives.extend("DECLARED_SHARED_CUSTODIAN:" + a for a in shared)
    # Independent supported declarations remain visible even if a full
    # history fails. These are declared actors, not validated path members.
    declared_actors = []
    for artifact in case.witness_artifact_refs:
        known = set()
        for e in edges:
            if not supported(e):
                continue
            if e.kind == "CAPTURED_FROM" and e.source == artifact:
                capture = nodes[e.target]
                initial = capture.capture_custodian
                if (capture.capture_sequence <= snapshot_sequence
                        and nodes[initial].origin == legacy.LAB):
                    known.add(initial)
            elif e.kind == "HELD_BY" and e.source == artifact:
                known.add(e.target)
            elif e.kind == "TRANSFERRED_TO" and e.subject_artifact_ref == artifact:
                known.update((e.source, e.target))
        declared_actors.append(known)
        negatives.extend("DECLARED_COMPROMISED_CUSTODIAN:" + a
                         for a in known & compromised)
    negatives.extend("DECLARED_SHARED_CUSTODIAN:" + a
                     for a in declared_actors[0] & declared_actors[1])
    if any(h.status != "MATCH" for h in holders):
        return unknown("SNAPSHOT_HOLDER_NOT_ESTABLISHED_FOR_BOTH", holders, negatives)

    support = tuple(sorted({e for h in holders for e in h.support}))
    if affected:
        finding = legacy.Finding("COMPROMISED_BY_SCENARIO",
                                 "COMPROMISED_IN_SCOPE_CUSTODY_ACTOR", tuple(sorted(affected)))
    elif shared:
        finding = legacy.Finding("COMMON_CONTROL_DETECTED",
                                 "SHARED_CUSTODY_ACTOR", tuple(sorted(shared)))
    elif control.administrative_separation.status != "LAB_CONDITIONALLY_SEPARATE":
        finding = control.administrative_separation
    else:
        finding = legacy.Finding("LAB_CONDITIONALLY_SEPARATE",
                                 "BOTH_EXCLUSIVE_SNAPSHOT_CHAINS_SEPARATE", support)
    return SnapshotReport(old, snapshot_sequence, holders, finding, tuple(sorted(set(negatives))))
