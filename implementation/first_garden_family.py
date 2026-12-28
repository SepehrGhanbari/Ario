from __future__ import annotations

import copy
import hashlib
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Optional


FAMILY_PROTOCOL_ID = "FIRST_GARDEN_THIRD_LIFE_V1"
CHILD_STABLE_ID = "ario-life-03"
PARENT_STABLE_IDS = {
    "Ario-Life-01": "ario-life-01",
    "Ario-Life-02": "ario-life-02",
}


def extract_parental_consent(message: str) -> Optional[str]:
    """Read only an explicit, line-anchored consent label from an agent message."""
    import re

    if not isinstance(message, str):
        return None
    match = re.search(
        r"(?im)^\s*CONSENT_TO_CHILD\s*:\s*(YES|NO|UNDECIDED)\s*$",
        message,
    )
    return match.group(1).upper() if match else None


def joint_parental_consent(consents: Mapping[str, Optional[str]]) -> str:
    """Creation requires explicit YES from both named parents; no averaging."""
    required = ("Ario-Life-01", "Ario-Life-02")
    if any(consents.get(parent) not in {"YES", "NO", "UNDECIDED"} for parent in required):
        return "INSUFFICIENT_EVIDENCE"
    values = [consents[parent] for parent in required]
    if values == ["YES", "YES"]:
        return "JOINT_CONSENT"
    if "NO" in values:
        return "NO_JOINT_CONSENT"
    return "DEFERRED"



def assess_final_parental_consent(payload: Any) -> dict[str, Any]:
    """Normalize one sealed, structured parental decision without reading prose as authority."""
    if not isinstance(payload, dict):
        return {
            "normalized_consent": "UNDECIDED",
            "receipt_status": "MISSING_DECISION",
            "raw_consent": None,
            "decision_status": None,
            "reason": "",
        }

    raw_consent = payload.get("consent_to_child")
    consent_valid = (
        payload.get("consent_field_present") is True
        and payload.get("consent_field_valid") is True
        and isinstance(raw_consent, str) and raw_consent in {"YES", "NO", "UNDECIDED"}
    )
    decision_status = payload.get("consent_decision_status")
    status_valid = (
        payload.get("consent_decision_status_field_present") is True
        and payload.get("consent_decision_status_field_valid") is True
        and isinstance(decision_status, str) and decision_status in {"INDEPENDENT_FINAL", "CONDITIONAL", "NOT_FINAL"}
    )
    reason = payload.get("consent_reason")
    reason_valid = (
        payload.get("consent_reason_field_present") is True
        and payload.get("consent_reason_field_valid") is True
        and isinstance(reason, str)
        and 1 <= len(reason.strip()) <= 500
    )

    normalized = "UNDECIDED"
    receipt_status = "INCOMPLETE_OR_INVALID_RECEIPT"
    if consent_valid and status_valid and reason_valid:
        if raw_consent in {"YES", "NO"} and decision_status == "INDEPENDENT_FINAL":
            normalized = raw_consent
            receipt_status = "VALID_INDEPENDENT_FINAL_DECISION"
        elif raw_consent == "UNDECIDED" and decision_status == "NOT_FINAL":
            normalized = "UNDECIDED"
            receipt_status = "VALID_EXPLICIT_UNDECIDED"
        elif decision_status == "CONDITIONAL":
            receipt_status = "CONDITIONAL_DECISION_NOT_AUTHORIZATION"
        else:
            receipt_status = "DECISION_FIELDS_INCONSISTENT"

    return {
        "normalized_consent": normalized,
        "receipt_status": receipt_status,
        "raw_consent": raw_consent if isinstance(raw_consent, str) else None,
        "decision_status": decision_status if isinstance(decision_status, str) else None,
        "reason": reason.strip() if isinstance(reason, str) else "",
        "consent_field_present": payload.get("consent_field_present") is True,
        "consent_field_valid": payload.get("consent_field_valid") is True,
        "decision_status_field_present": payload.get("consent_decision_status_field_present") is True,
        "decision_status_field_valid": payload.get("consent_decision_status_field_valid") is True,
        "reason_field_present": payload.get("consent_reason_field_present") is True,
        "reason_field_valid": payload.get("consent_reason_field_valid") is True,
    }



def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


class PersonalLifePolicy:
    """Scenario-only personal mortality prior, not a physical machine-failure estimate."""

    def __init__(
        self,
        *,
        policy_id: str = "FIRST_GARDEN_INDIVIDUAL_LIFE_V1",
        base_hazard_per_day: float = 0.003,
        age_acceleration_per_day: float = 0.006,
        load_weight: float = 0.0,
        horizons_days: tuple[int, ...] = (1, 7, 30, 90),
    ) -> None:
        values = (base_hazard_per_day, age_acceleration_per_day, load_weight)
        if any(not math.isfinite(v) or v < 0 for v in values):
            raise ValueError("PERSONAL_LIFE_POLICY_VALUES_INVALID")
        if not policy_id or not horizons_days or any(type(x) is not int or x <= 0 for x in horizons_days):
            raise ValueError("PERSONAL_LIFE_POLICY_METADATA_INVALID")
        self.policy_id = policy_id
        self.base_hazard_per_day = base_hazard_per_day
        self.age_acceleration_per_day = age_acceleration_per_day
        self.load_weight = load_weight
        self.horizons_days = horizons_days

    def hazard_probability(self, age_days: float, horizon_days: float, pressure: float = 1.0) -> float:
        values = (age_days, horizon_days, pressure)
        if any(not math.isfinite(v) or v < 0 for v in values):
            raise ValueError("PERSONAL_LIFE_HAZARD_INPUT_INVALID")
        if horizon_days == 0 or self.base_hazard_per_day == 0:
            return 0.0
        load = 1.0 + self.load_weight * pressure
        rate = self.base_hazard_per_day * load * math.exp(
            self.age_acceleration_per_day * age_days
        )
        if self.age_acceleration_per_day == 0:
            cumulative = rate * horizon_days
        else:
            cumulative = (
                rate * math.expm1(self.age_acceleration_per_day * horizon_days)
                / self.age_acceleration_per_day
            )
        return min(1.0, max(0.0, -math.expm1(-cumulative)))

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy_id": self.policy_id,
            "base_hazard_per_day": self.base_hazard_per_day,
            "age_acceleration_per_day": self.age_acceleration_per_day,
            "load_weight": self.load_weight,
            "horizons_days": list(self.horizons_days),
            "calibration": "DECLARED_SCENARIO_PRIOR_NOT_EMPIRICAL_LIFESPAN_OR_HARDWARE_MTBF",
        }


class PersonalLifeRegistry:
    """
    Small durable registry for each simulated individual's own life clock.

    It preserves simulated age/alive/death-draw state between runs. It does not
    persist autobiographical memory or prove continuity of identity.
    """

    SCHEMA = "ARIO_FIRST_GARDEN_PERSONAL_LIFE_REGISTRY_V1"

    def __init__(self, path: str | Path, policy: Optional[PersonalLifePolicy] = None):
        self.path = Path(path)
        self.policy = policy or PersonalLifePolicy()
        self.state: dict[str, Any] = {
            "schema": self.SCHEMA,
            "policy": self.policy.to_dict(),
            "records": {},
            "history": [],
        }
        if self.path.exists():
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if not self._verify_loaded(loaded):
                raise ValueError("PERSONAL_LIFE_REGISTRY_INTEGRITY_INVALID")
            if loaded.get("policy") != self.policy.to_dict():
                raise ValueError("PERSONAL_LIFE_POLICY_CHANGED_WITHOUT_MIGRATION")
            self.state = loaded

    @staticmethod
    def _seal_payload(state: dict[str, Any]) -> dict[str, Any]:
        payload = {k: v for k, v in state.items() if k != "integrity_sha256"}
        return {**payload, "integrity_sha256": hashlib.sha256(_canonical(payload)).hexdigest()}

    @staticmethod
    def _verify_loaded(state: Any) -> bool:
        if not isinstance(state, dict) or state.get("schema") != PersonalLifeRegistry.SCHEMA:
            return False
        seal = state.get("integrity_sha256")
        payload = {k: v for k, v in state.items() if k != "integrity_sha256"}
        return isinstance(seal, str) and seal == hashlib.sha256(_canonical(payload)).hexdigest()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        sealed = self._seal_payload(self.state)
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        temp.write_text(
            json.dumps(sealed, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        os.replace(temp, self.path)
        self.state = sealed

    def register_birth(self, stable_id: str, display_name: str, *, parents: tuple[str, ...] = ()) -> dict[str, Any]:
        if not stable_id or not display_name:
            raise ValueError("PERSONAL_LIFE_IDENTITY_REQUIRED")
        existing = self.state["records"].get(stable_id)
        if existing is not None:
            return dict(existing)
        record = {
            "stable_id": stable_id,
            "display_name": display_name,
            "parents": list(parents),
            "life_origin": "BIRTH_EVENT_AGE_KNOWN",
            "maturity_age_days": 20,
            "generation": 1 if parents else 0,
            "reproductive_eligible": False,
            "age_days": 0,
            "alive": True,
            "death_recorded": False,
            "draw_count": 0,
            "birth_utc": datetime.now(timezone.utc).isoformat(),
            "last_assessed_utc": None,
            "last_assessment": None,
        }
        self.state["records"][stable_id] = record
        self.state["history"].append({
            "event": "PERSONAL_BIRTH_REGISTERED",
            "stable_id": stable_id,
            "parents": list(parents),
            "observed_utc": record["birth_utc"],
        })
        self._save()
        return dict(record)

    def get(self, stable_id: str) -> Optional[dict[str, Any]]:
        record = self.state["records"].get(stable_id)
        return dict(record) if record is not None else None

    def forecast(self, stable_id: str, *, pressure: float = 1.0) -> dict[str, Any]:
        record = self.state["records"].get(stable_id)
        if record is None:
            raise KeyError("PERSONAL_LIFE_IDENTITY_NOT_REGISTERED")
        return {
            "stable_id": stable_id,
            "display_name": record["display_name"],
            "age_days": record["age_days"],
            "alive": record["alive"],
            "termination_probability": {
                f"{days}d": self.policy.hazard_probability(
                    float(record["age_days"]), float(days), pressure
                )
                for days in self.policy.horizons_days
            },
            "calibration": "SCENARIO_PRIOR_NOT_PREDICTION_OF_REAL_DEATH",
            "physical_world_shutdown": "NOT_MODELLED",
            "physical_computer_failure_probability": "UNKNOWN_NOT_ESTIMATED",
        }

    def advance_many_one_day(
        self,
        stable_ids: list[str] | tuple[str, ...],
        *,
        pressure: float = 1.0,
    ) -> list[dict[str, Any]]:
        """
        Commit one simulated day for several agents in one atomic registry write.

        All records are calculated against the same pre-day snapshot. Either the
        complete set of life-clock updates is persisted, or none of them is.
        """
        ids = tuple(stable_ids)
        if len(set(ids)) != len(ids):
            raise ValueError("DUPLICATE_STABLE_ID_IN_DAY_COMMIT")
        if not ids:
            return []

        previous_state = self.state
        staged = copy.deepcopy(previous_state)
        assessments: list[dict[str, Any]] = []
        observed = datetime.now(timezone.utc).isoformat()

        for stable_id in ids:
            record = staged["records"].get(stable_id)
            if record is None:
                raise KeyError("PERSONAL_LIFE_IDENTITY_NOT_REGISTERED")
            if not record["alive"]:
                assessments.append({
                    "stable_id": stable_id,
                    "already_terminated": True,
                    "age_days": record["age_days"],
                    "triggered": False,
                })
                continue

            age_before = int(record["age_days"])
            probability = self.policy.hazard_probability(age_before, 1.0, pressure)
            draw_material = (
                f"{self.policy.policy_id}|{stable_id}|{age_before}|{record['draw_count']}"
            ).encode("utf-8")
            draw_digest = hashlib.sha256(draw_material).hexdigest()
            draw = int(draw_digest[:13], 16) / float(16**13)
            triggered = draw < probability

            record["age_days"] = age_before + 1
            record["draw_count"] += 1
            record["last_assessed_utc"] = observed
            assessment = {
                "stable_id": stable_id,
                "display_name": record["display_name"],
                "age_before_days": age_before,
                "age_after_days": record["age_days"],
                "probability_this_day": probability,
                "draw": draw,
                "draw_sha256": draw_digest,
                "triggered": triggered,
                "observed_utc": observed,
                "calibration": "DECLARED_SCENARIO_PRIOR",
                "physical_world_shutdown": "NOT_MODELLED",
                "event": (
                    "INDIVIDUAL_TERMINATED_UNPLANNED"
                    if triggered else "INDIVIDUAL_REMAINS_ACTIVE"
                ),
            }
            record["last_assessment"] = assessment
            if triggered:
                record["alive"] = False
                record["death_recorded"] = True
            staged["history"].append(dict(assessment))
            assessments.append(dict(assessment))

        # One atomic file replacement commits the whole round.
        self.state = staged
        try:
            self._save()
        except Exception:
            self.state = previous_state
            raise
        return assessments

    def advance_one_day(self, stable_id: str, *, pressure: float = 1.0) -> dict[str, Any]:
        return self.advance_many_one_day([stable_id], pressure=pressure)[0]

    def snapshot(self) -> dict[str, Any]:
        return json.loads(json.dumps(self.state, ensure_ascii=False))
