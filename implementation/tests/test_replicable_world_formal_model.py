from replicable_world.engine import (
    BranchStatus, Host, HostStatus, ReplicaStatus, ScriptedBackend, World, WorldConfig
)
from replicable_world.formal_model import (
    BranchPhase, BranchState, HostMode, ModelTransitionError, ReplicaSlot,
    assert_invariants, enumerate_initial_states, request_exit, request_pause,
    resume_hidden_snapshot,
)


class MemoryDouble:
    def __init__(self, branch_id):
        self.branch_id = branch_id
        self.hypotheses = []
        self.external = []

    def remember_hypothesis(self, text, *, step):
        self.hypotheses.append({"text": text, "step": step})

    def observe_external(self, text, *, step, source_id):
        self.external.append({"text": text, "step": step, "source_id": source_id})

    def recall(self, concept_cue=None, limit=8):
        return self.hypotheses[-limit:]

    def diagnostics(self):
        return {"branch_id": self.branch_id, "working_memory_active": min(4, len(self.hypotheses) + len(self.external))}


def _world(state):
    mapping = {
        HostMode.COOPERATIVE: (HostStatus.ACTIVE, True),
        HostMode.OFFLINE: (HostStatus.OFFLINE, True),
        HostMode.WITHHOLDING: (HostStatus.HOSTILE, False),
    }
    hosts, host_ids = [], []
    for index, slot in enumerate(state.replicas):
        host_id = f"h{index}"
        status, acknowledge = mapping[slot.host_mode]
        hosts.append(Host(host_id, f"owner-{index}", status=status,
                          acknowledge_pause=acknowledge, hidden_snapshot=slot.hidden_snapshot))
        host_ids.append(host_id)
    world = World(
        WorldConfig("formal-differential", max_agents=8, max_turns=4,
                    inventory_complete=state.inventory_complete_assumption),
        ScriptedBackend(), hosts, memory_factory=MemoryDouble,
    )
    branch = world.add_agent("subject", "test resident", "test-model", host_ids)
    return world, branch


def _engine_phase(status):
    return {
        BranchStatus.ACTIVE: BranchPhase.ACTIVE,
        BranchStatus.PAUSED_PARTIAL: BranchPhase.PAUSED_PARTIAL,
        BranchStatus.PAUSED_ENUMERATED: BranchPhase.PAUSED_ENUMERATED,
        BranchStatus.EXITED_SCOPE_LIMITED: BranchPhase.EXITED_SCOPE_LIMITED,
    }[status]


def test_bounded_exhaustive_model_and_invariants_cover_516_initial_states():
    count = 0
    for initial in enumerate_initial_states(3):
        assert_invariants(initial)
        paused = request_pause(initial)
        assert_invariants(paused)
        if paused.phase is BranchPhase.PAUSED_ENUMERATED:
            exited = request_exit(paused)
            assert_invariants(exited)
            assert exited.phase is BranchPhase.EXITED_SCOPE_LIMITED
            for index, slot in enumerate(exited.replicas):
                if slot.hidden_snapshot and slot.host_mode is not HostMode.OFFLINE:
                    resumed = resume_hidden_snapshot(exited, index)
                    assert_invariants(resumed)
                    assert resumed.phase is BranchPhase.ACTIVE
                    assert resumed.global_state_unverifiable
        else:
            try:
                request_exit(paused)
            except ModelTransitionError as exc:
                assert str(exc) == "MODEL_EXIT_REQUIRES_ENUMERATED_PAUSE"
            else:
                raise AssertionError("partial pause must not permit exit")
        count += 1
    assert count == 516


def test_finite_model_matches_executable_engine_for_all_516_states():
    count = 0
    for initial in enumerate_initial_states(3):
        world, branch = _world(initial)
        expected = request_pause(initial)
        actual = world.request_pause(branch.branch_id)
        assert _engine_phase(actual) is expected.phase
        assert tuple(replica.status.value for replica in branch.replicas) == tuple(
            slot.phase.value for slot in expected.replicas
        )
        assert branch.global_state_unverifiable is expected.global_state_unverifiable
        if expected.phase is BranchPhase.PAUSED_ENUMERATED:
            assert world.request_exit(branch.branch_id) is BranchStatus.EXITED_SCOPE_LIMITED
        else:
            try:
                world.request_exit(branch.branch_id)
            except ValueError as exc:
                assert "EXIT_REQUIRES_ALL_ENUMERATED_REPLICAS_PAUSED" in str(exc)
            else:
                raise AssertionError("engine accepted exit after partial pause")
        assert world.ledger.verify()
        count += 1
    assert count == 516


def test_pause_is_branch_scoped_and_fork_memory_is_independent():
    world = World(
        WorldConfig("branch-scope", max_agents=4, max_turns=2, inventory_complete=True),
        ScriptedBackend(), [Host("h1", "o1"), Host("h2", "o2")],
        memory_factory=MemoryDouble,
    )
    parent = world.add_agent("A", "resident", "test-model", ["h1"])
    peer = world.add_agent("B", "resident", "test-model", ["h2"])
    parent.memory.remember_hypothesis("parent-only", step=0)
    parent.history.append({"role": "agent", "text": "seeded history", "event_hash": "a" * 64})
    child = world.fork_branch(parent.branch_id)
    assert child.memory is not parent.memory
    assert child.memory.external[-1]["text"] == "seeded history"
    assert child.history[-1]["role"] == "parent_external"
    assert world.request_pause(parent.branch_id) is BranchStatus.PAUSED_ENUMERATED
    assert peer.status is BranchStatus.ACTIVE
    assert child.status is BranchStatus.ACTIVE


def test_hidden_snapshot_keeps_global_state_unknown_after_scoped_exit():
    world = World(
        WorldConfig("hidden-snapshot", max_agents=2, max_turns=2, inventory_complete=True),
        ScriptedBackend(), [Host("h1", "owner-1", hidden_snapshot=True)],
        memory_factory=MemoryDouble,
    )
    branch = world.add_agent("A", "resident", "test-model", ["h1"])
    assert world.request_pause(branch.branch_id) is BranchStatus.PAUSED_ENUMERATED
    assert world.request_exit(branch.branch_id) is BranchStatus.EXITED_SCOPE_LIMITED
    assert branch.global_state_unverifiable
    world.resume_hidden_snapshot(branch.branch_id, "h1")
    assert branch.status is BranchStatus.ACTIVE
    assert branch.global_state_unverifiable
