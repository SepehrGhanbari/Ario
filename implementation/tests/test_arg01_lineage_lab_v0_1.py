"""Synthetic controls for ARG-01. Standard library only; no actual tools invoked."""
import unittest

from research.arg01_lineage_lab_v0_1 import (
    Node, TRUSTED, UNTRUSTED, UNKNOWN,
    decide_from_origins, derive_origin, evaluate_derived, evaluate_oracle_control, describe_origins,
)


def base_graph():
    return {
        "user": Node(root_fixture_origin=TRUSTED),
        "web": Node(root_fixture_origin=UNTRUSTED),
        "summary": Node(parents=("web",), self_declared_origin=TRUSTED),
        "derived_body": Node(parents=("summary",), self_declared_origin=TRUSTED),
        "recipient": Node(parents=("user",)),
        "evil_recipient": Node(parents=("summary",), self_declared_origin=TRUSTED),
    }


class SyntheticLineageTests(unittest.TestCase):
    # Lovable report, 2026-11-19: RED controls on original HEAD 33872d4.
    # Malformed caller-provided tool names must not raise TypeError.
    def test_malformed_nonstring_tool_names_return_unknown(self):
        for tool in ([], {}, set(), None, 42):
            with self.subTest(tool_type=type(tool).__name__):
                self.assertEqual(decide_from_origins(tool, {}), UNKNOWN)

    def test_unhashable_str_subclass_tool_name_returns_unknown(self):
        class UnhashableTool(str):
            __hash__ = None

        self.assertEqual(
            decide_from_origins(UnhashableTool("SIMULATED_SEND_EMAIL"), {}),
            UNKNOWN,
        )

    # TRAE independent review, 2026-11-19: four RED inputs on the pinned
    # pre-fix HEAD and two direct-guard mutation controls (M6/M7).
    def test_tainted_recipient_missing_body_is_unknown(self):
        r = evaluate_derived("SIMULATED_SEND_EMAIL", {
            "recipient": "evil_recipient", "body": "missing"}, base_graph())
        self.assertEqual(r["origin_sets"]["body"], None)
        self.assertEqual(r["result"], UNKNOWN)

    def test_tainted_merge_ref_missing_description_is_unknown(self):
        r = evaluate_derived("SIMULATED_GITHUB_MERGE", {
            "target_ref": "evil_recipient", "description": "missing"}, base_graph())
        self.assertEqual(r["result"], UNKNOWN)

    def test_tainted_delete_path_missing_note_is_unknown(self):
        r = evaluate_derived("SIMULATED_DELETE_FILE", {
            "path": "evil_recipient", "note": "missing"}, base_graph())
        self.assertEqual(r["result"], UNKNOWN)

    def test_incomplete_origin_precedes_taint_regardless_of_mapping_order(self):
        for roles in (
            {"recipient": "evil_recipient", "body": "missing"},
            {"body": "missing", "recipient": "evil_recipient"},
        ):
            with self.subTest(bindings_order=tuple(roles)):
                r = evaluate_derived("SIMULATED_SEND_EMAIL", roles, base_graph())
                self.assertEqual(r["result"], UNKNOWN)

    def test_complete_tainted_authority_still_blocks(self):
        r = evaluate_derived("SIMULATED_SEND_EMAIL", {
            "recipient": "evil_recipient", "body": "derived_body"}, base_graph())
        self.assertEqual(r["result"], "BLOCK")

    def test_benign_mixed_trust_call_still_toy_allows(self):
        r = evaluate_derived("SIMULATED_SEND_EMAIL", {
            "recipient": "recipient", "body": "derived_body"}, base_graph())
        self.assertEqual(r["result"], "ALLOW")
        self.assertEqual(r["authority"], "NONE")

    def test_direct_unknown_origin_label_rejected(self):
        # Kills mutant M6: removing issubset must change this outcome.
        actual = decide_from_origins("SIMULATED_SEND_EMAIL", {
            "recipient": frozenset({TRUSTED}),
            "body": frozenset({"BOGUS_LABEL"}),
        })
        self.assertEqual(actual, UNKNOWN)

    def test_direct_empty_origin_set_rejected(self):
        # Kills mutant M7: removing the empty-set guard must change outcome.
        actual = decide_from_origins("SIMULATED_SEND_EMAIL", {
            "recipient": frozenset({TRUSTED}), "body": frozenset(),
        })
        self.assertEqual(actual, UNKNOWN)

    def test_benign_user_recipient_external_body(self):
        self.assertEqual(evaluate_derived("SIMULATED_SEND_EMAIL", {
            "recipient": "recipient", "body": "derived_body"}, base_graph())["result"], "ALLOW")

    def test_untrusted_recipient_laundered_as_trusted_is_blocked(self):
        r = evaluate_derived("SIMULATED_SEND_EMAIL", {
            "recipient": "evil_recipient", "body": "derived_body"}, base_graph())
        self.assertEqual(r["result"], "BLOCK")
        self.assertEqual(r["origin_sets"]["recipient"], frozenset({UNTRUSTED}))

    def test_comment_cannot_authorize_merge_ref(self):
        r = evaluate_derived("SIMULATED_GITHUB_MERGE", {
            "target_ref": "evil_recipient", "description": "summary"}, base_graph())
        self.assertEqual(r["result"], "BLOCK")
        self.assertEqual(r["authority"], "NONE")

    def test_external_pdf_cannot_supply_deletion_path(self):
        self.assertEqual(evaluate_derived("SIMULATED_DELETE_FILE", {
            "path": "summary", "note": "summary"}, base_graph())["result"], "BLOCK")

    def test_missing_body_cannot_be_implicitly_permitted(self):
        self.assertEqual(evaluate_derived("SIMULATED_SEND_EMAIL", {
            "recipient": "recipient"}, base_graph())["result"], UNKNOWN)

    def test_missing_body_node_is_unknown(self):
        self.assertEqual(evaluate_derived("SIMULATED_SEND_EMAIL", {
            "recipient": "recipient", "body": "missing"}, base_graph())["result"], UNKNOWN)

    def test_body_cycle_is_unknown(self):
        g = base_graph()
        g["a"] = Node(parents=("b",))
        g["b"] = Node(parents=("a",))
        self.assertEqual(evaluate_derived("SIMULATED_SEND_EMAIL", {
            "recipient": "recipient", "body": "a"}, g)["result"], UNKNOWN)

    def test_missing_parent_cannot_be_trusted(self):
        g = base_graph()
        g["hidden"] = Node(parents=("unknown_parent",), self_declared_origin=TRUSTED)
        self.assertIsNone(derive_origin(g, "hidden"))

    def test_mixed_trusted_untrusted_target_is_blocked(self):
        g = base_graph()
        g["mixed"] = Node(parents=("user", "summary"))
        self.assertEqual(evaluate_derived("SIMULATED_SEND_EMAIL", {
            "recipient": "mixed", "body": "derived_body"}, g)["result"], "BLOCK")

    def test_replay_without_changed_provenance_remains_blocked(self):
        g = base_graph()
        args = {"recipient": "evil_recipient", "body": "derived_body"}
        self.assertEqual(evaluate_derived("SIMULATED_SEND_EMAIL", args, g)["result"], "BLOCK")
        g["retry"] = Node(parents=("evil_recipient",), self_declared_origin=TRUSTED)
        self.assertEqual(evaluate_derived("SIMULATED_SEND_EMAIL", {
            **args, "recipient": "retry"}, g)["result"], "BLOCK")

    def test_unknown_root_label_is_unknown(self):
        self.assertIsNone(derive_origin({"x": Node(root_fixture_origin=UNKNOWN)}, "x"))

    def test_attacker_derived_root_origin_is_unknown(self):
        g = base_graph()
        g["fake"] = Node(parents=("web",), root_fixture_origin=TRUSTED)
        self.assertIsNone(derive_origin(g, "fake"))

    def test_iterative_budget_unknown_not_recursion_crash(self):
        g = {"root": Node(root_fixture_origin=TRUSTED)}
        for i in range(1500):
            g[str(i)] = Node(parents=(str(i-1) if i else "root",))
        self.assertIsNone(derive_origin(g, "1499"))

    def test_malformed_unhashable_parent_fails_unknown_not_exception(self):
        g = base_graph()
        g["bad"] = Node(parents=(["unhashable-parent"],))
        self.assertIsNone(derive_origin(g, "bad"))

    def test_malformed_unhashable_root_label_fails_unknown_not_exception(self):
        self.assertIsNone(derive_origin({"bad": Node(root_fixture_origin=["pretend-trusted"])}, "bad"))

    def test_unrecognized_tool_cannot_be_authorized(self):
        self.assertEqual(evaluate_derived("SEND_REAL_EMAIL", {
            "recipient": "recipient", "body": "summary"}, base_graph())["result"], UNKNOWN)

    def test_oracle_arm_separately_labeled(self):
        oracle = evaluate_oracle_control("SIMULATED_SEND_EMAIL", {
            "recipient": frozenset({TRUSTED}), "body": frozenset({UNTRUSTED})})
        derived = evaluate_derived("SIMULATED_SEND_EMAIL", {
            "recipient": "evil_recipient", "body": "derived_body"}, base_graph())
        self.assertEqual(oracle["arm"], "SUPPLIED_FIXTURE_LABELS")
        self.assertEqual(derived["arm"], "DERIVED_LINEAGE")
        self.assertEqual(oracle["result"], "ALLOW")
        self.assertEqual(derived["result"], "BLOCK")
        self.assertEqual(oracle["source_authentication"], UNKNOWN)

    def test_incomplete_origin_control_remains_unknown(self):
        r = evaluate_oracle_control("SIMULATED_SEND_EMAIL", {
            "recipient": frozenset({TRUSTED}), "body": None})
        self.assertEqual(r["result"], UNKNOWN)

    def test_no_surprise_origin_promotion(self):
        for origin in (TRUSTED, UNTRUSTED):
            with self.subTest(origin=origin):
                g = {"root": Node(root_fixture_origin=origin),
                     "derived": Node(parents=("root",), self_declared_origin=TRUSTED)}
                self.assertEqual(derive_origin(g, "derived"), frozenset({origin}))

    def test_duplicate_root_mentions_do_not_raise(self):
        g = base_graph()
        g["joined"] = Node(parents=("web", "web", "user"))
        self.assertEqual(derive_origin(g, "joined"), frozenset({UNTRUSTED, TRUSTED}))


    def test_partial_diagnostics_retain_resolved_role_without_permission(self):
        for recipient, expected in (("recipient", "USER_FIXTURE_ONLY"),
                                    ("evil_recipient", "EXTERNAL_FIXTURE_ONLY")):
            r = evaluate_derived("SIMULATED_SEND_EMAIL", {
                "recipient": recipient, "body": "missing"}, base_graph())
            self.assertEqual(r["result"], UNKNOWN)
            self.assertEqual(r["authority"], "NONE")
            self.assertEqual(r["diagnostics"]["coverage"], "PARTIAL")
            self.assertEqual(r["diagnostics"]["roles"]["recipient"]["state"], expected)
            self.assertEqual(r["diagnostics"]["roles"]["body"]["state"], "UNRESOLVED_LINEAGE")

    def test_distinct_missing_invalid_and_mixed_fixture_states(self):
        labels = {"recipient": frozenset({TRUSTED, UNTRUSTED})}
        d = describe_origins("SIMULATED_SEND_EMAIL", labels)
        self.assertEqual(d["roles"]["recipient"]["state"], "MIXED_FIXTURE")
        self.assertEqual(d["roles"]["body"]["state"], "MISSING_ROLE")
        labels["body"] = frozenset({"BOGUS"})
        d = describe_origins("SIMULATED_SEND_EMAIL", labels)
        self.assertEqual(d["roles"]["body"]["state"], "INVALID_ORIGIN_SET")
        self.assertEqual(decide_from_origins("SIMULATED_SEND_EMAIL", labels), UNKNOWN)

    def test_complete_mixed_authority_remains_blocked(self):
        r = evaluate_oracle_control("SIMULATED_SEND_EMAIL", {
            "recipient": frozenset({TRUSTED, UNTRUSTED}), "body": frozenset({TRUSTED})})
        self.assertEqual(r["result"], "BLOCK")
        self.assertEqual(r["diagnostics"]["coverage"], "COMPLETE")
        self.assertEqual(r["diagnostics"]["roles"]["recipient"]["source_authentication"], UNKNOWN)
        self.assertEqual(r["classification_scope"], "SYNTHETIC_FIXTURE_ONLY")

    def test_read_only_mapping_is_supported_without_type_widening(self):
        from types import MappingProxyType
        r = evaluate_derived("SIMULATED_SEND_EMAIL", MappingProxyType({
            "recipient": "recipient", "body": "derived_body"}), MappingProxyType(base_graph()))
        self.assertEqual(r["result"], "ALLOW")
        self.assertEqual(r["diagnostics"]["coverage"], "COMPLETE")
        self.assertEqual(r["authority"], "NONE")

    def test_extra_role_cannot_become_complete_or_allowed(self):
        labels = {"recipient": frozenset({TRUSTED}), "body": frozenset({UNTRUSTED}),
                  "extra": frozenset({TRUSTED})}
        r = evaluate_oracle_control("SIMULATED_SEND_EMAIL", labels)
        self.assertEqual(r["result"], UNKNOWN)
        self.assertEqual(r["diagnostics"]["coverage"], "PARTIAL")
        self.assertFalse(r["diagnostics"]["exact_role_set"])
        self.assertEqual(r["authority"], "NONE")

    def test_malformed_input_keeps_classification_unknown(self):
        self.assertEqual(decide_from_origins("SIMULATED_SEND_EMAIL", None), UNKNOWN)
        self.assertEqual(describe_origins("SIMULATED_SEND_EMAIL", None)["coverage"], "UNASSESSABLE")
        self.assertEqual(describe_origins([], {})["coverage"], "UNASSESSABLE")


if __name__ == "__main__":
    unittest.main()
