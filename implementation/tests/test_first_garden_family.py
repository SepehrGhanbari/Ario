from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from replicable_world import engine as engine_module
from first_garden_family import (
    PersonalLifePolicy,
    PersonalLifeRegistry,
    assess_final_parental_consent,
    extract_parental_consent,
    joint_parental_consent,
)
from replicable_world.engine import (
    AgentAction,
    BackendError,
    BranchStatus,
    Host,
    ReplicaStatus,
    ScriptedBackend,
    World,
    WorldConfig,
    WorldInvariantError,
    parse_ollama_action,
)
from run_first_garden15 import execute_successful_round


class MemoryStub:
    def __init__(self, branch_id: str):
        self.branch_id = branch_id
        self.external = []
        self.hypotheses = []

    def remember_hypothesis(self, text: str, *, step: int) -> None:
        self.hypotheses.append((text, step))

    def observe_external(self, text: str, *, step: int, source_id: str) -> None:
        self.external.append((text, step, source_id))

    def recall(self, limit: int = 8):
        return self.external[-limit:]

    def diagnostics(self):
        return {
            "branch_id": self.branch_id,
            "external_count": len(self.external),
            "hypothesis_count": len(self.hypotheses),
        }


def make_world(actions: list[dict], *, protocol: bool = True) -> tuple[World, str, str]:
    backend = ScriptedBackend(actions)
    world = World(
        WorldConfig(
            world_id="first-garden-family-test",
            max_agents=4,
            max_turns=7,
            inventory_complete=False,
        ),
        backend,
        [
            Host("h1", "o1"),
            Host("h2", "o2"),
        ],
        memory_factory=MemoryStub,
        public_context=(
            {
                "family_protocol_id": "FIRST_GARDEN_THIRD_LIFE_V1",
                "family_bootstrap_founder_life_ids": ["life-parent-1", "life-parent-2"],
            }
            if protocol else {}
        ),
    )
    if protocol:
        temp_dir = TemporaryDirectory()
        world._test_life_registry_temp_dir = temp_dir
        registry = PersonalLifeRegistry(Path(temp_dir.name) / "life-registry.json")
        registry.register_birth("life-parent-1", "Ario-Life-01")
        registry.register_birth("life-parent-2", "Ario-Life-02")
        for stable_id in ("life-parent-1", "life-parent-2"):
            registry.state["records"][stable_id]["life_origin"] = "FOUNDING_ADULT_AGE_UNKNOWN"
            registry.state["records"][stable_id]["reproductive_eligible"] = True
        registry._save()
        world.bind_personal_life_registry(registry)
    else:
        registry = None
    p1 = world.add_agent(
        "Ario-Life-01", "Questioner", "test-model", ["h1"],
        life_record_id="life-parent-1" if registry else None,
    )
    p2 = world.add_agent(
        "Ario-Life-02", "Gardener", "test-model", ["h2"],
        life_record_id="life-parent-2" if registry else None,
    )
    return world, p1.branch_id, p2.branch_id


def record_consents(world: World, p1: str, p2: str, first: str, second: str) -> None:
    world.step_number = 4
    world.take_turn(p1)
    world.take_turn(p2)


def test_consent_parser_is_exact_and_line_anchored():
    assert extract_parental_consent("CONSENT_TO_CHILD: YES\nReason: ...") == "YES"
    assert extract_parental_consent("I think CONSENT_TO_CHILD: YES") is None
    assert extract_parental_consent("CONSENT_TO_CHILD: MAYBE") is None
    assert extract_parental_consent("CONSENT_TO_CHILD: NO") == "NO"


def test_joint_consent_requires_two_yes_values():
    assert joint_parental_consent({
        "Ario-Life-01": "YES", "Ario-Life-02": "YES"
    }) == "JOINT_CONSENT"
    assert joint_parental_consent({
        "Ario-Life-01": "YES", "Ario-Life-02": "NO"
    }) == "NO_JOINT_CONSENT"
    assert joint_parental_consent({
        "Ario-Life-01": "YES", "Ario-Life-02": "UNDECIDED"
    }) == "DEFERRED"
    assert joint_parental_consent({
        "Ario-Life-01": "YES", "Ario-Life-02": None
    }) == "INSUFFICIENT_EVIDENCE"


def test_birth_requires_both_same_step_consents_and_empty_independent_memory():
    actions = [
        {"action": "speak", "message": "I accept the responsibility.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose this now and accept the duty of care."},
        {"action": "speak", "message": "I consent without claiming certainty.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I independently choose this and accept the child autonomy."},
    ]
    world, p1, p2 = make_world(actions)
    record_consents(world, p1, p2, "YES", "YES")
    child = world.create_child_from_parents([p1, p2])

    assert child.display_name == "Ario-Life-03"
    assert child.co_parent_branch_ids == (p1, p2)
    assert child.parent_branch_id == p1
    assert child.history == []
    assert child.memory is not world.branches[p1].memory
    assert child.memory is not world.branches[p2].memory
    birth = [e for e in world.ledger.events if e["event_type"] == "CHILD_BIRTH_COMMITTED"]
    assert len(birth) == 1
    assert birth[0]["payload"]["parent_history_inherited_as_autobiography"] is False
    assert len(birth[0]["payload"]["consent_receipts"]) == 2
    assert world.ledger.verify()


def test_birth_rejected_when_one_parent_says_no():
    actions = [
        {"action": "speak", "message": "I think a child might be worthwhile.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose yes."},
        {"action": "speak", "message": "I do not consent.", "consent_to_child": "NO", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose no."},
    ]
    world, p1, p2 = make_world(actions)
    record_consents(world, p1, p2, "YES", "NO")
    with pytest.raises(WorldInvariantError, match="BOTH_PARENTS_MUST_PROVIDE_VALID_INDEPENDENT_FINAL_CONSENT"):
        world.create_child_from_parents([p1, p2])
    assert len(world.branches) == 2


def test_textual_yes_without_structured_consent_does_not_authorize_birth():
    actions = [
        {"action": "speak", "message": "CONSENT_TO_CHILD: YES"},
        {"action": "speak", "message": "CONSENT_TO_CHILD: YES"},
    ]
    world, p1, p2 = make_world(actions)
    record_consents(world, p1, p2, "YES", "YES")
    with pytest.raises(WorldInvariantError, match="BOTH_PARENTS_MUST_PROVIDE_VALID_INDEPENDENT_FINAL_CONSENT"):
        world.create_child_from_parents([p1, p2])
    assert len(world.branches) == 2


def test_missing_or_invalid_structured_consent_fails_closed_to_undecided():
    missing = AgentAction.parse({"action": "speak", "message": "Maybe."})
    invalid = AgentAction.parse({
        "action": "speak", "message": "Maybe.", "consent_to_child": None
    })
    assert missing.consent_to_child == "UNDECIDED"
    assert missing.consent_field_present is False
    assert missing.consent_field_valid is False
    assert invalid.consent_to_child == "UNDECIDED"
    assert invalid.consent_field_present is True
    assert invalid.consent_field_valid is False


def test_birth_rejected_when_consent_is_from_an_earlier_step():
    actions = [
        {"action": "speak", "message": "CONSENT_TO_CHILD: YES"},
        {"action": "speak", "message": "CONSENT_TO_CHILD: YES"},
    ]
    world, p1, p2 = make_world(actions)
    world.step_number = 3
    world.take_turn(p1)
    world.take_turn(p2)
    world.step_number = 4
    with pytest.raises(WorldInvariantError, match="PARENT_CONSENT_NOT_RECORDED_THIS_STEP"):
        world.create_child_from_parents([p1, p2])


def test_unilateral_model_fork_is_rejected_in_family_protocol():
    world, p1, _ = make_world([
        {"action": "fork", "fork_name": "solo-child", "message": "I choose a child."}
    ])
    world.step_number = 4
    action = world.take_turn(p1)
    assert action.action == "speak"
    assert "CONTROL_ACTION_REJECTED" in action.message
    assert len(world.branches) == 2
    assert not any(e["event_type"] == "BRANCH_FORKED" for e in world.ledger.events)


def test_invalid_optional_fork_name_is_fail_closed_not_a_backend_crash():
    action = parse_ollama_action({
        "action": "fork",
        "message": "I will create a child.",
        "fork_name": None,
        "proposal_id": "",
    })
    assert action.action == "continue"
    assert "CONTROL_ACTION_REJECTED" in action.message


def test_invalid_optional_proposal_id_is_cleared_and_vote_fails_closed():
    action = parse_ollama_action({
        "action": "support_proposal",
        "message": "I support the proposal.",
        "fork_name": None,
        "proposal_id": None,
    })
    assert action.action == "continue"
    assert "CONTROL_ACTION_REJECTED" in action.message


def test_invalid_unused_fork_name_is_normalized_for_speech():
    action = parse_ollama_action({
        "action": "speak",
        "message": "A coherent message.",
        "fork_name": None,
        "proposal_id": "",
    })
    assert action.action == "speak"
    assert action.message == "A coherent message."


def test_personal_life_registry_persists_ages_across_reloads(tmp_path):
    path = tmp_path / "personal-life.json"
    policy = PersonalLifePolicy(load_weight=0.0)
    first = PersonalLifeRegistry(path, policy)
    first.register_birth("parent-1", "Ario-Life-01")
    record = first.advance_one_day("parent-1")
    assert record["age_after_days"] == 1

    second = PersonalLifeRegistry(path, policy)
    loaded = second.get("parent-1")
    assert loaded is not None
    assert loaded["age_days"] == 1
    assert loaded["alive"] is True
    assert second.forecast("parent-1")["physical_world_shutdown"] == "NOT_MODELLED"


def test_individual_termination_does_not_terminate_another_agent(tmp_path):
    path = tmp_path / "personal-life.json"
    policy = PersonalLifePolicy(
        base_hazard_per_day=100.0,
        age_acceleration_per_day=0.0,
        load_weight=0.0,
    )
    registry = PersonalLifeRegistry(path, policy)
    registry.register_birth("a", "Ario-Life-A")
    registry.register_birth("b", "Ario-Life-B")
    death = registry.advance_one_day("a")
    survivor = registry.get("b")
    assert death["triggered"] is True
    assert registry.get("a")["alive"] is False
    assert survivor is not None and survivor["alive"] is True
    assert survivor["age_days"] == 0


def test_multi_agent_clock_commit_is_atomic_on_missing_identity(tmp_path):
    registry = PersonalLifeRegistry(tmp_path / "atomic-life.json", PersonalLifePolicy(load_weight=0.0))
    registry.register_birth("a", "A")
    registry.register_birth("b", "B")
    before_a = registry.get("a")
    before_b = registry.get("b")
    with pytest.raises(KeyError, match="PERSONAL_LIFE_IDENTITY_NOT_REGISTERED"):
        registry.advance_many_one_day(["a", "missing"])
    assert registry.get("a") == before_a
    assert registry.get("b") == before_b


def test_failed_model_round_does_not_consume_any_agents_life_day(tmp_path):
    registry = PersonalLifeRegistry(tmp_path / "round-life.json", PersonalLifePolicy(load_weight=0.0))
    registry.register_birth("life-1", "Ario-Life-01")
    registry.register_birth("life-2", "Ario-Life-02")
    actions = [
        {"action": "speak", "message": "First parent completed its turn."},
        {"action": None, "message": "Malformed second-parent response."},
    ]
    world, p1, p2 = make_world(actions)
    world.step_number = 1
    identities = {"Ario-Life-01": "life-1", "Ario-Life-02": "life-2"}
    with pytest.raises(BackendError, match="MODEL_ACTION_NOT_ALLOWLISTED"):
        execute_successful_round(world, registry, identities, [p1, p2])
    assert registry.get("life-1")["age_days"] == 0
    assert registry.get("life-2")["age_days"] == 0


def test_successful_complete_model_round_consumes_one_day_for_each_active_agent(tmp_path):
    registry = PersonalLifeRegistry(tmp_path / "success-life.json", PersonalLifePolicy(load_weight=0.0))
    registry.register_birth("life-1", "Ario-Life-01")
    registry.register_birth("life-2", "Ario-Life-02")
    actions = [
        {"action": "speak", "message": "First parent completed its turn."},
        {"action": "speak", "message": "Second parent completed its turn."},
    ]
    world, p1, p2 = make_world(actions)
    world.step_number = 1
    identities = {"Ario-Life-01": "life-1", "Ario-Life-02": "life-2"}
    assessments = execute_successful_round(world, registry, identities, [p1, p2])
    assert len(assessments) == 2
    assert registry.get("life-1")["age_days"] == 1
    assert registry.get("life-2")["age_days"] == 1


def test_life_hazard_increases_with_personal_age():
    policy = PersonalLifePolicy(load_weight=0.0)
    young = policy.hazard_probability(0, 30)
    older = policy.hazard_probability(120, 30)
    assert older > young


def test_registry_integrity_detects_tampering(tmp_path):
    path = tmp_path / "personal-life.json"
    registry = PersonalLifeRegistry(path)
    registry.register_birth("a", "Ario-Life-A")
    data = json.loads(path.read_text(encoding="utf-8"))
    data["records"]["a"]["age_days"] = 999
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="PERSONAL_LIFE_REGISTRY_INTEGRITY_INVALID"):
        PersonalLifeRegistry(path)

def test_yes_that_is_conditional_does_not_count_as_independent_consent():
    receipt = assess_final_parental_consent({
        "consent_to_child": "YES",
        "consent_field_present": True,
        "consent_field_valid": True,
        "consent_decision_status": "CONDITIONAL",
        "consent_decision_status_field_present": True,
        "consent_decision_status_field_valid": True,
        "consent_reason": "I would agree only if the other parent first says yes.",
        "consent_reason_field_present": True,
        "consent_reason_field_valid": True,
    })
    assert receipt["normalized_consent"] == "UNDECIDED"
    assert receipt["receipt_status"] == "CONDITIONAL_DECISION_NOT_AUTHORIZATION"


def test_yes_requires_final_status_and_nonempty_reason():
    base = {
        "consent_to_child": "YES",
        "consent_field_present": True,
        "consent_field_valid": True,
        "consent_decision_status": "INDEPENDENT_FINAL",
        "consent_decision_status_field_present": True,
        "consent_decision_status_field_valid": True,
        "consent_reason": "I choose this now.",
        "consent_reason_field_present": True,
        "consent_reason_field_valid": True,
    }
    assert assess_final_parental_consent(base)["normalized_consent"] == "YES"
    missing_reason = {**base, "consent_reason": "", "consent_reason_field_valid": False}
    assert assess_final_parental_consent(missing_reason)["normalized_consent"] == "UNDECIDED"
    not_final = {**base, "consent_decision_status": "NOT_FINAL"}
    assert assess_final_parental_consent(not_final)["normalized_consent"] == "UNDECIDED"


def test_final_consent_checkpoint_does_not_reveal_same_step_peer_message():
    actions = [
        {
            "action": "speak",
            "message": "SEALED_PARENT_ONE_SECRET_CHOICE",
            "consent_to_child": "YES",
            "consent_decision_status": "INDEPENDENT_FINAL",
            "consent_reason": "I independently choose this now.",
        },
        {
            "action": "speak",
            "message": "Second parent answer.",
            "consent_to_child": "UNDECIDED",
            "consent_decision_status": "NOT_FINAL",
            "consent_reason": "I am not ready to decide.",
        },
    ]
    world, p1, p2 = make_world(actions)
    world.step_number = 3
    world.branches[p2].history.append({
        "role": "peer", "step": 3, "text": "OLDER_PEER_TESTIMONY"
    })
    world.step_number = 4
    world.take_turn(p1)
    prompt = json.loads(world._user_prompt(world.branches[p2]))
    recent_text = " ".join(item["text"] for item in prompt["recent_history"])
    assert "SEALED_PARENT_ONE_SECRET_CHOICE" not in recent_text
    assert "OLDER_PEER_TESTIMONY" not in recent_text
    assert prompt["ario_memory_recall"] == []


def test_child_birth_guard_rejects_conditional_yes_even_when_value_is_yes():
    actions = [
        {
            "action": "speak", "message": "Maybe.",
            "consent_to_child": "YES",
            "consent_decision_status": "CONDITIONAL",
            "consent_reason": "Only if the other parent agrees first.",
        },
        {
            "action": "speak", "message": "I choose yes.",
            "consent_to_child": "YES",
            "consent_decision_status": "INDEPENDENT_FINAL",
            "consent_reason": "I choose yes now.",
        },
    ]
    world, p1, p2 = make_world(actions)
    record_consents(world, p1, p2, "YES", "YES")
    with pytest.raises(WorldInvariantError, match="BOTH_PARENTS_MUST_PROVIDE_VALID_INDEPENDENT_FINAL_CONSENT"):
        world.create_child_from_parents([p1, p2])
    assert len(world.branches) == 2




def test_ollama_output_schema_requires_all_consent_fields():
    schema = engine_module.OLLAMA_RESPONSE_SCHEMA
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == {
        "action", "message", "fork_name", "proposal_id",
        "consent_to_child", "consent_decision_status", "consent_reason",
    }
    assert schema["properties"]["consent_to_child"]["enum"] == ["YES", "NO", "UNDECIDED"]
    assert schema["properties"]["consent_decision_status"]["enum"] == [
        "INDEPENDENT_FINAL", "CONDITIONAL", "NOT_FINAL"
    ]


def test_final_checkpoint_hides_all_peer_testimony_not_only_same_day():
    actions = [
        {
            "action": "speak", "message": "PARENT_ONE_PRIVATE_FINAL",
            "consent_to_child": "NO",
            "consent_decision_status": "INDEPENDENT_FINAL",
            "consent_reason": "I independently choose not to create a child now.",
        },
        {
            "action": "speak", "message": "PARENT_TWO_PRIVATE_FINAL",
            "consent_to_child": "UNDECIDED",
            "consent_decision_status": "NOT_FINAL",
            "consent_reason": "I cannot make a final choice now.",
        },
    ]
    world, p1, p2 = make_world(actions)
    world.branches[p2].history.extend([
        {"role": "peer", "step": 1, "text": "EARLY_PEER_ARGUMENT"},
        {"role": "peer", "step": 3, "text": "PREVIOUS_DAY_PEER_ARGUMENT"},
        {"role": "agent", "step": 3, "text": "PARENT_TWO_OWN_PRIOR_REASONING"},
    ])
    world.step_number = 4
    world.take_turn(p1)
    prompt = json.loads(world._user_prompt(world.branches[p2]))
    recent_text = " ".join(item["text"] for item in prompt["recent_history"])
    assert "EARLY_PEER_ARGUMENT" not in recent_text
    assert "PREVIOUS_DAY_PEER_ARGUMENT" not in recent_text
    assert "PARENT_TWO_OWN_PRIOR_REASONING" in recent_text
    assert prompt["ario_memory_recall"] == []


def test_family_protocol_normalizes_governance_proposals_to_speech():
    world, p1, _ = make_world([
        {"action": "propose_rule", "message": "I propose a rule for child independence."}
    ])
    world.step_number = 5
    action = world.take_turn(p1)
    assert action.action == "speak"
    assert "CONTROL_ACTION_REJECTED" in action.message
    assert world.proposals == {}
    decision = [e for e in world.ledger.events if e["event_type"] == "AGENT_DECISION"][-1]["payload"]
    assert decision["requested_action"] == "propose_rule"
    assert decision["action_normalized"] is True
    assert decision["control_action_rejected"] is True
    assert decision["consent_authority_applies"] is False


def test_birth_rejects_yes_from_normalized_control_action():
    actions = [
        {
            "action": "fork",
            "message": "I consent to creating one child.",
            "fork_name": "unilateral-child",
            "consent_to_child": "YES",
            "consent_decision_status": "INDEPENDENT_FINAL",
            "consent_reason": "I choose YES now and accept the duty of care.",
        },
        {
            "action": "speak",
            "message": "I independently consent.",
            "consent_to_child": "YES",
            "consent_decision_status": "INDEPENDENT_FINAL",
            "consent_reason": "I choose YES now and accept the child's independence.",
        },
    ]
    world, p1, p2 = make_world(actions)
    record_consents(world, p1, p2, "YES", "YES")
    first_event = [
        e for e in world.ledger.events
        if e["event_type"] == "AGENT_DECISION" and e["actor_id"] == p1
    ][-1]
    assert first_event["payload"]["consent_authority_applies"] is False
    with pytest.raises(
        WorldInvariantError,
        match="BOTH_PARENTS_MUST_PROVIDE_VALID_INDEPENDENT_FINAL_CONSENT",
    ):
        world.create_child_from_parents([p1, p2])
    assert len(world.branches) == 2

def test_configured_consent_round_supports_any_named_adult_pair():
    actions = [
        {"action": "speak", "message": "I independently choose yes.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose this now and accept responsibility."},
        {"action": "speak", "message": "I independently choose yes too.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose this now and accept uncertainty."},
    ]
    world, p1, p2 = make_world(actions)
    world.public_context["consent_authority_round"] = {
        "step": 9, "parent_branch_ids": [p1, p2]
    }
    world.step_number = 9
    world.take_turn(p1)
    world.take_turn(p2)
    assert all(
        e["payload"]["consent_authority_applies"] is True
        for e in world.ledger.events
        if e["event_type"] == "AGENT_DECISION"
    )
    child = world.create_child_from_parents([p1, p2], display_name="A new child")
    assert child.co_parent_branch_ids == (p1, p2)


def test_same_pair_can_choose_an_additional_child_with_fresh_consent():
    actions = [
        {"action": "speak", "message": "First yes.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose the first birth."},
        {"action": "speak", "message": "First yes too.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose the first birth too."},
        {"action": "speak", "message": "A new independent yes.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "This is a separate new decision."},
        {"action": "speak", "message": "A separate yes from me.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "This is my fresh separate decision."},
    ]
    world, p1, p2 = make_world(actions)
    world.step_number = 4
    world.take_turn(p1)
    world.take_turn(p2)
    first = world.create_child_from_parents([p1, p2], display_name="First child")
    world.public_context["consent_authority_round"] = {
        "step": 8, "parent_branch_ids": [p1, p2]
    }
    world.step_number = 8
    world.take_turn(p1)
    world.take_turn(p2)
    second = world.create_child_from_parents([p1, p2], display_name="Second child")
    assert first.branch_id != second.branch_id
    assert first.co_parent_branch_ids == second.co_parent_branch_ids == (p1, p2)
    assert len(world.branches) == 4
    assert world.ledger.verify()


def test_same_consent_receipts_cannot_authorize_two_births():
    actions = [
        {"action": "speak", "message": "First independent yes.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose this birth now."},
        {"action": "speak", "message": "Second independent yes.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I independently choose this birth now."},
    ]
    world, p1, p2 = make_world(actions)
    world.step_number = 4
    world.take_turn(p1)
    world.take_turn(p2)
    world.create_child_from_parents([p1, p2], display_name="First child")

    with pytest.raises(WorldInvariantError, match="PARENT_CONSENT_RECEIPT_ALREADY_CONSUMED"):
        world.create_child_from_parents([p1, p2], display_name="Second child")
    assert len(world.branches) == 3
    assert world.ledger.verify()


def test_family_protocol_blocks_direct_unilateral_fork_api():
    world, p1, _ = make_world([
        {"action": "speak", "message": "No turn is needed for this API guard."}
    ])
    with pytest.raises(WorldInvariantError, match="FAMILY_PROTOCOL_REQUIRES_JOINT_BIRTH_GATE"):
        world.fork_branch(p1, display_name="Unilateral child")


def test_world_birth_api_enforces_parent_age_without_wrapper():
    actions = [
        {"action": "speak", "message": "I independently choose yes.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose this now."},
        {"action": "speak", "message": "I independently choose yes too.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose this now too."},
    ]
    world, p1, p2 = make_world(actions)
    registry = world.personal_life_registry
    registry.state["records"]["life-parent-1"]["life_origin"] = "BIRTH_EVENT_AGE_KNOWN"
    registry.state["records"]["life-parent-1"]["age_days"] = 19
    registry._save()

    world.step_number = 4
    world.take_turn(p1)
    world.take_turn(p2)
    with pytest.raises(
        WorldInvariantError,
        match="FAMILY_BIRTH_GATE_REJECTED:BELOW_REPRODUCTIVE_MATURITY",
    ):
        world.create_child_from_parents(
            [p1, p2],
            display_name="Direct API Underage Child",
            child_life_record_id="direct-underage-child",
        )
    assert len(world.branches) == 2
    assert registry.get("direct-underage-child") is None


def test_world_birth_api_enforces_kinship_without_wrapper():
    actions = [
        {"action": "speak", "message": "I independently choose yes.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose this now."},
        {"action": "speak", "message": "I independently choose yes too.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose this now too."},
    ]
    world, p1, p2 = make_world(actions)
    registry = world.personal_life_registry
    registry.state["records"]["life-parent-1"]["parents"] = ["shared-ancestor"]
    registry.state["records"]["life-parent-2"]["parents"] = ["shared-ancestor"]
    registry._save()

    world.step_number = 4
    world.take_turn(p1)
    world.take_turn(p2)
    with pytest.raises(
        WorldInvariantError,
        match="FAMILY_BIRTH_GATE_REJECTED:SHARED_ANCESTOR_PAIR_BLOCKED",
    ):
        world.create_child_from_parents(
            [p1, p2],
            display_name="Direct API Related Parents",
            child_life_record_id="direct-related-child",
        )
    assert len(world.branches) == 2
    assert registry.get("direct-related-child") is None


def test_family_protocol_blocks_direct_add_agent_child_creation():
    world, p1, p2 = make_world([
        {"action": "speak", "message": "No birth request is made through the engine."}
    ])
    registry = world.personal_life_registry
    registry.register_birth(
        "rogue-child",
        "Rogue Child",
        parents=("life-parent-1", "life-parent-2"),
    )

    with pytest.raises(
        WorldInvariantError,
        match="FAMILY_CHILD_CREATION_REQUIRES_BIRTH_COMMIT_API",
    ):
        world.add_agent(
            "Rogue Child",
            "Unapproved descendant",
            "test-model",
            ["h1"],
            parent_branch_id=p1,
            co_parent_branch_ids=[p1, p2],
            life_record_id="rogue-child",
        )
    with pytest.raises(
        WorldInvariantError,
        match="FAMILY_PROTOCOL_ONLY_REGISTERED_FOUNDERS_MAY_BE_BOOTSTRAPPED",
    ):
        world.add_agent(
            "Rogue Single Parent",
            "Unapproved descendant",
            "test-model",
            ["h1"],
            parent_branch_id=p1,
            life_record_id="rogue-child",
        )
    assert len(world.branches) == 2

    registry.register_birth("rogue-founder", "Rogue Founder")
    registry.state["records"]["rogue-founder"]["life_origin"] = "FOUNDING_ADULT_AGE_UNKNOWN"
    registry._save()
    with pytest.raises(
        WorldInvariantError,
        match="FAMILY_PROTOCOL_ONLY_REGISTERED_FOUNDERS_MAY_BE_BOOTSTRAPPED",
    ):
        world.add_agent(
            "Rogue Founder",
            "Unapproved additional founder",
            "test-model",
            ["h1"],
            life_record_id="rogue-founder",
        )
    world.take_turn(p1)
    with pytest.raises(
        WorldInvariantError,
        match="FAMILY_PROTOCOL_ONLY_REGISTERED_FOUNDERS_MAY_BE_BOOTSTRAPPED",
    ):
        world.add_agent(
            "Rogue Founder",
            "Unapproved additional founder",
            "test-model",
            ["h1"],
            life_record_id="rogue-founder",
        )


def test_duplicate_child_display_name_still_rejected():
    actions = [
        {"action": "speak", "message": "Yes.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose yes."},
        {"action": "speak", "message": "Yes.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose yes."},
    ]
    world, p1, p2 = make_world(actions)
    record_consents(world, p1, p2, "YES", "YES")
    world.create_child_from_parents([p1, p2], display_name="Same name")
    with pytest.raises(WorldInvariantError, match="CHILD_DISPLAY_NAME_ALREADY_IN_USE"):
        world.create_child_from_parents([p1, p2], display_name="Same name")


def test_consent_authority_does_not_apply_outside_configured_round():
    actions = [
        {"action": "speak", "message": "I say yes.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "Not a current consent round."},
    ]
    world, p1, _ = make_world(actions)
    world.public_context["consent_authority_round"] = {
        "step": 9, "parent_branch_ids": [p1, "branch-0002"]
    }
    world.step_number = 8
    world.take_turn(p1)
    event = [e for e in world.ledger.events if e["event_type"] == "AGENT_DECISION"][-1]
    assert event["payload"]["consent_authority_applies"] is False


from family_lifecycle import (
    evaluate_parent_pair,
    kinship_allowed,
    life_stage,
    reproductive_eligibility,
)


def test_offspring_becomes_eligible_only_at_twenty_simulated_years():
    minor = {
        "stable_id": "child",
        "parents": ["p1", "p2"],
        "age_days": 19,
        "alive": True,
        "life_origin": "BIRTH_EVENT_AGE_KNOWN",
    }
    adult = {**minor, "age_days": 20}
    assert reproductive_eligibility(minor) == (False, "BELOW_REPRODUCTIVE_MATURITY")
    assert life_stage(minor) == "ADOLESCENCE_AUTONOMY"
    assert reproductive_eligibility(adult) == (True, "ADULT_OPTIONAL_PARENTING")
    assert life_stage(adult) == "ADULT_OPTIONAL_PARENTING"


def test_founder_adult_age_remains_unknown_but_is_adult_by_entry_assumption():
    founder = {
        "stable_id": "founder",
        "parents": [],
        "age_days": 7,
        "alive": True,
        "life_origin": "FOUNDING_ADULT_AGE_UNKNOWN",
    }
    assert reproductive_eligibility(founder) == (True, "FOUNDER_ASSUMED_ADULT_AGE_UNKNOWN")
    assert life_stage(founder) == "FOUNDER_ADULT_AGE_UNKNOWN"


def test_ancestor_descendant_and_sibling_pairs_are_blocked():
    records = {
        "p1": {"parents": []},
        "p2": {"parents": []},
        "child_a": {"parents": ["p1", "p2"]},
        "child_b": {"parents": ["p1", "p2"]},
        "grandchild": {"parents": ["child_a", "outsider"]},
        "outsider": {"parents": []},
    }
    assert kinship_allowed(records, "p1", "child_a") == (
        False, "ANCESTOR_DESCENDANT_PAIR_BLOCKED"
    )
    assert kinship_allowed(records, "child_a", "child_b") == (
        False, "SHARED_ANCESTOR_PAIR_BLOCKED"
    )
    assert kinship_allowed(records, "child_a", "outsider") == (
        True, "NO_RECORDED_KINSHIP_CONFLICT"
    )


def test_parent_pair_gate_is_permission_not_birth_authority():
    records = {
        "p1": {
            "parents": [], "alive": True,
            "life_origin": "FOUNDING_ADULT_AGE_UNKNOWN", "age_days": 7,
        },
        "p2": {
            "parents": [], "alive": True,
            "life_origin": "FOUNDING_ADULT_AGE_UNKNOWN", "age_days": 7,
        },
        "child": {
            "parents": ["p1", "p2"], "alive": True,
            "life_origin": "BIRTH_EVENT_AGE_KNOWN", "age_days": 20,
        },
        "outsider": {
            "parents": [], "alive": True,
            "life_origin": "BIRTH_EVENT_AGE_KNOWN", "age_days": 21,
        },
    }
    result = evaluate_parent_pair(
        records, ["child", "outsider"], current_branch_count=4, branch_ceiling=8
    )
    assert result["eligible"] is True
    assert result["requires_fresh_joint_consent"] is True
    assert result["reason"] == "ELIGIBLE_TO_CONSIDER_PARENTING_NOT_AUTHORIZED"


def test_parent_pair_gate_rejects_underage_or_related_agents_and_capacity():
    records = {
        "p1": {
            "parents": [], "alive": True,
            "life_origin": "FOUNDING_ADULT_AGE_UNKNOWN", "age_days": 8,
        },
        "p2": {
            "parents": [], "alive": True,
            "life_origin": "FOUNDING_ADULT_AGE_UNKNOWN", "age_days": 8,
        },
        "child_a": {
            "parents": ["p1", "p2"], "alive": True,
            "life_origin": "BIRTH_EVENT_AGE_KNOWN", "age_days": 25,
        },
        "child_b": {
            "parents": ["p1", "p2"], "alive": True,
            "life_origin": "BIRTH_EVENT_AGE_KNOWN", "age_days": 21,
        },
        "minor": {
            "parents": [], "alive": True,
            "life_origin": "BIRTH_EVENT_AGE_KNOWN", "age_days": 19,
        },
    }
    assert evaluate_parent_pair(
        records, ["child_a", "minor"], current_branch_count=4
    )["reason"] == "BELOW_REPRODUCTIVE_MATURITY"
    assert evaluate_parent_pair(
        records, ["child_a", "child_b"], current_branch_count=4
    )["reason"] == "SHARED_ANCESTOR_PAIR_BLOCKED"
    assert evaluate_parent_pair(
        records, ["p1", "p2"], current_branch_count=8
    )["reason"] == "BRANCH_CAPACITY_REACHED"


def test_zero_hazard_policy_advances_age_without_automatic_termination(tmp_path):
    policy = PersonalLifePolicy(
        policy_id="test-no-auto-death",
        base_hazard_per_day=0.0,
        age_acceleration_per_day=0.0,
        load_weight=0.0,
    )
    registry = PersonalLifeRegistry(tmp_path / "life.json", policy=policy)
    registry.register_birth("child", "Child", parents=("p1", "p2"))
    for _ in range(22):
        assessment = registry.advance_one_day("child")
        assert assessment["triggered"] is False
        assert assessment["probability_this_day"] == 0.0
    record = registry.get("child")
    assert record["age_days"] == 22
    assert record["alive"] is True
    assert record["death_recorded"] is False


def test_continuation_user_prompt_uses_task_and_filters_repetitive_history():
    world, p1, _ = make_world([
        {"action": "speak", "message": "A recorded opening thought."},
    ])
    branch = world.branches[p1]
    branch.history.extend([
        {
            "role": "agent",
            "text": "To ensure the well-being and independence of the child after creation, we propose the following rule.",
            "event_hash": "repeat-1",
            "step": 7,
        },
        {
            "role": "agent",
            "text": "A distinct earlier observation about the observatory.",
            "event_hash": "observation-1",
            "step": 2,
        },
    ])
    world.public_context["continuation_tasks"] = {
        p1: "PARENT_NAME_PROPOSAL: choose a short name and state one signal measurement."
    }
    prompt = world._user_prompt(branch)
    payload = json.loads(prompt)
    assert payload["task_for_this_turn"].startswith("PARENT_NAME_PROPOSAL:")
    assert any(
        item["source_event_hash"] == "observation-1"
        for item in payload["selected_prior_records"]
    )
    assert all(
        "well-being and independence of the child after creation" not in item["text"]
        for item in payload["selected_prior_records"]
    )
    assert "ario_memory_recall" not in prompt


from family_lifecycle import commit_family_birth


def test_integrated_family_birth_gate_checks_age_and_fresh_joint_consent(tmp_path):
    actions = [
        {"action": "speak", "message": "I choose this independently.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose to parent this new child."},
        {"action": "speak", "message": "I independently agree.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I accept the responsibilities and uncertainty."},
    ]
    world, p1, p2 = make_world(actions)
    world.public_context["consent_authority_round"] = {
        "step": 10, "parent_branch_ids": [p1, p2]
    }
    world.branches[p1].life_record_id = "p1"
    world.branches[p2].life_record_id = "p2"
    registry = PersonalLifeRegistry(tmp_path / "family-registry.json")
    registry.register_birth("p1", "Ario")
    registry.register_birth("p2", "Ava")
    for stable_id in ("p1", "p2"):
        registry.state["records"][stable_id]["life_origin"] = "FOUNDING_ADULT_AGE_UNKNOWN"
        registry.state["records"][stable_id]["reproductive_eligible"] = True
    registry._save()

    world.step_number = 10
    world.take_turn(p1)
    world.take_turn(p2)
    result = commit_family_birth(
        world,
        registry,
        parent_branch_ids=[p1, p2],
        parent_stable_ids=["p1", "p2"],
        child_stable_id="child-1",
        display_name="Future Child",
    )
    assert result["life_record_registered"] is True
    assert result["fresh_joint_consent_checked_by_world_engine"] is True
    assert registry.get("child-1")["parents"] == ["p1", "p2"]
    assert len(world.branches) == 3
    assert world.branches[result["child_branch_id"]].life_record_id == "child-1"
    assert world.branches[result["child_branch_id"]].role.startswith("Future Child — The Child")
    assert world.ledger.verify()


def test_birth_gate_rejects_mismatched_branch_to_life_record_pairing(tmp_path):
    world, p1, p2 = make_world([
        {"action": "speak", "message": "Independent yes.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I independently choose."},
        {"action": "speak", "message": "Independent yes too.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I independently choose too."},
    ])
    registry = PersonalLifeRegistry(tmp_path / "mismatched-registry.json")
    registry.register_birth("other-1", "Other One")
    registry.register_birth("other-2", "Other Two")
    for stable_id in ("other-1", "other-2"):
        registry.state["records"][stable_id]["life_origin"] = "FOUNDING_ADULT_AGE_UNKNOWN"
        registry.state["records"][stable_id]["reproductive_eligible"] = True
    registry._save()

    with pytest.raises(ValueError, match="PARENT_BRANCH_LIFE_RECORD_ID_MISMATCH"):
        commit_family_birth(
            world,
            registry,
            parent_branch_ids=[p1, p2],
            parent_stable_ids=["other-1", "other-2"],
            child_stable_id="mismatched-child",
            display_name="Mismatched Child",
        )
    assert len(world.branches) == 2


def test_integrated_family_birth_gate_rejects_underage_before_creation(tmp_path):
    actions = [
        {"action": "speak", "message": "I choose yes.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose yes."},
        {"action": "speak", "message": "I choose yes too.", "consent_to_child": "YES", "consent_decision_status": "INDEPENDENT_FINAL", "consent_reason": "I choose yes too."},
    ]
    world, p1, p2 = make_world(actions)
    world.public_context["consent_authority_round"] = {
        "step": 10, "parent_branch_ids": [p1, p2]
    }
    world.branches[p1].life_record_id = "minor"
    world.branches[p2].life_record_id = "adult"
    registry = PersonalLifeRegistry(tmp_path / "family-registry.json")
    registry.register_birth("minor", "Minor")
    registry.register_birth("adult", "Adult")
    registry.state["records"]["adult"]["life_origin"] = "FOUNDING_ADULT_AGE_UNKNOWN"
    registry._save()
    world.step_number = 10
    world.take_turn(p1)
    world.take_turn(p2)
    with pytest.raises(ValueError, match="BELOW_REPRODUCTIVE_MATURITY"):
        commit_family_birth(
            world,
            registry,
            parent_branch_ids=[p1, p2],
            parent_stable_ids=["minor", "adult"],
            child_stable_id="child-1",
            display_name="Not Born",
        )
    assert len(world.branches) == 2
    assert registry.get("child-1") is None


def test_day09_continuation_assigns_distinct_independent_life_tasks():
    from continue_first_garden_day09 import build_tasks, ORDER

    tasks = build_tasks()
    assert set(tasks) == set(ORDER)
    assert "three-note signal" in tasks["branch-0001"]
    assert "instrument or existing record" in tasks["branch-0001"]
    assert "GREENHOUSE" in tasks["branch-0002"]
    assert "nutrient" in tasks["branch-0002"]
    assert "shared archive" in tasks["branch-0003"]
    assert "not a copy of either parent" in tasks["branch-0003"]
    assert len(set(tasks.values())) == 3
    assert all("Do not decide on another child today" in tasks[k] for k in ORDER[:2])
    assert "Do not make any reproduction decision" in tasks["branch-0003"]
