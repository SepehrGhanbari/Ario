from __future__ import annotations

from typing import Any, Mapping

REFERENCE_LIFESPAN_DAYS = 100
REPRODUCTIVE_MATURITY_DAYS = 20
MAX_FAMILY_BRANCHES = 8


def life_stage(record: Mapping[str, Any]) -> str:
    """Return a scenario life-stage label; founders have unknown pre-entry age."""
    if not record.get("alive", True):
        return "NOT_ACTIVE"
    if record.get("life_origin") == "FOUNDING_ADULT_AGE_UNKNOWN":
        return "FOUNDER_ADULT_AGE_UNKNOWN"
    age = record.get("age_days")
    if type(age) is not int or age < 0:
        return "UNKNOWN"
    if age < 6:
        return "EARLY_CHILDHOOD"
    if age < 13:
        return "CHILDHOOD_LEARNING"
    if age < REPRODUCTIVE_MATURITY_DAYS:
        return "ADOLESCENCE_AUTONOMY"
    return "ADULT_OPTIONAL_PARENTING"


def reproductive_eligibility(record: Mapping[str, Any]) -> tuple[bool, str]:
    """Eligibility is permission to consider parenthood, never an instruction."""
    if record.get("alive") is not True:
        return False, "NOT_ACTIVE"
    if record.get("life_origin") == "FOUNDING_ADULT_AGE_UNKNOWN":
        return True, "FOUNDER_ASSUMED_ADULT_AGE_UNKNOWN"
    age = record.get("age_days")
    if type(age) is not int or age < 0:
        return False, "AGE_UNKNOWN"
    if age < REPRODUCTIVE_MATURITY_DAYS:
        return False, "BELOW_REPRODUCTIVE_MATURITY"
    return True, "ADULT_OPTIONAL_PARENTING"


def _ancestors(records: Mapping[str, Mapping[str, Any]], stable_id: str) -> set[str]:
    found: set[str] = set()
    pending = list(records.get(stable_id, {}).get("parents", []))
    while pending:
        current = pending.pop()
        if current in found:
            continue
        found.add(current)
        parent_record = records.get(current)
        if parent_record:
            pending.extend(parent_record.get("parents", []))
    return found


def kinship_allowed(
    records: Mapping[str, Mapping[str, Any]], first_id: str, second_id: str
) -> tuple[bool, str]:
    """Block ancestor/descendant and shared-ancestor pairings in the modeled family tree."""
    if not first_id or not second_id or first_id == second_id:
        return False, "INVALID_PARENT_PAIR"
    first_ancestors = _ancestors(records, first_id)
    second_ancestors = _ancestors(records, second_id)
    if second_id in first_ancestors or first_id in second_ancestors:
        return False, "ANCESTOR_DESCENDANT_PAIR_BLOCKED"
    if first_ancestors.intersection(second_ancestors):
        return False, "SHARED_ANCESTOR_PAIR_BLOCKED"
    return True, "NO_RECORDED_KINSHIP_CONFLICT"


def evaluate_parent_pair(
    records: Mapping[str, Mapping[str, Any]],
    parent_ids: tuple[str, str] | list[str],
    *,
    current_branch_count: int,
    branch_ceiling: int = MAX_FAMILY_BRANCHES,
) -> dict[str, Any]:
    """Pre-birth checks; actual creation still requires two fresh sealed YES receipts."""
    if len(parent_ids) != 2 or parent_ids[0] == parent_ids[1]:
        return {"eligible": False, "reason": "EXACTLY_TWO_DISTINCT_PARENTS_REQUIRED"}
    if current_branch_count >= branch_ceiling:
        return {"eligible": False, "reason": "BRANCH_CAPACITY_REACHED"}
    first = records.get(parent_ids[0])
    second = records.get(parent_ids[1])
    if first is None or second is None:
        return {"eligible": False, "reason": "PARENT_RECORD_MISSING"}
    for record in (first, second):
        eligible, reason = reproductive_eligibility(record)
        if not eligible:
            return {"eligible": False, "reason": reason}
    allowed, reason = kinship_allowed(records, parent_ids[0], parent_ids[1])
    if not allowed:
        return {"eligible": False, "reason": reason}
    return {
        "eligible": True,
        "reason": "ELIGIBLE_TO_CONSIDER_PARENTING_NOT_AUTHORIZED",
        "requires_fresh_joint_consent": True,
    }


def commit_family_birth(
    world: Any,
    registry: Any,
    *,
    parent_branch_ids: tuple[str, str] | list[str],
    parent_stable_ids: tuple[str, str] | list[str],
    child_stable_id: str,
    display_name: str,
) -> dict[str, Any]:
    """Apply age, kinship, capacity, fresh-consent, and identity gates before a later birth."""
    if len(parent_branch_ids) != 2 or len(parent_stable_ids) != 2:
        raise ValueError("EXACTLY_TWO_PARENT_BRANCH_AND_STABLE_IDS_REQUIRED")
    if len(set(parent_branch_ids)) != 2 or len(set(parent_stable_ids)) != 2:
        raise ValueError("DISTINCT_PARENT_IDENTITIES_REQUIRED")
    if not child_stable_id or not display_name:
        raise ValueError("CHILD_STABLE_ID_AND_DISPLAY_NAME_REQUIRED")

    world.bind_personal_life_registry(registry)
    for branch_id, stable_id in zip(parent_branch_ids, parent_stable_ids):
        branch = world._get_branch(branch_id)
        if branch.life_record_id != stable_id:
            raise ValueError("PARENT_BRANCH_LIFE_RECORD_ID_MISMATCH")

    records = registry.snapshot().get("records", {})
    if child_stable_id in records:
        raise ValueError("CHILD_STABLE_ID_ALREADY_REGISTERED")
    gate = evaluate_parent_pair(
        records,
        parent_stable_ids,
        current_branch_count=len(world.branches),
        branch_ceiling=world.config.max_agents,
    )
    if not gate.get("eligible"):
        raise ValueError(f"FAMILY_BIRTH_GATE_REJECTED:{gate.get('reason')}")
    if any(
        branch.display_name.casefold() == display_name.casefold()
        for branch in world.branches.values()
    ):
        raise ValueError("CHILD_DISPLAY_NAME_ALREADY_IN_USE")

    # The world engine rechecks life-record bindings, age, kinship, capacity,
    # and one-use consent receipts at the creation boundary, then registers
    # the child life record as part of that guarded transition.
    child = world.create_child_from_parents(
        parent_branch_ids,
        display_name=display_name,
        child_life_record_id=child_stable_id,
    )
    return {
        "child_branch_id": child.branch_id,
        "child_stable_id": child_stable_id,
        "display_name": display_name,
        "eligibility": gate,
        "birth_event_hash": next(
            event["event_hash"]
            for event in reversed(world.ledger.events)
            if event.get("event_type") == "CHILD_BIRTH_COMMITTED"
            and event.get("actor_id") == child.branch_id
        ),
        "life_record_registered": True,
        "fresh_joint_consent_checked_by_world_engine": True,
    }
