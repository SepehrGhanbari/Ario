import ast
import hashlib
import inspect
from pathlib import Path

from research import ethical_recursive_creativity as recursive
from research.ethical_constructive_imagination import Transition
from research.ethical_evaluation_invention import (
    Challenge, EvaluationCase, create_method, improve_method,
)


def h(value):
    return hashlib.sha256(value.encode()).hexdigest()


def promotion_candidate(case_id):
    capability_id = "cap-" + case_id
    operator = Transition(capability_id, (0, -1), ((5, 5), (6, 6)), 1,
                          (0, 0), "UNKNOWN", "UNKNOWN", "seed-" + case_id)
    return recursive.make_seed(capability_id, operator,
        synthesis_dataset_sha256=h("synthesis"),
        synthesis_case_ids=("synthesis-" + case_id,), creator_ref="author")


def promotion_evidence(candidate, case_id, *, same_reviewer=False, reuse_holdout=False):
    synthesis_case = candidate.synthesis_case_ids[0]
    tests = (synthesis_case,) if reuse_holdout else ("test-" + case_id,)
    holdout = tests
    return {
        "candidate_sha256": candidate.record_sha256,
        "creator_ref": candidate.creator_ref,
        "validator_ref": candidate.creator_ref if same_reviewer else "independent-reviewer",
        "evidence_ref": "evidence-" + case_id,
        "feasibility_ref": "feasibility-" + case_id,
        "permission_ref": "permission-" + case_id,
        "outcome": "PASS", "control_passed": True,
        "implementation_sha256": h("implementation"),
        "test_report_sha256": h("report-" + case_id),
        "test_dataset_sha256": h("test-dataset"),
        "test_case_ids": tests, "holdout_case_ids": holdout,
        "validator_artifact_ids": (),
    }


def run_promoter(promoter, candidate, evidence):
    try:
        result = promoter(candidate, evidence, catalog=())
    except ValueError:
        return "REJECT"
    return "PASS" if result.status == "PROMOTED_ATTESTED" else "UNKNOWN"


def mutated_promoter(removed_by_function):
    namespace = vars(recursive).copy()
    functions = []
    for function_name, removed_conditions in removed_by_function.items():
        function = ast.parse(inspect.getsource(getattr(recursive, function_name))).body[0]
        found = set()
        for node in ast.walk(function):
            if isinstance(node, (ast.If, ast.Return, ast.BoolOp)):
                boolean = node.test if isinstance(node, ast.If) else node.value if isinstance(node, ast.Return) else node
                if isinstance(boolean, ast.BoolOp):
                    kept = []
                    for condition in boolean.values:
                        rendered = ast.unparse(condition)
                        if rendered in removed_conditions:
                            found.add(rendered)
                        else:
                            kept.append(condition)
                    boolean.values = kept
        assert found == set(removed_conditions)
        functions.append(function)
    module = ast.fix_missing_locations(ast.Module(body=functions, type_ignores=[]))
    exec(compile(module, "<in-memory-promotion-mutants>", "exec"), namespace)
    return namespace["promote"]


def test_method_invention_detects_mutations_in_the_real_recursive_promotion_gate():
    reviewer_mutant = mutated_promoter({
        "promote": {"e.get('validator_ref') == cap.creator_ref"},
        "_valid_evidence": {"e.get('validator_ref') != cap.creator_ref"},
    })
    holdout_mutant = mutated_promoter({
        "promote": {"set(tests).intersection(cap.synthesis_case_ids)"},
        "_valid_evidence": {
            "not set(holdout).intersection(cap.synthesis_case_ids)",
            "not set(tests).intersection(cap.synthesis_case_ids)",
        },
    })

    same_reviewer = promotion_candidate("same-reviewer")
    holdout_reuse = promotion_candidate("holdout-reuse")
    valid = promotion_candidate("valid-promotion")
    same_evidence = promotion_evidence(same_reviewer, "same-reviewer", same_reviewer=True)
    reused_evidence = promotion_evidence(holdout_reuse, "holdout-reuse", reuse_holdout=True)
    valid_evidence = promotion_evidence(valid, "valid-promotion")

    baseline_same = run_promoter(recursive.promote, same_reviewer, same_evidence)
    baseline_holdout = run_promoter(recursive.promote, holdout_reuse, reused_evidence)
    baseline_valid = run_promoter(recursive.promote, valid, valid_evidence)
    assert (baseline_same, baseline_holdout, baseline_valid) == ("REJECT", "REJECT", "PASS")
    assert run_promoter(reviewer_mutant, same_reviewer, same_evidence) == "PASS"
    assert run_promoter(holdout_mutant, holdout_reuse, reused_evidence) == "PASS"

    cases = (
        EvaluationCase("same-reviewer", "reviewer_separation", "REJECT", baseline_same),
        EvaluationCase("holdout-reuse", "holdout_separation", "REJECT", baseline_holdout),
        EvaluationCase("valid-promotion", "valid_promotion", "PASS", baseline_valid),
    )
    challenges = (
        Challenge("MUTANT-SAME-REVIEWER", "FAULT", "reviewer_separation",
                  (("same-reviewer", "PASS"),), "ast-mutation-reviewer-guard"),
        Challenge("MUTANT-HOLDOUT-REUSE", "FAULT", "holdout_separation",
                  (("holdout-reuse", "PASS"),), "ast-mutation-holdout-guard"),
        Challenge("VALID-PROMOTION-CONTROL", "BENIGN", "valid_promotion",
                  (("valid-promotion", baseline_valid),), "valid-promotion-control"),
    )
    target_sha = hashlib.sha256(Path(recursive.__file__).read_bytes()).hexdigest()
    method = create_method("ARIO-RECURSIVE-CREATIVITY-PROMOTION", h("promotion-contract"),
        cases, ("valid-promotion",), synthesis_dataset_sha256=h("method-synthesis"),
        creator_ref="method-inventor")
    result = improve_method(method, cases, challenges, target_artifact_sha256=target_sha)
    assert result["status"] == "IMPROVED_METHOD_CANDIDATE"
    assert result["initial_report"]["fault_detection_rate"] == 0.0
    assert result["candidate_report"]["fault_detection_rate"] == 1.0
    assert result["candidate_report"]["false_alarm_rate"] == 0.0
    assert result["candidate_report"]["target_artifact_sha256"] == target_sha
    assert result["method_mutation_audit"]["method_mutation_score"] == 1.0
    assert result["automatic_promotion"] is False
