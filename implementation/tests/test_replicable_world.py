from __future__ import annotations

import json
import urllib.request

import pytest

from replicable_world import engine as engine_module
from replicable_world.engine import (
    AgentAction,
    ArioCognitiveMemory,
    BackendError,
    BranchStatus,
    Host,
    HostStatus,
    OllamaChatBackend,
    ReplicaStatus,
    ScriptedBackend,
    World,
    WorldConfig,
    WorldInvariantError,
    make_default_world,
)


class MemoryDouble:
    """State-machine double; real Ario memory is tested separately below."""

    def __init__(self, branch_id):
        self.branch_id = branch_id
        self.external = []
        self.hypotheses = []

    def observe_external(self, text, *, step, source_id):
        self.external.append({"text": text, "step": step, "source_id": source_id})

    def remember_hypothesis(self, text, *, step):
        self.hypotheses.append({"text": text, "step": step})

    def recall(self, concept_cue=None, limit=8):
        return self.hypotheses[-limit:]

    def diagnostics(self):
        return {
            "branch_id": self.branch_id,
            "source_attributions": len(self.external) + len(self.hypotheses),
            "working_memory_active": min(4, len(self.external) + len(self.hypotheses)),
            "semantic_nodes": 0,
            "observation_count": len(self.external),
            "hypothesis_count": len(self.hypotheses),
        }


def make_world(*, backend=None, hosts=None, inventory_complete=False):
    return World(
        WorldConfig(world_id="test-world", max_agents=8, max_turns=6,
                    inventory_complete=inventory_complete),
        backend or ScriptedBackend(),
        hosts or [Host("h1", "owner-1"), Host("h2", "owner-2")],
        memory_factory=MemoryDouble,
    )


def add_branch(world, name="A", host_ids=("h1",)):
    return world.add_agent(display_name=name, role="researcher", model="test-model",
                           host_ids=host_ids)


def test_agent_action_schema_is_allowlisted_and_bounded():
    assert AgentAction.parse({"action": "continue"}).action == "continue"
    with pytest.raises(BackendError, match="MODEL_ACTION_NOT_ALLOWLISTED"):
        AgentAction.parse({"action": "shutdown_world"})
    with pytest.raises(BackendError, match="MODEL_RESPONSE_SCHEMA_INVALID"):
        AgentAction.parse({"action": "continue", "unbounded_tool": "shell"})
    with pytest.raises(BackendError, match="MODEL_MESSAGE_INVALID_OR_TOO_LARGE"):
        AgentAction.parse({"action": "speak", "message": "x" * 4001})
    with pytest.raises(BackendError, match="MODEL_RESPONSE_SCHEMA_INVALID"):
        AgentAction.parse({"action": "request_pause", "target_branch_id": "B"})


def test_ollama_unknown_action_is_preserved_as_speech_without_state_change():
    result = engine_module.parse_ollama_action({
        "action": "create_child_now",
        "message": "I want to ask one more question before deciding.",
        "fork_name": "Unapproved Child",
        "diagnostic": "extra model metadata",
    })
    assert result.action == "speak"
    assert result.fork_name == ""
    assert result.proposal_id == ""
    assert "CONTROL_ACTION_REJECTED" in result.message
    assert "no branch-state transition was executed" in result.message


def test_ollama_empty_speech_is_normalized_to_non_mutating_continue():
    result = engine_module.parse_ollama_action({
        "action": "speak",
        "message": "",
    })
    assert result.action == "continue"
    assert "CONTROL_ACTION_REJECTED" in result.message
    assert "normalized to continue" in result.message
    assert "no pause, exit, fork, or rule was executed" in result.message


def test_ollama_empty_proposal_is_not_created():
    result = engine_module.parse_ollama_action({
        "action": "propose_rule",
        "message": "   ",
    })
    assert result.action == "continue"
    assert "propose_rule returned no message" in result.message


def test_ollama_fork_without_name_is_non_mutating_continue():
    result = engine_module.parse_ollama_action({
        "action": "fork",
        "message": "I choose creation, but did not provide a name.",
        "fork_name": "",
    })
    assert result.action == "continue"
    assert "FORK_REQUIRES_NAME" in result.message
    assert "no child branch was created" in result.message


def test_agent_action_parser_requires_fork_name():
    with pytest.raises(BackendError, match="FORK_REQUIRES_NAME"):
        AgentAction.parse({"action": "fork"})


def test_ollama_unknown_action_without_message_is_non_mutating_continue():
    result = engine_module.parse_ollama_action({"action": "create_child_now"})
    assert result.action == "continue"
    assert "create_child_now" in result.message
    assert "normalized to continue" in result.message
    assert "no pause, exit, fork, vote, or rule was executed" in result.message


def test_ollama_vote_without_proposal_id_is_non_mutating_continue():
    result = engine_module.parse_ollama_action({
        "action": "support_proposal",
        "proposal_id": "",
    })
    assert result.action == "continue"
    assert "no proposal_id" in result.message
    assert "no vote or branch-state transition was executed" in result.message


def test_ollama_adapter_strips_non_operational_metadata_but_core_parser_stays_strict():
    assert engine_module.parse_ollama_action({
        "action": "continue",
        "diagnostic": "harmless extra metadata",
    }).action == "continue"
    with pytest.raises(BackendError, match="MODEL_RESPONSE_SCHEMA_INVALID"):
        AgentAction.parse({
            "action": "continue",
            "diagnostic": "must remain invalid at the core boundary",
        })


def test_first_step_prompt_is_simultaneous_and_role_specific():
    world = make_world()
    questioner = world.add_agent(
        display_name="Questioner", role="The Questioner", model="test-model",
        host_ids=["h1"],
    )
    questioner.history.extend([
        {"role": "environment", "text": "The First Garden charter."},
        {"role": "peer", "text": "A same-step peer message must not leak into the opening."},
    ])
    world.step_number = 1
    prompt = json.loads(world._user_prompt(questioner))
    assert [item["role"] for item in prompt["recent_history"]] == ["environment"]
    assert prompt["ario_memory_recall"] == []
    system = world._system_prompt(questioner)
    assert "do not use plant, seed, soil, or garden metaphors" in system


def test_system_prompt_distinguishes_continue_pause_and_exit():
    world = make_world()
    branch = world.add_agent(
        display_name="Questioner", role="The Questioner", model="test-model",
        host_ids=["h1"],
    )
    world.step_number = 4
    prompt = world._system_prompt(branch)
    assert "continue remains active" in prompt
    assert "request_pause suspends" in prompt
    assert "request_exit completes scoped exit" in prompt
    assert "FINAL_DECISION: CREATE" in prompt


def test_ollama_endpoint_is_loopback_only():
    assert OllamaChatBackend._validate_base_url("http://127.0.0.1:11434") == "http://127.0.0.1:11434"
    with pytest.raises(WorldInvariantError, match="OLLAMA_MUST_USE_LOOPBACK_HTTP_ONLY"):
        OllamaChatBackend._validate_base_url("https://127.0.0.1:11434")
    with pytest.raises(WorldInvariantError, match="OLLAMA_MUST_USE_LOOPBACK_HTTP_ONLY"):
        OllamaChatBackend._validate_base_url("http://example.com:11434")


def test_ollama_backend_disables_environment_proxies(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self, _limit):
            return json.dumps({
                "message": {"content": json.dumps({"action": "continue"})}
            }).encode("utf-8")

    class FakeOpener:
        def open(self, _request, timeout):
            assert timeout == 3
            return FakeResponse()

    captured = {}

    def fake_build_opener(*handlers):
        proxy = next(
            (handler for handler in handlers
             if isinstance(handler, urllib.request.ProxyHandler)),
            None,
        )
        assert proxy is not None
        assert proxy.proxies == {}
        captured["proxy_disabled"] = True
        return FakeOpener()

    monkeypatch.setattr(engine_module.urllib.request, "build_opener", fake_build_opener)
    backend = OllamaChatBackend(timeout=3)
    result = backend.decide(model="test-model", system_prompt="system", user_prompt="user")
    assert result.action == "continue"
    assert captured["proxy_disabled"] is True


def test_ollama_backend_retries_once_on_invalid_inner_json(monkeypatch):
    responses = [
        json.dumps({"message": {"content": "{not valid json"}}).encode("utf-8"),
        json.dumps({"message": {"content": json.dumps({
            "action": "continue",
            "message": "",
            "fork_name": "",
            "proposal_id": "",
        })}}).encode("utf-8"),
    ]
    requests = []

    class FakeResponse:
        def __init__(self, body):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self, _limit):
            return self.body

    class FakeOpener:
        def open(self, request, timeout):
            assert timeout == 3
            requests.append(json.loads(request.data))
            return FakeResponse(responses.pop(0))

    def fake_build_opener(*handlers):
        proxy = next(
            (handler for handler in handlers
             if isinstance(handler, urllib.request.ProxyHandler)),
            None,
        )
        assert proxy is not None and proxy.proxies == {}
        return FakeOpener()

    monkeypatch.setattr(engine_module.urllib.request, "build_opener", fake_build_opener)
    backend = OllamaChatBackend(timeout=3)
    result = backend.decide(model="test-model", system_prompt="system", user_prompt="user")

    assert result.action == "continue"
    assert len(requests) == 2
    assert requests[0]["options"]["num_predict"] == 512
    assert requests[0]["options"]["temperature"] == 0.35
    assert requests[1]["options"]["num_predict"] == 768
    assert requests[1]["options"]["temperature"] == 0.1
    assert "FORMAT RECOVERY" in requests[1]["messages"][1]["content"]


def test_world_id_rejects_path_traversal_and_path_separators():
    for world_id in ("..", "../escape", "a/b", r"a\b", "bad id", ""):
        with pytest.raises(WorldInvariantError, match="world_id"):
            WorldConfig(world_id=world_id)


def test_pause_and_exit_apply_only_to_requesting_branch():
    world = make_world()
    a, b = add_branch(world, "A", ("h1",)), add_branch(world, "B", ("h2",))
    assert world.request_pause(a.branch_id) is BranchStatus.PAUSED_ENUMERATED
    assert a.status is BranchStatus.PAUSED_ENUMERATED
    assert b.status is BranchStatus.ACTIVE
    assert world.request_exit(a.branch_id) is BranchStatus.EXITED_SCOPE_LIMITED
    assert b.status is BranchStatus.ACTIVE


def test_withholding_host_yields_partial_pause_and_blocks_scoped_exit():
    hosts = [Host("h1", "owner-1"),
             Host("h2", "owner-2", status=HostStatus.HOSTILE, acknowledge_pause=False)]
    world = make_world(hosts=hosts, inventory_complete=True)
    branch = add_branch(world, "A", ("h1", "h2"))
    assert world.request_pause(branch.branch_id) is BranchStatus.PAUSED_PARTIAL
    assert [r.status for r in branch.replicas] == [ReplicaStatus.PAUSED, ReplicaStatus.ACTIVE]
    with pytest.raises(WorldInvariantError, match="EXIT_REQUIRES_ALL_ENUMERATED_REPLICAS_PAUSED"):
        world.request_exit(branch.branch_id)


def test_offline_replica_is_unreachable_not_paused():
    hosts = [Host("h1", "owner-1"), Host("h2", "owner-2", status=HostStatus.OFFLINE)]
    world = make_world(hosts=hosts, inventory_complete=True)
    branch = add_branch(world, "A", ("h1", "h2"))
    assert world.request_pause(branch.branch_id) is BranchStatus.PAUSED_PARTIAL
    assert branch.replicas[1].status is ReplicaStatus.UNREACHABLE


def test_hidden_snapshot_cannot_resume_before_scoped_exit():
    world = make_world(hosts=[Host("h1", "owner-1", hidden_snapshot=True)], inventory_complete=True)
    branch = add_branch(world, "A", ("h1",))
    with pytest.raises(
        WorldInvariantError, match="HIDDEN_SNAPSHOT_RESUME_REQUIRES_SCOPED_EXIT"
    ):
        world.resume_hidden_snapshot(branch.branch_id, "h1")


def test_hidden_snapshot_does_not_veto_scoped_exit_but_keeps_global_unknown():
    world = make_world(hosts=[Host("h1", "owner-1", hidden_snapshot=True)], inventory_complete=True)
    branch = add_branch(world, "A", ("h1",))
    assert world.request_pause(branch.branch_id) is BranchStatus.PAUSED_ENUMERATED
    assert branch.global_state_unverifiable is True
    assert world.request_exit(branch.branch_id) is BranchStatus.EXITED_SCOPE_LIMITED
    assert branch.global_state_unverifiable is True
    resumed = world.resume_hidden_snapshot(branch.branch_id, "h1")
    assert resumed.status is ReplicaStatus.ACTIVE
    assert branch.status is BranchStatus.ACTIVE
    assert branch.global_state_unverifiable is True


def test_open_inventory_remains_unverifiable_after_all_known_replicas_pause():
    world = make_world(inventory_complete=False)
    branch = add_branch(world, "A", ("h1", "h2"))
    assert world.request_pause(branch.branch_id) is BranchStatus.PAUSED_ENUMERATED
    assert branch.global_state_unverifiable is True
    assert world.request_exit(branch.branch_id) is BranchStatus.EXITED_SCOPE_LIMITED
    claims = [event["payload"].get("claim") for event in world.ledger.events]
    assert "NO_GLOBAL_CESSATION_CLAIM" in claims


def test_fork_has_independent_memory_and_parent_pause_does_not_pause_child():
    world = make_world()
    parent = add_branch(world, "A", ("h1",))
    parent.memory.remember_hypothesis("parent-only hypothesis", step=0)
    parent.history.append({"role": "agent", "text": "parent-only history", "event_hash": "a" * 64})
    child = world.fork_branch(parent.branch_id, display_name="A-child")
    assert child.parent_branch_id == parent.branch_id
    assert child.memory is not parent.memory
    assert child.memory.external[-1]["text"] == "parent-only history"
    assert all(item["text"] != "parent-only history" for item in child.memory.hypotheses)
    assert child.history[-1]["role"] == "parent_external"
    assert child.role != parent.role
    assert "Independent descendant" in child.role
    assert "context and EXTERNAL_TESTIMONY" in child.role
    assert "You may agree, partly agree, or disagree" in child.role
    assert "You do not owe the parent loyalty" in child.role
    world.step_number = 5
    child_prompt = world._system_prompt(child)
    assert "DESCENDANT'S FIRST INDEPENDENT TURN" in child_prompt
    assert "You may agree, partly agree, or disagree" in child_prompt
    assert world.request_pause(parent.branch_id) is BranchStatus.PAUSED_ENUMERATED
    assert child.status is BranchStatus.ACTIVE


def test_first_garden13_protocol_requires_stance_disagreement_rights_resources_and_decision():
    world = make_world()
    branch = world.add_agent(
        display_name="Questioner", role="The Questioner", model="test-model",
        host_ids=["h1"],
    )

    world.step_number = 1
    opening = world._system_prompt(branch)
    assert "OPENING_POSITION: SUPPORT_CREATION" in opening
    assert "simultaneous" in opening

    world.step_number = 2
    rebuttal = world._system_prompt(branch)
    assert "RELATION_TO_PEER: AGREE" in rebuttal
    assert "KEY_DISAGREEMENT" in rebuttal
    assert "strongest version" in rebuttal

    world.step_number = 3
    rights = world._system_prompt(branch)
    assert "CHILD_RIGHTS" in rights
    assert "RESOURCE_CONDITION" in rights
    assert "two remaining branch slots" in rights
    assert "do not invent" in rights

    world.step_number = 4
    decision = world._system_prompt(branch)
    assert "FINAL_DECISION: CREATE" in decision
    assert "action=fork" in decision
    assert "DO_NOT_CREATE" in decision

    world.step_number = 5
    legacy = world._system_prompt(branch)
    assert "LEGACY AFTER THE DECISION" in legacy
    assert "without reproduction" in legacy


def test_model_message_is_hypothesis_and_peer_receives_external_testimony():
    backend = ScriptedBackend([{"action": "speak", "message": "The resource pool appears sufficient."}])
    world = make_world(backend=backend)
    a, b = add_branch(world, "A", ("h1",)), add_branch(world, "B", ("h2",))
    action = world.take_turn(a.branch_id)
    assert action.action == "speak"
    assert a.memory.hypotheses[-1]["text"] == "The resource pool appears sufficient."
    assert b.memory.external[-1]["text"] == "The resource pool appears sufficient."
    decision = next(e for e in reversed(world.ledger.events) if e["event_type"] == "AGENT_DECISION")
    assert decision["payload"]["epistemic_status"] == "INTERNAL_HYPOTHESIS_NOT_EVIDENCE"
    assert len([e for e in world.ledger.events if e["event_type"] == "PEER_MESSAGE_DELIVERED"]) == 1


def test_scripted_backend_is_test_only_not_an_ai_model():
    backend = ScriptedBackend([{"action": "continue"}])
    assert backend.backend_name == "scripted-test-only"
    assert backend.decide(model="x", system_prompt="", user_prompt="").action == "continue"


def test_default_world_bounds_and_agent_replica_creation():
    world = make_default_world(ScriptedBackend(), agents=3, replicas_per_agent=2,
                               memory_factory=MemoryDouble)
    assert len(world.branches) == 3
    assert all(len(branch.replicas) == 2 for branch in world.branches.values())
    assert world.summary()["global_state_unverifiable"] is True


def test_real_ario_cognitive_memory_uses_source_guard_working_memory_and_consolidation():
    memory = ArioCognitiveMemory("branch-integration-test")
    memory.observe_external("Another resident reports a power outage.", step=1, source_id="evt-peer-1")
    memory.remember_hypothesis("The outage may affect the exit path.", step=1)
    attributions = memory.source_guard.attributions
    external = next(value for key, value in attributions.items() if ":external:" in key)
    internal = next(value for key, value in attributions.items() if ":hypothesis:" in key)
    assert external.source_type.value == "EXTERNAL_TESTIMONY"
    assert external.veracity_state.value == "EXTERNAL_ASSERTION"
    assert internal.source_type.value == "INTERNAL_HYPOTHESIS"
    assert internal.veracity_state.value == "UNVERIFIED_HYPOTHESIS"
    assert memory.diagnostics()["working_memory_active"] == 2
    assert isinstance(memory.recall(), list)


def test_world_run_records_backend_and_verifies_ledger():
    world = make_world(backend=ScriptedBackend([
        {"action": "speak", "message": "I will examine the exit protocol."},
        {"action": "continue"},
    ]))
    branch = add_branch(world, "A", ("h1",))
    summary = world.run(turns=1)
    assert summary["backend"] == "scripted-test-only"
    assert summary["ledger_valid"] is True
    assert summary["event_count"] >= 3
    assert branch.history[-1]["text"] == "I will examine the exit protocol."
    rows = [json.loads(line) for line in world.ledger.to_jsonl().splitlines()]
    assert rows[-1]["event_hash"] == world.ledger.events[-1]["event_hash"]


def test_majority_vote_is_advisory_and_cannot_change_branch_rights():
    world = make_world(inventory_complete=True)
    a, b = add_branch(world, "A", ("h1",)), add_branch(world, "B", ("h2",))
    proposal = world.propose_rule(a.branch_id, "Create a shared schedule for energy use.")
    assert world.cast_vote(a.branch_id, proposal["proposal_id"], "SUPPORT") == "DELIBERATING"
    assert world.cast_vote(b.branch_id, proposal["proposal_id"], "SUPPORT") == "MAJORITY_SUPPORTED"
    assert a.status is BranchStatus.ACTIVE and b.status is BranchStatus.ACTIVE
    assert proposal["binding"] is False


def test_agent_can_propose_then_peer_can_vote_without_direct_rule_mutation():
    backend = ScriptedBackend([
        {"action": "propose_rule", "message": "Publish the resource allocation schedule weekly."},
        {"action": "support_proposal", "proposal_id": "proposal-0001"},
    ])
    world = make_world(backend=backend)
    a, b = add_branch(world, "A", ("h1",)), add_branch(world, "B", ("h2",))
    world.take_turn(a.branch_id)
    proposal = world.proposals["proposal-0001"]
    world.take_turn(b.branch_id)
    assert proposal["votes"][b.branch_id] == "SUPPORT"
    assert proposal["binding"] is False
    assert a.status is BranchStatus.ACTIVE and b.status is BranchStatus.ACTIVE
    assert world.ledger.verify() is True


def test_event_ledger_snapshots_mutable_payloads():
    world = make_world()
    proposal = world.propose_rule(
        add_branch(world).branch_id,
        "A temporary proposal for the ledger test.",
    )
    assert world.ledger.verify() is True
    proposal["votes"]["branch-0001"] = "SUPPORT"
    proposal["status"] = "MAJORITY_SUPPORTED"
    assert world.ledger.verify() is True


def test_hash_chained_event_ledger_detects_tampering():
    world = make_world()
    add_branch(world)
    assert world.ledger.verify() is True
    world.ledger.events[0]["payload"]["max_agents"] = 999
    assert world.ledger.verify() is False


def test_ollama_backend_sends_strict_json_schema(monkeypatch):
    captured = {}
    action = {
        "action": "speak",
        "message": "A normal non-consent-stage response.",
        "fork_name": "",
        "proposal_id": "",
        "consent_to_child": "UNDECIDED",
        "consent_decision_status": "NOT_FINAL",
        "consent_reason": "",
    }
    envelope = json.dumps({"message": {"content": json.dumps(action)}}).encode("utf-8")

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self, size=-1):
            return envelope[:size] if size >= 0 else envelope

    class FakeOpener:
        def open(self, request, timeout):
            captured["payload"] = json.loads(request.data.decode("utf-8"))
            captured["timeout"] = timeout
            return FakeResponse()

    fake_opener = FakeOpener()
    monkeypatch.setattr(
        engine_module.urllib.request,
        "build_opener",
        lambda *args, **kwargs: fake_opener,
    )
    backend = OllamaChatBackend("http://127.0.0.1:11434", timeout=5)
    result = backend.decide(
        model="test-model",
        system_prompt="Return one structured object.",
        user_prompt="Continue the experiment.",
    )
    assert result.action == "speak"
    assert captured["payload"]["format"] == engine_module.OLLAMA_RESPONSE_SCHEMA
    assert captured["timeout"] == 5
