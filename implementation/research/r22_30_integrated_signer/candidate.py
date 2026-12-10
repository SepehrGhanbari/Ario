"""One disposable signer operation with an explicit human release and IMC readback."""
import argparse
from contextlib import contextmanager, nullcontext
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "v5"))
import candidate_archive as archive
import decision_ballot as ballot
from epoch_transition import canonical, need, sha
from cryptography.exceptions import InvalidSignature


@contextmanager
def effect_guard(directory, expected_review):
    from run_integrated import locked
    with locked(directory):
        need(not (directory / "STOP").exists(), "HUMAN_STOP")
        check_review(directory, expected_review)
        # A concurrent stop either precedes this marker or reports a possible effect.
        archive.write_new(directory / "sign-entered", b"TEST_ONLY\n")
        yield


def check_review(directory, expected):
    retained = ballot.read_bounded_regular(directory / "review.json", len(expected))
    need(retained == expected, "REVIEW_CHANGED")


def stop(directory):
    from run_integrated import locked
    with locked(directory):
        need(not (directory / "sign-entered").exists(), "SIGN_ALREADY_ENTERED")
        (directory / "STOP").touch(exist_ok=True)
    return dict(status="STOPPED", **archive.LIMITS)


def run(directory, bridge, *, model=None, manifest=None, ask=input):
    from disposable_enrollment import disposable_session
    from synthetic_decision import sample_workspace, model_transport
    from unittest.mock import patch

    # Atomic one-operation scope. A failed, stopped or uncertain run cannot be reopened for signing.
    directory.mkdir(mode=0o700)
    archive.write_new(directory / "lock", b"")
    with sample_workspace() as (workspace, fixture_manifest):
        synthetic = model is None
        name = "synthetic" if synthetic else model
        source = fixture_manifest if synthetic else manifest
        pins = ballot.local_pins(name, source)
        runtime = ballot.DisposableDecision(name, source, pins)
        with disposable_session(bridge, runtime.public, pins) as case:
            journal = case.journal
            floor = journal.read()[0]["floor"]
            need(not (directory / "STOP").exists(), "HUMAN_STOP")
            transport = patch.object(ballot.planner, "_open_local_ollama", side_effect=model_transport) if synthetic else nullcontext()
            with transport:
                statement, vote, inputs = runtime.decide("Review the bounded source and test pair; you may stop.",
                                                        workspace, journal.identity, floor)
            preview = dict(statement=statement, ario_vote=vote, environment=pins, floor=floor,
                           report=inputs[0].decode(), ledger=inputs[1].decode(), ballot=inputs[2].decode())
            review = canonical(preview)
            archive.write_new(directory / "review.json", review)
            digest = sha(canonical(statement))
            print(f"Review {directory / 'review.json'}\nTEST_ONLY receipt, generation {statement['generation']}, model {name}.", flush=True)
            need(not (directory / "STOP").exists(), "HUMAN_STOP")
            if ask(f"Type APPROVE {digest} to authorize this receipt, or STOP:\n") != f"APPROVE {digest}":
                stop(directory)
                raise ValueError("HUMAN_STOP")
            check_review(directory, review)
            proposal = case.proofs_for(statement, ario_vote=vote)
            try:
                need(not (directory / "STOP").exists(), "HUMAN_STOP")
                receipt = journal.submit(proposal, case.custodian, planner_inputs=inputs,
                                         effect_guard=lambda: effect_guard(directory, review))
                state, _, records = journal.read()
                need(state["floor"]["head"] == sha(receipt), "SIGNER_HEAD")
                # The existing journal returns an exact retry before entering the effect guard.
                need(journal.submit(proposal, case.custodian, planner_inputs=inputs,
                                    effect_guard=lambda: effect_guard(directory, review)) == receipt, "REPLAY_RECEIPT")
            finally:
                archive.write_new(directory / "journal.jsonl", journal.path.read_bytes())
            reserved, = [r["body"]["committed_at"] for r in records if r["body"]["event"]["type"] == "OPERATION_RESERVED"]
            data = dict(limits=archive.LIMITS, identity=journal.identity, environment=pins, role_pins=journal.pins,
                        floor=floor, reserved_at=reserved, authorization=proposal, receipt=json.loads(receipt),
                        report=preview["report"], ledger=preview["ledger"], ballot=preview["ballot"])
    raw = canonical(data)
    evidence_pin = sha(raw)
    archive.verify_evidence(raw, evidence_pin)
    archive.write_new(directory / "evidence.json", raw)
    print(f"EVIDENCE_SHA256={evidence_pin}", flush=True)
    checkpoint = archive.archive(directory / "imc", raw, evidence_pin)
    print(f"IMC_CHECKPOINT={checkpoint}", flush=True)
    _, result = archive.recover(directory / "imc", checkpoint, evidence_pin)
    archive.write_new(directory / "result.json", canonical(result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    start = commands.add_parser("run")
    start.add_argument("directory", type=Path)
    start.add_argument("--bridge", required=True, type=Path)
    mode = start.add_mutually_exclusive_group(required=True)
    mode.add_argument("--synthetic", action="store_true")
    mode.add_argument("--model")
    start.add_argument("--manifest", type=Path)
    halt = commands.add_parser("stop")
    halt.add_argument("directory", type=Path)
    read = commands.add_parser("recover")
    read.add_argument("directory", type=Path, help="IMC archive directory")
    read.add_argument("checkpoint")
    read.add_argument("evidence_sha256")
    read.add_argument("destination", type=Path, help="new file for the exact recovered evidence")
    args = parser.parse_args()
    if args.action == "run" and bool(args.model) != bool(args.manifest):
        parser.error("--model and --manifest must be supplied together")
    try:
        if args.action == "recover":
            raw, result = archive.recover(args.directory.absolute(), args.checkpoint, args.evidence_sha256)
            archive.write_new(args.destination, raw)
        else:
            need(sys.platform == "linux", "USE_DISPOSABLE_LINUX_SIMULATOR")
            if args.action == "stop":
                result = stop(args.directory)
            else:
                need(os.geteuid() == 0, "DISPOSABLE_SIMULATOR_UIDS_REQUIRE_ROOT")
                result = run(args.directory.absolute(), args.bridge.resolve(strict=True),
                             model=args.model, manifest=args.manifest)
        print(json.dumps(result, sort_keys=True))
    except (ValueError, KeyError, OSError, RuntimeError, EOFError, KeyboardInterrupt, InvalidSignature) as exc:
        print(json.dumps(dict(status="HOLD", reason=str(exc) or type(exc).__name__, **archive.LIMITS)), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
