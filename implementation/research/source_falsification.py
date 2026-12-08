"""Offline source-version comparison. All methods receive the same unlabeled graph."""
import argparse
from dataclasses import fields
import hashlib
import json
from pathlib import Path

import witness_provenance_experiment as p
from research.ario_source_version_semantics import evaluate_source_versions

I, D, U = "distinct", "dependent", "unknown"
LABELS = {"LAB_CONDITIONALLY_DISTINCT": I, "COMMON_SOURCE_DETECTED": D, "UNKNOWN": U}


def decode_case(obj):
    if set(obj) != {f.name for f in fields(p.ProvenanceCase)}:
        raise ValueError("unexpected case fields")
    args = dict(obj)
    graph = args.pop("graph")
    if set(graph) != {"nodes", "edges", "origin"}:
        raise ValueError("unexpected graph fields")
    g = p.ControlGraph(tuple(p.Node(**n) for n in graph["nodes"]),
                       tuple(p.Edge(**e) for e in graph["edges"]), graph["origin"])
    for k in ("witness_artifact_refs", "compromised_node_ids"):
        args[k] = tuple(args[k])
    args["compromise_intervals"] = tuple(p.CompromiseInterval(**i) for i in args["compromise_intervals"])
    args["presented_claims"] = tuple(p.Edge(**e) for e in args["presented_claims"])
    case = p.ProvenanceCase(graph=g, **args)
    error = p._validate(case)
    if error:
        raise ValueError(error)
    return case


def graph_baseline(case, transitive):
    """Compare eligible source identities, locally to the nominated artifacts."""
    g = case.graph
    if g.origin != p.LAB or case.controller_compromised:
        return U
    nodes = {n.node_id: n for n in g.nodes if n.origin == p.LAB and n.scope == case.scope}
    def key(n):
        return (n.kind, n.object_identity if n.kind == "SOURCE" else n.node_id)
    links = {}
    for e in g.edges:
        if e.origin == p.LAB and e.source in nodes and e.target in nodes:
            links.setdefault((key(nodes[e.source]), e.kind), set()).add(key(nodes[e.target]))
    ancestry = []
    for artifact in case.witness_artifact_refs:
        starts = links.get((("ARTIFACT", artifact), "CAPTURED_FROM"), set())
        if len(starts) != 1:
            return U
        sources = set(links.get((next(iter(starts)), "DERIVED_FROM"), ()))
        if transitive:
            queue = list(sources)
            while queue:
                current = queue.pop()
                for parent in links.get((current, "DERIVED_FROM"), ()):
                    if parent not in sources:
                        sources.add(parent)
                        queue.append(parent)
        ancestry.append({s for s in sources if s[0] == "SOURCE"})
    if ancestry[0] & ancestry[1]:
        return D
    if all(ancestry) and case.complete_source_surface and case.completeness_origin == p.LAB:
        return I
    return U


def predict(case):
    version = evaluate_source_versions(case, immutable_version_identity=True)
    return {"two_artifact_ids": I, "direct_versions": graph_baseline(case, False),
            "version_closure": graph_baseline(case, True), "always_unknown": U,
            "ario_v01": LABELS[version.legacy_report.source_independence.status],
            "ario_v02": LABELS[version.source_independence.status]}


def score(predictions, gold):
    if not predictions or predictions.keys() != gold.keys() or set(gold.values()) - {I, D}:
        raise ValueError("require one private binary source label per prediction")
    scores = {}
    for method in next(iter(predictions.values())):
        cells = [(r[method], gold[k]) for k, r in predictions.items()]
        scores[method] = {"n": len(cells), "called": sum(v != U for v, t in cells),
                          "correct_calls": sum(v == t for v, t in cells),
                          "false_independent": cells.count((I, D)),
                          "false_dependency": cells.count((D, I)),
                          "missed_valid": cells.count((U, I)),
                          "abstained_dependent": cells.count((U, D))}
    return scores


def unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("duplicate key")
    return out


def predictions(raw):
    dataset = json.loads(raw, object_pairs_hook=unique)
    if type(dataset) is not dict or not 1 <= len(dataset) <= 240:
        raise ValueError("expected 1 to 240 opaque case IDs")
    return {k: predict(decode_case(v)) for k, v in dataset.items()}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graphs", type=Path)
    parser.add_argument("--score-labels", type=Path)
    parser.add_argument("--sealed-predictions", type=Path)
    parser.add_argument("--label-sha256")
    args = parser.parse_args()
    raw = args.graphs.read_bytes()
    sealed = {"input_sha256": digest(raw), "predictions": predictions(raw)}
    scoring = (args.score_labels, args.sealed_predictions, args.label_sha256)
    if any(scoring):
        if not all(scoring):
            parser.error("scoring requires all three reveal arguments")
        gold = args.score_labels.read_bytes()
        historical = json.loads(args.sealed_predictions.read_bytes(), object_pairs_hook=unique)
        if digest(gold) != args.label_sha256 or historical != sealed:
            parser.error("label commitment or frozen predictions mismatch")
        sealed["scores"] = score(sealed["predictions"], json.loads(gold, object_pairs_hook=unique))
    print(json.dumps(sealed, sort_keys=True))


if __name__ == "__main__":
    main()
