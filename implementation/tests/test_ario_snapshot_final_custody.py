"""Reuse original #199 public controls; extend both-witness graph behavior."""
import json
from pathlib import Path
from dataclasses import replace

import pytest
import witness_provenance_experiment as p
from research import ario_snapshot_final_custody as v
from test_witness_provenance_experiment import baseline, edit, node, edge

def make_case(p, item):
    lab, scope = p.LAB, "SNAPSHOT-RESEARCH-ONLY"
    def n(id_, kind, **kw):
        return p.Node(id_, kind, scope, lab, "challenge-steward", **kw)
    def e(id_, src, dst, kind, origin=lab, **kw):
        return p.Edge(id_, src, dst, kind, origin, "challenge-steward", **kw)
    people = {"P1", "P2", "P3", "P4", "P5", item["capture"]["custodian"], item["declared_holder"]}
    people.update(item.get("compromised_custodians", []))
    for move in item["transfers"]:
        people.add(move["from"])
        people.add(move["to"])
    if len(people) > 12:
        raise ValueError("TOO_MANY_CUSTODIANS")
    nodes = [
        n("A", "ARTIFACT"), n("B", "ARTIFACT"),
        n("CAPA", "CAPTURE", capture_sequence=item["capture"]["sequence"],
          capture_custodian=item["capture"]["custodian"]),
        n("CAPB", "CAPTURE", capture_sequence=0, capture_custodian="P2"),
        n("DA", "STORAGE_DOMAIN", object_identity="disk-a"),
        n("DB", "STORAGE_DOMAIN",
          object_identity="disk-a" if item["shared_storage"] else "disk-b"),
        n("SA", "SOURCE", object_identity="source-a"),
        n("SB", "SOURCE",
          object_identity="source-a" if item["common_source"] else "source-b"),
        n("CTRL", "CONTROL_PRINCIPAL")
    ]
    nodes.extend(n(x, "CUSTODIAN") for x in sorted(people))
    edges = [
        e("capture-A", "A", "CAPA", "CAPTURED_FROM"),
        e("capture-B", "B", "CAPB", "CAPTURED_FROM"),
        e("held-A", "A", item["declared_holder"], "HELD_BY"),
        e("held-B", "B", "P2", "HELD_BY"),
        e("stored-A", "A", "DA", "STORED_AT"),
        e("stored-B", "B", "DB", "STORED_AT"),
        e("source-A", "CAPA", "SA", "DERIVED_FROM"),
        e("source-B", "CAPB", "SB", "DERIVED_FROM")
    ]
    for i, move in enumerate(item["transfers"]):
        origin = lab if move["origin"] == "LAB" else p.SELF
        edges.append(e("transfer-" + str(i), move["from"], move["to"], "TRANSFERRED_TO",
                       origin=origin, subject_artifact_ref="A", sequence=move["sequence"]))
    if item["common_control"]:
        edges.extend([e("ctrl-A", "CTRL", "DA", "CAN_WRITE"),
                      e("ctrl-B", "CTRL", "DB", "CAN_WRITE")])
    return p.ProvenanceCase(
        p.ControlGraph(tuple(nodes), tuple(edges)), scope, ("A", "B"),
        item["complete_control_surface"], item["complete_source_surface"], lab,
        mutation_sequence=item["snapshot_sequence"],
        compromised_node_ids=tuple(item.get("compromised_custodians", []))
    )

expected = {
    "D01_clean": ("MATCH","LAB_CONDITIONALLY_SEPARATE","LAB_CONDITIONALLY_DISTINCT"),
    "D02_departure_mismatch": ("MISMATCH","UNKNOWN","LAB_CONDITIONALLY_DISTINCT"),
    "D03_departure_compromised_offpath": ("MISMATCH","UNKNOWN","LAB_CONDITIONALLY_DISTINCT"),
    "D04_valid_to_P3": ("MATCH","LAB_CONDITIONALLY_SEPARATE","LAB_CONDITIONALLY_DISTINCT"),
    "D05_to_P3_compromised": ("MATCH","COMPROMISED_BY_SCENARIO","LAB_CONDITIONALLY_DISTINCT"),
    "D06_forward_past_declared_P3": ("MISMATCH","UNKNOWN","LAB_CONDITIONALLY_DISTINCT"),
    "D07_forward_P4_compromised": ("MATCH","COMPROMISED_BY_SCENARIO","LAB_CONDITIONALLY_DISTINCT"),
    "D08_missing_required_transfer": ("MISMATCH","UNKNOWN","LAB_CONDITIONALLY_DISTINCT"),
    "D09_disconnected_second_transfer": ("UNKNOWN","UNKNOWN","LAB_CONDITIONALLY_DISTINCT"),
    "D10_ambiguous_same_time": ("UNKNOWN","UNKNOWN","LAB_CONDITIONALLY_DISTINCT"),
    "D11_self_declared_transfer": ("UNKNOWN","UNKNOWN","LAB_CONDITIONALLY_DISTINCT"),
    "D12_common_control": ("MATCH","COMMON_CONTROL_DETECTED","LAB_CONDITIONALLY_DISTINCT"),
    "D13_common_source": ("MATCH","LAB_CONDITIONALLY_SEPARATE","COMMON_SOURCE_DETECTED"),
    "D14_shared_storage": ("MATCH","COMMON_CONTROL_DETECTED","LAB_CONDITIONALLY_DISTINCT"),
    "D15_incomplete_control": ("MATCH","UNKNOWN","LAB_CONDITIONALLY_DISTINCT"),
    "D16_incomplete_transfer": ("UNKNOWN","UNKNOWN","LAB_CONDITIONALLY_DISTINCT"),
    "D17_after_snapshot": ("MATCH","LAB_CONDITIONALLY_SEPARATE","LAB_CONDITIONALLY_DISTINCT"),
    "D18_compromised_second_witness": ("MATCH","COMPROMISED_BY_SCENARIO","LAB_CONDITIONALLY_DISTINCT"),
}
DATA = json.loads((Path(__file__).parent / "fixtures" / "tb003_snapshot_public_controls_v01.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("item", DATA["cases"], ids=lambda x: x["case_id"])
def test_historical_public_holder_and_custody_controls(item):
    case = make_case(p, item)
    result = v.evaluate_snapshot(case, snapshot_sequence=item["snapshot_sequence"],
        complete_transfer_surface=item["complete_transfer_surface"], exclusive_token=True)
    assert (result.holders[0].status, result.chain_independence.status) == expected[item["case_id"]][:2]
    assert result.legacy_report == p.evaluate_provenance(case)
    assert result.transfer_surface_authentication == "NOT_ESTABLISHED"


def evaluate(case, time=10, complete=True, exclusive=True):
    return v.evaluate_snapshot(case, snapshot_sequence=time,
        complete_transfer_surface=complete, exclusive_token=exclusive)


def test_both_witnesses_are_dynamic():
    c = baseline()
    c = edit(c, nodes=c.graph.nodes + (node("next-b", "CUSTODIAN"),),
             edges=c.graph.edges + (edge("next-transfer", "holder-b", "next-b",
                  "TRANSFERRED_TO", subject_artifact_ref="artifact-b", sequence=8),))
    r = evaluate(c)
    assert r.holders[0].status == "MATCH"
    assert r.holders[1].status == "MISMATCH"
    assert r.holders[1].final_holder == "next-b"
    assert r.chain_independence.status == "UNKNOWN"
    assert evaluate(c, time=7).chain_independence.status == "LAB_CONDITIONALLY_SEPARATE"
    c = edit(c, edges=tuple(replace(e, target="next-b") if e.edge_id == "holder-link-b" else e
                           for e in c.graph.edges))
    r = evaluate(c)
    assert r.holders[1].status == "MATCH"
    assert r.chain_independence.status == "LAB_CONDITIONALLY_SEPARATE"
    assert evaluate(replace(c, compromised_node_ids=("holder-b",))).chain_independence.status == "COMPROMISED_BY_SCENARIO"


def test_shared_historical_custodian_detected_even_with_distinct_endpoints():
    c = baseline()
    ns = tuple(replace(n, capture_custodian="origin-a") if n.node_id == "capture-b" else n for n in c.graph.nodes)
    es = tuple(replace(e, source="origin-a") if e.edge_id == "transfer-b" else e for e in c.graph.edges)
    assert evaluate(edit(c, nodes=ns, edges=es)).chain_independence.reason == "SHARED_CUSTODY_ACTOR"


def test_future_event_does_not_change_holder_and_permutation_is_invariant():
    c = baseline()
    e = edge("future", "holder-b", "origin-b", "TRANSFERRED_TO",
             subject_artifact_ref="artifact-b", sequence=11)
    changed = edit(c, edges=c.graph.edges + (e,))
    r = evaluate(changed)
    assert r.holders == evaluate(c).holders
    assert r.chain_independence == evaluate(c).chain_independence
    assert r == evaluate(edit(changed, nodes=reversed(changed.graph.nodes), edges=reversed(changed.graph.edges)))
    assert evaluate(changed, time=11).holders[1].status == "UNKNOWN"


def test_no_positive_on_missing_transfer_surface_or_nonexclusive_semantics():
    assert evaluate(baseline(), complete=False).chain_independence.status == "UNKNOWN"
    assert evaluate(baseline(), exclusive=False).chain_independence.status == "UNKNOWN"
    assert evaluate(baseline(), time=True).chain_independence.status == "UNKNOWN"
    assert evaluate(None).chain_independence.status == "UNKNOWN"


def test_negative_facts_preserved_despite_mismatch():
    c = baseline(shared_admin=True)
    c = edit(c, nodes=c.graph.nodes + (node("next-b", "CUSTODIAN"),),
        edges=c.graph.edges + (edge("departure", "holder-b", "next-b",
        "TRANSFERRED_TO", subject_artifact_ref="artifact-b", sequence=7),),
        compromised_node_ids=("next-b",))
    r = evaluate(c)
    assert r.chain_independence.status == "UNKNOWN"
    assert "DECLARED_COMMON_CONTROL" in r.observed_negatives
    assert "DECLARED_COMPROMISED_CUSTODIAN:next-b" in r.observed_negatives


def test_untrusted_transfer_not_silently_discarded():
    c = baseline()
    e = replace(edge("untrusted", "holder-b", "origin-b", "TRANSFERRED_TO",
                     subject_artifact_ref="artifact-b", sequence=7), origin=p.SELF)
    assert evaluate(edit(c, edges=c.graph.edges + (e,))).holders[1].status == "UNKNOWN"


def test_known_initial_compromise_survives_unsupported_transfer():
    c = baseline()
    c = edit(c, edges=tuple(replace(e, origin=p.SELF) if e.edge_id == "transfer-b" else e
                            for e in c.graph.edges), compromised_node_ids=("origin-b",))
    r = evaluate(c)
    assert r.holders[1].status == "UNKNOWN"
    assert "DECLARED_COMPROMISED_CUSTODIAN:origin-b" in r.observed_negatives


def test_known_shared_capture_survives_unsupported_transfer():
    c = baseline()
    ns = tuple(replace(n, capture_custodian="origin-a") if n.node_id == "capture-b" else n for n in c.graph.nodes)
    es = tuple(replace(e, source="origin-a", origin=p.SELF) if e.edge_id == "transfer-b" else e for e in c.graph.edges)
    r = evaluate(edit(c, nodes=ns, edges=es))
    assert r.holders[1].status == "UNKNOWN"
    assert "DECLARED_SHARED_CUSTODIAN:origin-a" in r.observed_negatives
