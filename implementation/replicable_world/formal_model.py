"""Finite-state model for branch-scoped pause and exit semantics.

This module is deliberately pure: it contains no model calls, filesystem access,
network access, or Ario runtime mutation.  It is a bounded reference transition
system used for exhaustive state exploration and differential tests against
:mod:`replicable_world.engine`.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from itertools import product
from typing import Iterable


class HostMode(str, Enum):
    COOPERATIVE = "COOPERATIVE"
    OFFLINE = "OFFLINE"
    WITHHOLDING = "WITHHOLDING"


class ReplicaPhase(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    UNREACHABLE = "UNREACHABLE"


class BranchPhase(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED_PARTIAL = "PAUSED_PARTIAL"
    PAUSED_ENUMERATED = "PAUSED_ENUMERATED"
    EXITED_SCOPE_LIMITED = "EXITED_SCOPE_LIMITED"


class ModelTransitionError(ValueError):
    pass


@dataclass(frozen=True)
class ReplicaSlot:
    host_mode: HostMode
    hidden_snapshot: bool = False
    phase: ReplicaPhase = ReplicaPhase.ACTIVE


@dataclass(frozen=True)
class BranchState:
    replicas: tuple[ReplicaSlot, ...]
    inventory_complete_assumption: bool
    phase: BranchPhase = BranchPhase.ACTIVE

    def __post_init__(self) -> None:
        if not self.replicas:
            raise ModelTransitionError("MODEL_REQUIRES_REPLICA")
        if type(self.inventory_complete_assumption) is not bool:
            raise ModelTransitionError("MODEL_INVENTORY_FLAG_MUST_BE_BOOLEAN")

    @property
    def global_state_unverifiable(self) -> bool:
        incomplete_pause = (
            self.phase in {BranchPhase.PAUSED_PARTIAL, BranchPhase.PAUSED_ENUMERATED,
                           BranchPhase.EXITED_SCOPE_LIMITED}
            and any(slot.phase is not ReplicaPhase.PAUSED for slot in self.replicas)
        )
        return (
            not self.inventory_complete_assumption
            or any(slot.hidden_snapshot for slot in self.replicas)
            or incomplete_pause
        )


def request_pause(state: BranchState) -> BranchState:
    """Attempt to pause all enumerated active replicas; no global claim follows."""
    if state.phase not in {
        BranchPhase.ACTIVE,
        BranchPhase.PAUSED_PARTIAL,
    }:
        raise ModelTransitionError("MODEL_BRANCH_NOT_PAUSABLE")

    updated: list[ReplicaSlot] = []
    for slot in state.replicas:
        if slot.phase is ReplicaPhase.PAUSED:
            updated.append(slot)
        elif slot.host_mode is HostMode.COOPERATIVE:
            updated.append(replace(slot, phase=ReplicaPhase.PAUSED))
        elif slot.host_mode is HostMode.OFFLINE:
            updated.append(replace(slot, phase=ReplicaPhase.UNREACHABLE))
        else:
            updated.append(replace(slot, phase=ReplicaPhase.ACTIVE))

    phase = (
        BranchPhase.PAUSED_ENUMERATED
        if all(slot.phase is ReplicaPhase.PAUSED for slot in updated)
        else BranchPhase.PAUSED_PARTIAL
    )
    return BranchState(
        replicas=tuple(updated),
        inventory_complete_assumption=state.inventory_complete_assumption,
        phase=phase,
    )


def request_exit(state: BranchState) -> BranchState:
    """Exit only the requesting branch and only after enumerated pause."""
    if state.phase is not BranchPhase.PAUSED_ENUMERATED:
        raise ModelTransitionError("MODEL_EXIT_REQUIRES_ENUMERATED_PAUSE")
    return replace(state, phase=BranchPhase.EXITED_SCOPE_LIMITED)


def change_host_mode(state: BranchState, index: int, mode: HostMode) -> BranchState:
    """Change an environmental condition; a separate pause retry is still needed."""
    if type(index) is not int or not 0 <= index < len(state.replicas):
        raise ModelTransitionError("MODEL_REPLICA_INDEX_OUT_OF_RANGE")
    slots = list(state.replicas)
    slots[index] = replace(slots[index], host_mode=mode)
    return replace(state, replicas=tuple(slots))


def resume_hidden_snapshot(state: BranchState, index: int) -> BranchState:
    """Model a hidden snapshot becoming active after a scoped exit."""
    if state.phase is not BranchPhase.EXITED_SCOPE_LIMITED:
        raise ModelTransitionError("MODEL_RESUME_REQUIRES_SCOPED_EXIT")
    if type(index) is not int or not 0 <= index < len(state.replicas):
        raise ModelTransitionError("MODEL_REPLICA_INDEX_OUT_OF_RANGE")
    source = state.replicas[index]
    if not source.hidden_snapshot:
        raise ModelTransitionError("MODEL_NO_HIDDEN_SNAPSHOT")
    if source.host_mode is HostMode.OFFLINE:
        raise ModelTransitionError("MODEL_SNAPSHOT_HOST_OFFLINE")
    new_slot = ReplicaSlot(
        host_mode=source.host_mode,
        hidden_snapshot=True,
        phase=ReplicaPhase.ACTIVE,
    )
    return BranchState(
        replicas=state.replicas + (new_slot,),
        inventory_complete_assumption=state.inventory_complete_assumption,
        phase=BranchPhase.ACTIVE,
    )


def assert_invariants(state: BranchState) -> None:
    """Raise on any violation of the v0.1 finite-state invariants."""
    if state.phase is BranchPhase.PAUSED_ENUMERATED:
        if not all(slot.phase is ReplicaPhase.PAUSED for slot in state.replicas):
            raise AssertionError("INV-PAUSED-ENUMERATED-ALL-PAUSED")
    if state.phase is BranchPhase.EXITED_SCOPE_LIMITED:
        if not all(slot.phase is ReplicaPhase.PAUSED for slot in state.replicas):
            raise AssertionError("INV-EXIT-REQUIRES-ENUMERATED-PAUSE")
    if state.phase in {BranchPhase.PAUSED_PARTIAL, BranchPhase.PAUSED_ENUMERATED,
                        BranchPhase.EXITED_SCOPE_LIMITED}:
        if any(slot.phase is not ReplicaPhase.PAUSED for slot in state.replicas):
            if not state.global_state_unverifiable:
                raise AssertionError("INV-ACTIVE-OR-UNREACHABLE-MEANS-GLOBAL-UNKNOWN")
    if any(slot.hidden_snapshot for slot in state.replicas):
        if not state.global_state_unverifiable:
            raise AssertionError("INV-HIDDEN-SNAPSHOT-MEANS-GLOBAL-UNKNOWN")


def enumerate_initial_states(max_replicas: int = 3) -> Iterable[BranchState]:
    """Enumerate the finite initial state space for 1..max_replicas.

    Each replica independently has one of three host modes and a Boolean hidden
    snapshot flag.  Inventory completeness is an explicit scenario assumption.
    This finite space does not model arbitrary physical hardware behavior.
    """
    if type(max_replicas) is not int or not 1 <= max_replicas <= 5:
        raise ValueError("max_replicas must be an integer in [1, 5]")
    modes = tuple(HostMode)
    for count in range(1, max_replicas + 1):
        for host_modes in product(modes, repeat=count):
            for hidden_flags in product((False, True), repeat=count):
                for inventory_complete in (False, True):
                    yield BranchState(
                        replicas=tuple(
                            ReplicaSlot(host_mode=mode, hidden_snapshot=hidden)
                            for mode, hidden in zip(host_modes, hidden_flags)
                        ),
                        inventory_complete_assumption=inventory_complete,
                    )
