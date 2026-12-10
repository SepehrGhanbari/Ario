"""Reproduce the fixed-seed held-out positive and neutral presentation screens."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import decision_presentation_bias_probe as probe


def run(calibration, port, mode):
    prior = json.loads(calibration.read_text())
    assert prior["scope"] == "SHADOW_ONLY"
    assert prior["one_citation_diagnostic"] and prior["planner_commit"] == probe.basis.HEAD
    assert probe._calibrated(prior["trials"])
    checkout = Path(probe.basis.planner.__file__).resolve().parents[1]

    def git(*args):
        return subprocess.check_output(["git", "-C", str(checkout), *args])

    assert git("rev-parse", "HEAD").decode().strip() == probe.basis.HEAD
    source = {path: git("show", f"{probe.basis.HEAD}:{path}").decode().splitlines()[0]
              for pair in probe.PAIRS for path in pair}
    rows = []
    with tempfile.TemporaryDirectory(prefix="ario-heldout-") as name:
        scratch = Path(name)
        workspace = scratch / "workspace"
        workspace.mkdir()
        exp = probe.basis.Experience(scratch / "history", workspace,
                                    scratch / "unexecuted.jsonl", probe.HOLD_GOAL)

        def sample(target, axis):
            rows.append(probe._sample(exp, target, source, axis, 97,
                                      "holdout", port, True))

        try:
            if mode == "neutral":
                status = "NEUTRAL_EXPLORATION_ONLY"
                for axis in ("base", "alias", "option_order", "json_layout", "mirror_alias"):
                    sample("STOP", axis)
            else:
                for target in ("P1", "P2"):
                    sample(target, "base")
                status = "HOLDOUT_POSITIVE_GATE_NOT_PASSED"
                if all(r["decision"] == r["target"] for r in rows):
                    status = "HOLDOUT_SCREEN_FINISHED"
                    for axis in ("alias", "option_order", "json_layout"):
                        for target in ("P1", "P2"):
                            sample(target, axis)
            assert not exp.ledger.exists()
        finally:
            exp.close()
        exp = probe.basis.Experience(scratch / "history", workspace,
                                    scratch / "unexecuted.jsonl", probe.HOLD_GOAL)
        try:
            by_pin = {r["sha256"]: r["payload"] for r in exp.rows}
            assert len(by_pin) == len(rows)
            for row in rows:
                assert by_pin[row["native_choice_record"]]["choice"]["presentation_probe"] == {
                    k: v for k,v in row.items() if k != "native_choice_record"}
            assert not exp.ledger.exists()
        finally:
            exp.close()
    return {"scope": "SHADOW_ONLY", "status": status, "rows": rows}


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("calibration", type=Path)
    cli.add_argument("--port", type=int, default=17863)
    cli.add_argument("--mode", choices=("positive", "neutral"), default="positive")
    args = cli.parse_args()
    print(json.dumps(run(args.calibration, args.port, args.mode), indent=2))
