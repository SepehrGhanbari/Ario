"""Drive the existing Planner entry point; only the model transport is a fixture."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from epoch_transition import Rejected, canonical, sha
from planner_handoff import planner_artifacts, planner_payload
import ario_planner


def planner_fixture():
    with TemporaryDirectory() as directory:
        root = Path(directory)
        source, tests = sorted(ario_planner.SOURCE_REVIEW_PAIRS)[0]
        for path in (source, tests):
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# bounded planner fixture\n", encoding="utf-8")
        recommendation = dict(implementation_path=source, test_path=tests,
                              engineering_question="Which regression checks the bounded planner fixture?",
                              rationale="The bounded planner fixture is present in both source and test excerpts.")
        envelope = dict(intent="CONTINUE", reason=None, recommendation=recommendation)
        response = MagicMock()
        response.__enter__.return_value.read.return_value = canonical(
            dict(message=dict(content=json.dumps(envelope)), done=True))
        out = StringIO()
        ledger = root / "events.jsonl"
        with patch.object(ario_planner, "_open_local_ollama", return_value=response), redirect_stdout(out):
            code = ario_planner.main(["--workspace", str(root), "--goal", "Review the planner",
                                      "--respect-choice", "--retain-choice-response", "--execute", "--ledger", str(ledger)])
        if code != 0:
            raise AssertionError(out.getvalue())
        return out.getvalue().encode(), ledger.read_bytes()


class HandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report, cls.ledger = planner_fixture()

    def test_exact_planner_ledger(self):
        action, report, ledger = planner_artifacts(self.report, self.ledger)
        self.assertEqual(action, canonical(json.loads(report)["workflow"]))
        manifest = json.loads(planner_payload(report, ledger))
        self.assertEqual(manifest["artifacts"]["evidence"]["sha256"], sha(self.ledger))
        self.assertEqual(manifest["artifacts"]["decision"]["sha256"], sha(self.report))

    def test_choice_boundary(self):
        for field, value in (("state", "STOPPED_BY_AGENT_OUTPUT"), ("state", "PAUSED_FOR_REVIEW"),
                             ("reason", "NO_VALID_CHOICE"), ("source", "SYNTHETIC_AUTHORITY"),
                             ("scope", "ALL_FUTURE"), ("response_sha256", "")):
            report = json.loads(self.report)
            report["choice"][field] = value
            with self.subTest(field=field), self.assertRaises(Rejected):
                planner_artifacts(canonical(report), self.ledger)

    def test_retained_raw_stop_overrides_reported_continue(self):
        report = json.loads(self.report)
        choice = report["choice"]
        envelope = json.loads(choice["response_utf8"])
        proposal = json.loads(envelope["message"]["content"])
        proposal["intent"] = "STOP"
        envelope["message"]["content"] = json.dumps(proposal)
        choice["response_utf8"] = json.dumps(envelope)
        choice["response_sha256"] = sha(choice["response_utf8"].encode())
        with self.assertRaisesRegex(Rejected, "MODEL_CHOICE"):
            planner_artifacts(canonical(report), self.ledger)

    def test_revision_plan_only_and_duplicate_members(self):
        for raw in (self.report.replace(b'"choice":', b'"choice": {}, "choice":', 1),
                    canonical(dict(json.loads(self.report), revision={})),
                    canonical(dict(json.loads(self.report), execution_requested=False))):
            with self.assertRaises(Rejected):
                planner_artifacts(raw, self.ledger)

    def test_incomplete_spliced_or_replayed_evidence(self):
        rows = self.ledger.splitlines(keepends=True)
        for raw in (b"".join(rows[:-1]), self.ledger + rows[-1],
                    b"".join([*rows[:2], rows[3], rows[2], *rows[4:]]),
                    self.ledger.replace(b'"SUCCEEDED"', b'"STOPPED"', 1)):
            with self.assertRaises(Rejected):
                planner_artifacts(self.report, raw)

    def test_action_observation_must_match(self):
        report = json.loads(self.report)
        act = report["workflow"]["stages"][0]["task"]["actions"][0]
        act["expected_next_start_line"] += 1
        with self.assertRaises(Rejected):
            planner_artifacts(canonical(report), self.ledger)
