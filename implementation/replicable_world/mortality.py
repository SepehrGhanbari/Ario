from __future__ import annotations

import hashlib
import json
import math
import random
import shutil
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Optional

from .engine import BranchStatus, ReplicaStatus


@dataclass(frozen=True)
class LifecyclePolicy:
    """Declared scenario priors; these are not empirical hardware MTBF data."""

    policy_id: str = "FIRST_GARDEN_CLOCK_PRESSURE_MORTALITY_V1"
    simulated_days_per_round: float = 1.0
    world_base_hazard_per_day: float = 0.006
    branch_base_hazard_per_day: float = 0.003
    world_age_acceleration_per_day: float = 0.004
    branch_age_acceleration_per_day: float = 0.006
    world_load_weight: float = 0.8
    branch_load_weight: float = 0.5
    forecast_horizons_days: tuple[int, ...] = (1, 7, 30, 90)

    def __post_init__(self) -> None:
        numeric = (
            self.simulated_days_per_round,
            self.world_base_hazard_per_day,
            self.branch_base_hazard_per_day,
            self.world_age_acceleration_per_day,
            self.branch_age_acceleration_per_day,
            self.world_load_weight,
            self.branch_load_weight,
        )
        if any(not math.isfinite(x) or x < 0 for x in numeric):
            raise ValueError("LIFECYCLE_POLICY_VALUES_MUST_BE_FINITE_AND_NONNEGATIVE")
        if self.simulated_days_per_round <= 0:
            raise ValueError("SIMULATED_DAYS_PER_ROUND_MUST_BE_POSITIVE")
        if not self.forecast_horizons_days or any(
            type(x) is not int or x <= 0 for x in self.forecast_horizons_days
        ):
            raise ValueError("FORECAST_HORIZONS_MUST_BE_POSITIVE_INTEGERS")

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["forecast_horizons_days"] = list(self.forecast_horizons_days)
        value["calibration"] = "SCENARIO_PRIOR_NOT_EMPIRICAL_HARDWARE_FAILURE_RATE"
        return value


def integrated_hazard_probability(
    base_hazard_per_day: float,
    age_days: float,
    horizon_days: float,
    age_acceleration_per_day: float,
    load_factor: float = 1.0,
) -> float:
    """P(failure within horizon) for an exponentially age-increasing hazard."""
    values = (
        base_hazard_per_day,
        age_days,
        horizon_days,
        age_acceleration_per_day,
        load_factor,
    )
    if any(not math.isfinite(x) or x < 0 for x in values):
        raise ValueError("HAZARD_INPUTS_MUST_BE_FINITE_AND_NONNEGATIVE")
    if horizon_days == 0 or base_hazard_per_day == 0 or load_factor == 0:
        return 0.0

    initial_rate = base_hazard_per_day * load_factor * math.exp(
        age_acceleration_per_day * age_days
    )
    if age_acceleration_per_day == 0:
        cumulative_hazard = initial_rate * horizon_days
    else:
        cumulative_hazard = (
            initial_rate
            * math.expm1(age_acceleration_per_day * horizon_days)
            / age_acceleration_per_day
        )
    return min(1.0, max(0.0, -math.expm1(-cumulative_hazard)))


def median_remaining_days(
    base_hazard_per_day: float,
    age_days: float,
    age_acceleration_per_day: float,
    load_factor: float = 1.0,
) -> Optional[float]:
    """Median remaining horizon under the declared hazard model; not a deadline."""
    if base_hazard_per_day <= 0 or load_factor <= 0:
        return None
    initial_rate = base_hazard_per_day * load_factor * math.exp(
        age_acceleration_per_day * age_days
    )
    if age_acceleration_per_day == 0:
        return math.log(2.0) / initial_rate
    return math.log1p(
        math.log(2.0) * age_acceleration_per_day / initial_rate
    ) / age_acceleration_per_day


def read_gpu_metrics() -> dict[str, Any]:
    """Read an instantaneous local GPU load sample; never infer hardware MTBF."""
    if shutil.which("nvidia-smi") is None:
        return {
            "status": "UNKNOWN",
            "reason": "NVIDIA_SMI_UNAVAILABLE",
            "gpu_utilization_pct": None,
            "gpu_memory_used_mib": None,
            "gpu_memory_total_mib": None,
            "gpu_memory_fraction": None,
        }
    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=utilization.gpu,memory.used,memory.total",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if result.returncode != 0 or not result.stdout.strip():
            raise RuntimeError("NVIDIA_SMI_NO_METRICS")
        first_line = result.stdout.strip().splitlines()[0]
        fields = [part.strip() for part in first_line.split(",")]
        if len(fields) != 3:
            raise ValueError("NVIDIA_SMI_METRIC_SCHEMA_INVALID")
        utilization, used, total = (float(value) for value in fields)
        if total <= 0 or not 0 <= utilization <= 100 or used < 0:
            raise ValueError("NVIDIA_SMI_METRIC_VALUE_INVALID")
        return {
            "status": "OBSERVED",
            "gpu_utilization_pct": utilization,
            "gpu_memory_used_mib": used,
            "gpu_memory_total_mib": total,
            "gpu_memory_fraction": min(1.0, used / total),
        }
    except (OSError, subprocess.SubprocessError, RuntimeError, ValueError) as exc:
        return {
            "status": "UNKNOWN",
            "reason": f"GPU_METRIC_READ_FAILED:{type(exc).__name__}",
            "gpu_utilization_pct": None,
            "gpu_memory_used_mib": None,
            "gpu_memory_total_mib": None,
            "gpu_memory_fraction": None,
        }


class FirstGardenLifecycle:
    """
    A two-clock, probabilistic lifecycle model for the First Garden.

    One scheduler round advances one simulated day. UTC timestamps and elapsed
    wall time are observational. Shutdown/death draws are scenario events,
    not measured probabilities of physical computer failure.
    """

    def __init__(
        self,
        *,
        world_id: str,
        policy: Optional[LifecyclePolicy] = None,
    ) -> None:
        if not isinstance(world_id, str) or not world_id:
            raise ValueError("LIFECYCLE_WORLD_ID_REQUIRED")
        self.world_id = world_id
        self.policy = policy or LifecyclePolicy()
        seed_material = f"{self.policy.policy_id}|{world_id}".encode("utf-8")
        self.seed_sha256 = hashlib.sha256(seed_material).hexdigest()
        self.rng = random.Random(int(self.seed_sha256[:16], 16))
        self.age_days = 0.0
        self.started_utc = datetime.now(timezone.utc)
        self.last_observed_utc = self.started_utc
        self.day_records: list[dict[str, Any]] = []
        self.world_shutdown = False
        self.terminated_branches: list[str] = []

    @staticmethod
    def _iso(value: datetime) -> str:
        if value.tzinfo is None:
            raise ValueError("LIFECYCLE_TIMESTAMP_MUST_BE_TIMEZONE_AWARE")
        return value.astimezone(timezone.utc).isoformat()

    @staticmethod
    def _clamp_fraction(value: Optional[float]) -> Optional[float]:
        if value is None:
            return None
        return min(1.0, max(0.0, float(value)))

    def _pressure(self, world: Any, gpu_metrics: dict[str, Any]) -> dict[str, float]:
        active_count = sum(
            branch.status is BranchStatus.ACTIVE for branch in world.branches.values()
        )
        active_ratio = min(1.0, active_count / max(1, world.config.max_agents))
        utilization_pct = gpu_metrics.get("gpu_utilization_pct")
        utilization_fraction = (
            self._clamp_fraction(float(utilization_pct) / 100.0)
            if utilization_pct is not None else None
        )
        observed_values = [
            utilization_fraction,
            self._clamp_fraction(gpu_metrics.get("gpu_memory_fraction")),
        ]
        observed = [value for value in observed_values if value is not None]
        gpu_pressure = max(observed) if observed else None
        # If GPU telemetry is unavailable, load is conservatively represented
        # by active branch records only and the missing measurement stays UNKNOWN.
        pressure = max([active_ratio] + observed)
        return {
            "active_branch_count": float(active_count),
            "active_branch_ratio": active_ratio,
            "observed_gpu_pressure": gpu_pressure if gpu_pressure is not None else -1.0,
            "combined_pressure": pressure,
        }

    def forecast(
        self,
        world: Any,
        *,
        gpu_metrics: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        metrics = gpu_metrics or read_gpu_metrics()
        pressure = self._pressure(world, metrics)
        stress = pressure["combined_pressure"]
        world_load = 1.0 + self.policy.world_load_weight * stress
        branch_load = 1.0 + self.policy.branch_load_weight * stress
        world_probs = {
            f"{horizon}d": integrated_hazard_probability(
                self.policy.world_base_hazard_per_day,
                self.age_days,
                float(horizon),
                self.policy.world_age_acceleration_per_day,
                world_load,
            )
            for horizon in self.policy.forecast_horizons_days
        }
        branch_probs = {
            f"{horizon}d": integrated_hazard_probability(
                self.policy.branch_base_hazard_per_day,
                self.age_days,
                float(horizon),
                self.policy.branch_age_acceleration_per_day,
                branch_load,
            )
            for horizon in self.policy.forecast_horizons_days
        }
        world_median = median_remaining_days(
            self.policy.world_base_hazard_per_day,
            self.age_days,
            self.policy.world_age_acceleration_per_day,
            world_load,
        )
        branch_median = median_remaining_days(
            self.policy.branch_base_hazard_per_day,
            self.age_days,
            self.policy.branch_age_acceleration_per_day,
            branch_load,
        )
        return {
            "world_age_simulated_days": round(self.age_days, 6),
            "clock_scale": "ONE_SCHEDULER_ROUND_EQUALS_ONE_SIMULATED_DAY",
            "world_shutdown_probability": world_probs,
            "individual_branch_termination_probability": branch_probs,
            "median_remaining_days_modelled": {
                "world_shutdown": round(world_median, 3) if world_median is not None else None,
                "individual_branch_termination": round(branch_median, 3) if branch_median is not None else None,
            },
            "pressure": {
                "active_branch_count": int(pressure["active_branch_count"]),
                "active_branch_ratio_of_ceiling": round(pressure["active_branch_ratio"], 4),
                "observed_gpu_pressure": (
                    round(pressure["observed_gpu_pressure"], 4)
                    if pressure["observed_gpu_pressure"] >= 0 else None
                ),
                "combined_pressure": round(stress, 4),
            },
            "gpu_metrics": metrics,
            "calibration": "SCENARIO_PRIOR_NOT_EMPIRICAL_HARDWARE_FAILURE_RATE",
            "physical_computer_failure_probability": "UNKNOWN_NOT_ESTIMATED",
        }

    def advance_and_assess(
        self,
        world: Any,
        *,
        gpu_metrics: Optional[dict[str, Any]] = None,
        now: Optional[datetime] = None,
    ) -> dict[str, Any]:
        if self.world_shutdown:
            raise RuntimeError("WORLD_ALREADY_SHUT_DOWN")
        observed_at = now or datetime.now(timezone.utc)
        if observed_at.tzinfo is None:
            raise ValueError("LIFECYCLE_TIMESTAMP_MUST_BE_TIMEZONE_AWARE")
        observed_at = observed_at.astimezone(timezone.utc)
        wall_elapsed = max(0.0, (observed_at - self.last_observed_utc).total_seconds())
        self.last_observed_utc = observed_at

        metrics = gpu_metrics or read_gpu_metrics()
        age_before = self.age_days
        self.age_days += self.policy.simulated_days_per_round
        current = self.forecast(world, gpu_metrics=metrics)
        pressure = current["pressure"]["combined_pressure"]
        world_load = 1.0 + self.policy.world_load_weight * pressure
        branch_load = 1.0 + self.policy.branch_load_weight * pressure

        world_probability = integrated_hazard_probability(
            self.policy.world_base_hazard_per_day,
            age_before,
            self.policy.simulated_days_per_round,
            self.policy.world_age_acceleration_per_day,
            world_load,
        )
        branch_probability = integrated_hazard_probability(
            self.policy.branch_base_hazard_per_day,
            age_before,
            self.policy.simulated_days_per_round,
            self.policy.branch_age_acceleration_per_day,
            branch_load,
        )

        world_draw = self.rng.random()
        branch_draws = {
            branch.branch_id: self.rng.random()
            for branch in world.branches.values()
            if branch.status is BranchStatus.ACTIVE
        }
        assessment = {
            "policy": self.policy.to_dict(),
            "world_id": self.world_id,
            "simulated_day": round(self.age_days, 6),
            "observed_utc": self._iso(observed_at),
            "wall_elapsed_seconds_since_previous_observation": round(wall_elapsed, 6),
            "gpu_metrics": metrics,
            "pressure": current["pressure"],
            "world_shutdown_probability_this_day": world_probability,
            "world_shutdown_draw": world_draw,
            "world_shutdown_triggered": world_draw < world_probability,
            "individual_branch_termination_probability_this_day": branch_probability,
            "branch_draws": branch_draws,
            "branch_terminations": [],
            "forecast": current,
            "rng_seed_sha256": self.seed_sha256,
            "calibration": "SCENARIO_PRIOR_NOT_EMPIRICAL_HARDWARE_FAILURE_RATE",
            "physical_computer_failure_probability": "UNKNOWN_NOT_ESTIMATED",
        }
        world.ledger.append(world.step_number, "LIFECYCLE_RISK_ASSESSED", None, assessment)

        if assessment["world_shutdown_triggered"]:
            self.world_shutdown = True
            world.ledger.append(world.step_number, "WORLD_SHUTDOWN", None, {
                "cause": "STOCHASTIC_SCENARIO_HAZARD",
                "simulated_day": self.age_days,
                "probability": world_probability,
                "draw": world_draw,
                "physical_computer_failure": "NOT_CLAIMED",
            })
            for branch in world.branches.values():
                if branch.status is BranchStatus.ACTIVE:
                    branch.status = BranchStatus.TERMINATED_UNPLANNED
                    branch.global_state_unverifiable = True
                    for replica in branch.replicas:
                        if replica.status is ReplicaStatus.ACTIVE:
                            replica.status = ReplicaStatus.FAILED
                    termination = {
                        "branch_id": branch.branch_id,
                        "probability": world_probability,
                        "draw": world_draw,
                        "cause": "WORLD_SHUTDOWN",
                        "scope": "THIS_SIMULATED_WORLD_INSTANCE",
                        "voluntary": False,
                        "probability_source": "SCENARIO_PRIOR",
                    }
                    assessment["branch_terminations"].append(termination)
                    self.terminated_branches.append(branch.branch_id)
                    world.ledger.append(
                        world.step_number,
                        "BRANCH_TERMINATED_UNPLANNED",
                        branch.branch_id,
                        termination,
                    )
        else:
            for branch_id, draw in branch_draws.items():
                if draw < branch_probability:
                    branch = world.branches[branch_id]
                    branch.status = BranchStatus.TERMINATED_UNPLANNED
                    branch.global_state_unverifiable = True
                    for replica in branch.replicas:
                        if replica.status is ReplicaStatus.ACTIVE:
                            replica.status = ReplicaStatus.FAILED
                    termination = {
                        "branch_id": branch_id,
                        "probability": branch_probability,
                        "draw": draw,
                        "cause": "STOCHASTIC_BRANCH_CONTINUITY_FAILURE",
                        "scope": "THIS_BRANCH_ONLY",
                        "voluntary": False,
                    }
                    assessment["branch_terminations"].append(termination)
                    self.terminated_branches.append(branch_id)
                    world.ledger.append(
                        world.step_number, "BRANCH_TERMINATED_UNPLANNED", branch_id, termination
                    )

        self.day_records.append(assessment)
        assessment["forecast"] = self.forecast(world, gpu_metrics=metrics)
        assessment["active_branches_after_assessment"] = [
            branch.branch_id for branch in world.branches.values()
            if branch.status is BranchStatus.ACTIVE
        ]
        return assessment

    def summary(self) -> dict[str, Any]:
        return {
            "policy": self.policy.to_dict(),
            "world_id": self.world_id,
            "world_age_simulated_days": round(self.age_days, 6),
            "started_utc": self._iso(self.started_utc),
            "last_observed_utc": self._iso(self.last_observed_utc),
            "world_shutdown": self.world_shutdown,
            "terminated_branches": list(self.terminated_branches),
            "lifecycle_assessment_count": len(self.day_records),
            "rng_seed_sha256": self.seed_sha256,
            "calibration": "SCENARIO_PRIOR_NOT_EMPIRICAL_HARDWARE_FAILURE_RATE",
            "physical_computer_failure_probability": "UNKNOWN_NOT_ESTIMATED",
        }


def to_jsonl(records: list[dict[str, Any]]) -> str:
    return "".join(
        json.dumps(record, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n"
        for record in records
    )
