"""TB-003 v0.2 explicit immutable-source-version interpretation.
Retains v0.1 report; no authority or historical authentication is introduced.
"""
from dataclasses import dataclass

import witness_provenance_experiment as legacy

PROFILE = "ARIO-TB003-SOURCE-VERSION-0.2"


@dataclass(frozen=True)
class SourceVersionReport:
    legacy_report: legacy.ProvenanceReport
    source_independence: legacy.Finding
    reachable_versions: tuple[tuple[str, ...], ...] = ()
    profile: str = PROFILE


def evaluate_source_versions(case, *, immutable_version_identity: bool):
    """Opt in to interpreting SOURCE object_identity as one immutable version."""
    old = legacy.evaluate_provenance(case)

    def result(status, reason, support=(), versions=()):
        return SourceVersionReport(
            old, legacy.Finding(status, reason, tuple(sorted(set(support)))), versions
        )

    if immutable_version_identity is not True:
        return result("UNKNOWN", "IMMUTABLE_VERSION_IDENTITY_NOT_DECLARED")
    if legacy._validate(case) is not None:
        return result("UNKNOWN", "INVALID_LEGACY_CASE")
    nodes = {n.node_id: n for n in case.graph.nodes}
    if (case.graph.origin != legacy.LAB or case.controller_compromised
            or any(n.scope != case.scope for n in nodes.values())):
        return result("UNKNOWN", "UNTRUSTED_SOURCE_GRAPH_OR_SCOPE")

    # Identity quotient: all eligible labels for one immutable source version
    # contribute their outgoing ancestry, without merging CAPTURE identities.
    def key(node_id):
        n = nodes[node_id]
        return (n.kind, n.object_identity if n.kind == "SOURCE" else node_id)

    eligible = [e for e in case.graph.edges
                if e.origin == legacy.LAB
                and nodes[e.source].origin == legacy.LAB
                and nodes[e.target].origin == legacy.LAB]
    adjacency = {}
    for e in eligible:
        if e.kind == "DERIVED_FROM":
            adjacency.setdefault(key(e.source), []).append((key(e.target), e.edge_id))

    versions = []
    support = set()
    cycle = False
    for artifact in case.witness_artifact_refs:
        captures = [e for e in eligible if e.kind == "CAPTURED_FROM" and e.source == artifact]
        if len(captures) != 1:
            return result("UNKNOWN", "MISSING_OR_AMBIGUOUS_CAPTURE")
        support.add(captures[0].edge_id)
        seen, active = set(), set()

        def visit(at):
            nonlocal cycle
            if at in active:
                cycle = True
                return
            if at in seen:
                return
            active.add(at)
            for child, edge_id in sorted(adjacency.get(at, ())):
                support.add(edge_id)
                visit(child)
            active.remove(at)
            seen.add(at)

        visit(key(captures[0].target))
        versions.append(tuple(sorted(value for kind, value in seen if kind == "SOURCE")))

    reachable = tuple(versions)
    if cycle:
        return result("UNKNOWN", "REACHABLE_SOURCE_VERSION_CYCLE", support, reachable)
    shared = set(versions[0]) & set(versions[1])
    if shared:
        return result("COMMON_SOURCE_DETECTED", "SHARED_IMMUTABLE_SOURCE_VERSION",
                      support | shared, reachable)
    # Do not promote a legacy UNKNOWN from incomplete provenance to positive.
    if (old.source_independence.status != "LAB_CONDITIONALLY_DISTINCT"
            or not all(versions)):
        return result("UNKNOWN", "LEGACY_POSITIVE_PRECONDITIONS_NOT_MET", support, reachable)
    return result("LAB_CONDITIONALLY_DISTINCT", "DISJOINT_SOURCE_VERSION_ANCESTRY",
                  support, reachable)
