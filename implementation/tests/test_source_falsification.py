"""Public author-built worlds. World labels never enter the compared methods."""
from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path

from research import source_falsification as lab
from test_witness_provenance_experiment import baseline, edge, node, edit, no_edge, replace_edge
from test_ario_source_version_semantics import alias_case


def worlds():
    c = baseline()
    common = baseline(shared_source=True)
    chain = c
    parent = "source-a"
    for i in range(3):
        name = f"summary-{i}"
        chain = edit(chain, nodes=chain.graph.nodes + (node(name, "SOURCE", object_identity=name),),
                     edges=chain.graph.edges + (edge(f"hop-{i}", name, parent, "DERIVED_FROM"),))
        parent = name
    chain = replace_edge(chain, "source-link-b", target=parent)
    repeat = chain
    for i in range(10):
        mirror = f"mirror-{i}"
        repeat = edit(repeat,
                      nodes=repeat.graph.nodes + (node(mirror, "SOURCE", object_identity=mirror),),
                      edges=repeat.graph.edges + (
                          edge(f"read-{i}", "capture-b", mirror, "DERIVED_FROM"),
                          edge(f"copy-{i}", mirror, parent, "DERIVED_FROM")))

    unrelated = replace(node("unrelated", "SOURCE", object_identity="SIDE"), origin=lab.p.SELF)
    return [
        ("distinct", lab.I, c), ("direct_copy", lab.D, common),
        ("three_summaries", lab.D, chain), ("ten_repetitions", lab.D, repeat),
        ("distributed_alias", lab.D, alias_case()),
        ("hidden_shared_parent", lab.D, c),
        ("distorted_link_reported_complete", lab.D, replace_edge(common, "source-link-b", target="source-b")),
        ("origin_removed", lab.D, no_edge(common, "source-link-b")),
        ("independent_incomplete", lab.I, replace(c, complete_source_surface=False)),
        ("shared_incomplete", lab.D, replace(common, complete_source_surface=False)),
        ("unrelated_untrusted_node", lab.I, edit(c, nodes=c.graph.nodes + (unrelated,))),
        ("self_declared_graph", lab.I, replace(c, graph=replace(c.graph, origin=lab.p.CANDIDATE))),
        ("changed_real_origin", lab.I, replace_edge(common, "source-link-b", target="source-b")),
    ]


def observations():
    rows = {}
    gold = {}
    for k, truth, case in worlds():
        wire = asdict(case)
        digest = hashlib.sha256(json.dumps(wire, sort_keys=True).encode()).hexdigest()
        rows[k] = {"graph_sha256": digest, **lab.predict(lab.decode_case(wire))}
        gold[k] = truth
    results = {k: {m: v for m, v in r.items() if m != "graph_sha256"} for k, r in rows.items()}
    return {"observations": rows, "world_labels": gold, "scores": lab.score(results, gold)}


def test_public_predictions_and_failure_register():
    measured = observations()
    archive = Path(__file__).with_name("fixtures") / "source_falsification_public.json"
    assert measured == json.loads(archive.read_text(encoding="utf-8"))
    rows = measured["observations"]
    assert rows["distinct"] == rows["hidden_shared_parent"]
    assert rows["distributed_alias"]["ario_v01"] == lab.I
    assert rows["distributed_alias"]["ario_v02"] == lab.D
    assert rows["unrelated_untrusted_node"]["ario_v02"] == lab.U
    assert rows["unrelated_untrusted_node"]["version_closure"] == lab.I
    assert rows["three_summaries"]["ario_v02"] == rows["ten_repetitions"]["ario_v02"] == lab.D


def test_blind_file_and_commitment_roundtrip(tmp_path, monkeypatch, capsys):
    import sys
    import pytest
    graphs = tmp_path / "graphs.json"
    labels = tmp_path / "labels.json"
    frozen = tmp_path / "predictions.json"
    graphs.write_text(json.dumps({"X": asdict(baseline())}), encoding="utf-8")
    labels.write_bytes(b'{"X":"distinct"}')
    commitment = lab.digest(labels.read_bytes())
    monkeypatch.setattr(sys, "argv", ["comparison", str(graphs)])
    lab.main()
    frozen.write_text(capsys.readouterr().out, encoding="utf-8")
    sys.argv.extend(["--score-labels", str(labels), "--sealed-predictions", str(frozen),
                     "--label-sha256", commitment])
    lab.main()
    assert json.loads(capsys.readouterr().out)["scores"]["ario_v02"]["correct_calls"] == 1
    labels.write_bytes(b'{"X":"dependent"}')
    with pytest.raises(SystemExit):
        lab.main()


def test_source_loss_and_content_distortion_are_different_observations(tmp_path):
    import pytest
    from crypto.ario_file_aead_v1 import LocalIntegrityBaseline, Refuse
    source = tmp_path / "synthetic-page"
    source.write_bytes(b"Author observed A.")
    baseline_ref = LocalIntegrityBaseline.capture(source)
    source.write_bytes(b"Author observed B.")
    with pytest.raises(Refuse, match="SAME_SIZE_BYTES_MUTATED"):
        baseline_ref.verify_before_append(source)
    assert baseline_ref.content_sha256 == hashlib.sha256(b"Author observed A.").hexdigest()
    source.unlink()
    with pytest.raises(FileNotFoundError):
        LocalIntegrityBaseline.capture(source)


def test_historical_blind_runner_positive_offline(tmp_path):
    import subprocess
    import sys
    root = Path(__file__).resolve().parents[2]
    historical = root / "Resources" / "TB003_SNAPSHOT_HOLDOUT_2026-11-13"
    # Historical evaluator is pinned to Git blob bytes, including line endings.
    source = tmp_path / "pinned.py"
    source.write_bytes(subprocess.check_output(
        ["git", "show", "HEAD:implementation/witness_provenance_experiment.py"], cwd=root))
    output = subprocess.check_output(
        [sys.executable, str(historical / "blind_runner.py"), str(historical / "public_controls.json"),
         "--source-file", str(source)], cwd=root)
    result = json.loads(output)
    assert result["num_cases"] == 18
    clean, = [r for r in result["predictions"] if r["case_id"] == "D01_clean"]
    assert clean == {"case_id": "D01_clean", "custody_A": "LAB_CHAIN_PRESENT",
                     "admin": "LAB_CONDITIONALLY_SEPARATE", "source": "LAB_CONDITIONALLY_DISTINCT",
                     "capture_order": "LAB_BEFORE_MUTATION", "evidence_admission": "NOT_EVALUATED",
                     "historical_event_truth": "UNKNOWN"}
