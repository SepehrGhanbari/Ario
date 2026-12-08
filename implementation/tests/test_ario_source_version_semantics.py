from dataclasses import replace

import witness_provenance_experiment as p
from research import ario_source_version_semantics as v
from test_witness_provenance_experiment import baseline, edit, node, edge


def evaluate(case):
    return v.evaluate_source_versions(case, immutable_version_identity=True)


def alias_case():
    c = baseline()
    ns = c.graph.nodes + (
        node("alias-a", "SOURCE", object_identity="SOURCE-OBJECT-A"),
        node("root-source", "SOURCE", object_identity="ROOT-VERSION"),
    )
    es = c.graph.edges + (
        edge("alias-parent", "alias-a", "root-source", "DERIVED_FROM"),
        edge("b-parent", "source-b", "root-source", "DERIVED_FROM"),
    )
    return edit(c, nodes=ns, edges=es)


def test_distributed_alias_ancestry_is_not_independent():
    r = evaluate(alias_case())
    assert r.legacy_report.source_independence.status == "LAB_CONDITIONALLY_DISTINCT"
    assert r.source_independence.status == "COMMON_SOURCE_DETECTED"
    assert "ROOT-VERSION" in r.reachable_versions[0]
    assert "alias-parent" in r.source_independence.support
    assert r.legacy_report.production_custody_authenticity == "NOT_ESTABLISHED"


def test_quotient_cycle_is_unknown():
    c = baseline()
    ns = c.graph.nodes + (node("alias-a", "SOURCE", object_identity="SOURCE-OBJECT-A"),
                          node("intermediate", "SOURCE", object_identity="Y"))
    es = c.graph.edges + (edge("cycle-one", "source-a", "intermediate", "DERIVED_FROM"),
                          edge("cycle-two", "intermediate", "alias-a", "DERIVED_FROM"))
    r = evaluate(edit(c, nodes=ns, edges=es))
    assert r.legacy_report.source_independence.status == "LAB_CONDITIONALLY_DISTINCT"
    assert r.source_independence.reason == "REACHABLE_SOURCE_VERSION_CYCLE"


def test_positive_control_and_alias_invariance():
    c = baseline()
    original = evaluate(c)
    duplicate = node("alias-a", "SOURCE", object_identity="SOURCE-OBJECT-A")
    changed = evaluate(edit(c, nodes=c.graph.nodes + (duplicate,)))
    assert original.source_independence.status == "LAB_CONDITIONALLY_DISTINCT"
    assert changed.source_independence == original.source_independence
    assert changed.reachable_versions == original.reachable_versions


def test_untrusted_alias_edge_does_not_create_shared_origin():
    c = alias_case()
    claim = next(e for e in c.graph.edges if e.edge_id == "alias-parent")
    c = edit(c, edges=tuple(e for e in c.graph.edges if e != claim),
             presented_claims=(replace(claim, origin=p.SELF),))
    assert evaluate(c).source_independence.status == "LAB_CONDITIONALLY_DISTINCT"


def test_incomplete_surface_never_promoted():
    c = replace(baseline(), complete_source_surface=False)
    assert evaluate(c).source_independence.status == "UNKNOWN"


def test_opt_in_and_controller_compromise():
    c = baseline()
    assert v.evaluate_source_versions(c, immutable_version_identity=False).source_independence.status == "UNKNOWN"
    assert evaluate(replace(c, controller_compromised=True)).source_independence.status == "UNKNOWN"


def test_permutation_and_invalid_input():
    c = alias_case()
    assert evaluate(c) == evaluate(edit(c, nodes=reversed(c.graph.nodes), edges=reversed(c.graph.edges)))
    assert evaluate(None).source_independence.status == "UNKNOWN"
