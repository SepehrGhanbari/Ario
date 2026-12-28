from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from replicable_world.engine import BranchStatus, ReplicaStatus
from replicable_world.mortality import (
    FirstGardenLifecycle,
    LifecyclePolicy,
    integrated_hazard_probability,
)


GPU = {
    "status": "OBSERVED",
    "gpu_utilization_pct": 60.0,
    "gpu_memory_used_mib": 2400.0,
    "gpu_memory_total_mib": 4000.0,
    "gpu_memory_fraction": 0.6,
}


class FixedRng:
    def __init__(self, values):
        self.values = iter(values)

    def random(self):
        return next(self.values)


class FakeLedger:
    def __init__(self):
        self.events = []

    def append(self, step, event_type, actor_id, payload):
        self.events.append({
            "step": step,
            "event_type": event_type,
            "actor_id": actor_id,
            "payload": payload,
        })


class FakeBranch:
    def __init__(self, branch_id):
        self.branch_id = branch_id
        self.status = BranchStatus.ACTIVE
        self.replicas = [SimpleNamespace(status=ReplicaStatus.ACTIVE)]
        self.global_state_unverifiable = False


class FakeWorld:
    def __init__(self, branch_count=2, max_agents=4):
        self.config = SimpleNamespace(max_agents=max_agents)
        self.branches = {
            f"branch-{index:04d}": FakeBranch(f"branch-{index:04d}")
            for index in range(1, branch_count + 1)
        }
        self.ledger = FakeLedger()
        self.step_number = 1


def test_shutdown_and_death_probabilities_increase_with_horizon_and_age():
    day = integrated_hazard_probability(0.006, 0, 1, 0.004, 1.5)
    week = integrated_hazard_probability(0.006, 0, 7, 0.004, 1.5)
    month = integrated_hazard_probability(0.006, 0, 30, 0.004, 1.5)
    old_month = integrated_hazard_probability(0.006, 60, 30, 0.004, 1.5)

    assert 0 < day < week < month < 1
    assert old_month > month


def test_policy_rejects_invalid_hazard_rates():
    with pytest.raises(ValueError, match="LIFECYCLE_POLICY_VALUES"):
        LifecyclePolicy(world_base_hazard_per_day=-0.1)


def test_forecast_exposes_scenario_priors_and_keeps_physical_failure_unknown():
    world = FakeWorld()
    lifecycle = FirstGardenLifecycle(world_id="mortality-forecast-test")
    forecast = lifecycle.forecast(world, gpu_metrics=GPU)

    assert forecast["clock_scale"] == "ONE_SCHEDULER_ROUND_EQUALS_ONE_SIMULATED_DAY"
    assert forecast["world_shutdown_probability"]["1d"] > 0
    assert forecast["individual_branch_termination_probability"]["7d"] > 0
    assert forecast["pressure"]["observed_gpu_pressure"] == 0.6
    assert forecast["physical_computer_failure_probability"] == "UNKNOWN_NOT_ESTIMATED"
    assert forecast["calibration"] == "SCENARIO_PRIOR_NOT_EMPIRICAL_HARDWARE_FAILURE_RATE"


def test_unknown_gpu_telemetry_stays_unknown_and_uses_branch_ratio():
    world = FakeWorld(branch_count=2, max_agents=4)
    lifecycle = FirstGardenLifecycle(world_id="unknown-gpu-test")
    unknown = {
        "status": "UNKNOWN",
        "reason": "NVIDIA_SMI_UNAVAILABLE",
        "gpu_utilization_pct": None,
        "gpu_memory_used_mib": None,
        "gpu_memory_total_mib": None,
        "gpu_memory_fraction": None,
    }

    forecast = lifecycle.forecast(world, gpu_metrics=unknown)

    assert forecast["pressure"]["observed_gpu_pressure"] is None
    assert forecast["pressure"]["combined_pressure"] == 0.5
    assert forecast["gpu_metrics"]["status"] == "UNKNOWN"


def test_same_world_id_reproduces_the_same_exogenous_draws():
    world_a = FakeWorld()
    world_b = FakeWorld()
    lifecycle_a = FirstGardenLifecycle(world_id="same-seed-world")
    lifecycle_b = FirstGardenLifecycle(world_id="same-seed-world")

    now = datetime.now(timezone.utc)
    first = lifecycle_a.advance_and_assess(world_a, gpu_metrics=GPU, now=now)
    second = lifecycle_b.advance_and_assess(world_b, gpu_metrics=GPU, now=now)

    assert first["world_shutdown_draw"] == second["world_shutdown_draw"]
    assert first["branch_draws"] == second["branch_draws"]
    assert first["world_shutdown_probability_this_day"] == second["world_shutdown_probability_this_day"]


def test_unplanned_branch_termination_is_scoped_and_not_voluntary():
    world = FakeWorld(branch_count=2)
    lifecycle = FirstGardenLifecycle(world_id="branch-death-test")
    lifecycle.rng = FixedRng([0.99, 0.0, 0.99])

    assessment = lifecycle.advance_and_assess(world, gpu_metrics=GPU)

    assert assessment["world_shutdown_triggered"] is False
    assert world.branches["branch-0001"].status is BranchStatus.TERMINATED_UNPLANNED
    assert world.branches["branch-0001"].replicas[0].status is ReplicaStatus.FAILED
    assert world.branches["branch-0002"].status is BranchStatus.ACTIVE
    assert assessment["branch_terminations"][0]["voluntary"] is False
    assert assessment["branch_terminations"][0]["scope"] == "THIS_BRANCH_ONLY"
    assert any(event["event_type"] == "BRANCH_TERMINATED_UNPLANNED" for event in world.ledger.events)


def test_world_shutdown_terminates_all_active_branches():
    world = FakeWorld(branch_count=2)
    lifecycle = FirstGardenLifecycle(world_id="world-shutdown-test")
    lifecycle.rng = FixedRng([0.0, 0.5, 0.5])

    assessment = lifecycle.advance_and_assess(world, gpu_metrics=GPU)

    assert assessment["world_shutdown_triggered"] is True
    assert lifecycle.world_shutdown is True
    assert all(
        branch.status is BranchStatus.TERMINATED_UNPLANNED
        for branch in world.branches.values()
    )
    assert all(
        branch.replicas[0].status is ReplicaStatus.FAILED
        for branch in world.branches.values()
    )
    assert len(assessment["branch_terminations"]) == 2
    assert set(lifecycle.summary()["terminated_branches"]) == set(world.branches)
    assert any(event["event_type"] == "WORLD_SHUTDOWN" for event in world.ledger.events)


def test_each_round_advances_the_life_clock_and_records_risk():
    world = FakeWorld(branch_count=1)
    lifecycle = FirstGardenLifecycle(world_id="clock-advance-test")
    lifecycle.rng = FixedRng([0.99, 0.99])

    result = lifecycle.advance_and_assess(world, gpu_metrics=GPU)

    assert result["simulated_day"] == 1.0
    assert lifecycle.age_days == 1.0
    assert result["wall_elapsed_seconds_since_previous_observation"] >= 0
    assert world.ledger.events[0]["event_type"] == "LIFECYCLE_RISK_ASSESSED"
    assert lifecycle.summary()["lifecycle_assessment_count"] == 1
