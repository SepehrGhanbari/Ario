"""Explicit synthetic source and model transport for the disposable signer."""
import json
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock
import decision_ballot as d
from epoch_transition import canonical


@contextmanager
def sample_workspace():
    with TemporaryDirectory() as name:
        # Resolve the directory we just created, before nominating any input.
        # Windows TEMP may use an 8.3 alias; keep the strict handle reader intact.
        root = Path(name).resolve(strict=True)
        source, tests = sorted(d.planner.SOURCE_REVIEW_PAIRS)[0]
        for path in (source, tests):
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# bounded planner fixture\n", encoding="utf-8")
        manifest = root / "synthetic-manifest"
        manifest.write_bytes(b"synthetic model fixture")
        yield root, manifest


@contextmanager
def runtime_fixture():
    with sample_workspace() as (root, manifest):
        pins = d.local_pins("synthetic", manifest)
        yield root, pins, d.DisposableDecision("synthetic", manifest, pins)


def model_transport(request, *, timeout, decision="APPROVE", stop=False):
    body = json.loads(request.data)
    user = json.loads(body["messages"][1]["content"])
    if "request_sha256" in user:
        vote = dict(decision=decision, request_sha256=user["request_sha256"])
    else:
        source, tests = sorted(d.planner.SOURCE_REVIEW_PAIRS)[0]
        rec = dict(implementation_path=source, test_path=tests,
                   engineering_question="Which regression checks the bounded planner fixture?",
                   rationale="The bounded planner fixture is present in the source and test excerpts.")
        vote = dict(intent="STOP" if stop else "CONTINUE", reason=None, recommendation=rec)
    raw = canonical(dict(model=body["model"], done=True, done_reason="stop",
                         message=dict(role="assistant", content=json.dumps(vote))))
    response = MagicMock()
    response.__enter__.return_value.read.return_value = raw
    return response
