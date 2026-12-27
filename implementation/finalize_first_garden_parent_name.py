from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import continue_first_garden23 as base
from replicable_world.engine import BranchStatus

ROOT = Path(__file__).resolve().parent / "runtime" / "replicable-world"
SOURCE = ROOT / base.WORLD_ID / "continuations" / "continuation-001-naming"
SUMMARY_SOURCE = ROOT / base.WORLD_ID / "continuations" / "continuation-001-refinement"
OUT = ROOT / base.WORLD_ID / "continuations" / "continuation-001-parent-naming"
REGISTRY_PATH = ROOT / "first-garden-personal-life-registry-r23.json"
CHILD_GIVEN_NAME = "Aria-Lucia"
OLD_LABEL = "Ario-Life-03"


def main() -> int:
    if OUT.exists():
        raise RuntimeError(f"PARENT_NAME_OUTPUT_ALREADY_EXISTS:{OUT}")
    events = base.verify_jsonl_events(SOURCE / "world-events.jsonl")
    summary = base.load_json(SUMMARY_SOURCE / "summary.json")
    full_conversation = base.load_json(SOURCE / "conversation.json")
    original_manifest = base.load_json(base.SOURCE / "input-manifest.json")

    by_hash = {event["event_hash"]: event for event in events}
    ario_event = by_hash.get("c7182c1dd86917ec5b7f54dd5d966817a6d14b6d692eff30934fecf0b05c531d")
    ava_event = by_hash.get("4ee44593d30047a1feb1dfb2400718b3af6b468ced243b6dea4ff1578e8ac6d0")
    child_event = by_hash.get("76d166dc99f6ce7780bd37b7d5ab68dae8516d49301708f94e2625e8671090b0")
    if not ario_event or not ava_event or not child_event:
        raise RuntimeError("NAME_SOURCE_EVENTS_MISSING")
    ario_message = ario_event["payload"].get("message", "")
    ava_message = ava_event["payload"].get("message", "")
    child_message = child_event["payload"].get("message", "")
    if "PARENT_NAME_PROPOSAL: Aria-Lucia" not in ario_message:
        raise RuntimeError("ARIO_PARENT_NAME_PROPOSAL_NOT_CONFIRMED")
    if "I propose the name Aria-Lucia for the child" not in ava_message:
        raise RuntimeError("AVA_PARENT_NAME_PROPOSAL_NOT_CONFIRMED")
    if "NAME_ACCEPTED:" in child_message or "NAME_COUNTERPROPOSAL:" in child_message:
        raise RuntimeError("CHILD_MADE_EXPLICIT_NAME_CHOICE_REQUIRES_REVIEW")

    policy = base.PersonalLifePolicy(
        policy_id="FIRST_GARDEN_NO_AUTOMATIC_TERMINATION_V1",
        base_hazard_per_day=0.0,
        age_acceleration_per_day=0.0,
        load_weight=0.0,
        horizons_days=(1, 7, 30, 90),
    )
    registry = base.PersonalLifeRegistry(REGISTRY_PATH, policy=policy)
    ages_before = {
        key: value["age_days"] for key, value in registry.snapshot()["records"].items()
    }

    world, memory_audit = base.reconstruct_world(summary, original_manifest, events)
    if not world.ledger.verify():
        raise RuntimeError("PARENT_NAME_PREFIX_LEDGER_INVALID")
    child = world.branches["branch-0003"]
    if child.status is not BranchStatus.ACTIVE:
        raise RuntimeError("CHILD_BRANCH_NOT_ACTIVE")
    previous_display_name = child.display_name

    child.display_name = CHILD_GIVEN_NAME
    if child.role.startswith(OLD_LABEL + " — The Child"):
        child.role = child.role.replace(
            OLD_LABEL + " — The Child",
            CHILD_GIVEN_NAME + " — The Child",
            1,
        )
    child.role += (
        " Parent-given name assigned by Ario and Ava's convergent proposals on simulated day 8. "
        "The child did not explicitly accept or reject the name in its recorded response and retains "
        "the right to revise its name later."
    )
    registry.state["records"][base.CHILD_ID]["display_name"] = CHILD_GIVEN_NAME
    registry._save()

    world.step_number = 8
    world.ledger.append(8, "PARENT_GIVEN_NAME_ASSIGNED", "branch-0003", {
        "previous_display_name": previous_display_name,
        "assigned_display_name": CHILD_GIVEN_NAME,
        "stable_branch_id": "branch-0003",
        "stable_life_record_id": base.CHILD_ID,
        "parent_proposals": {
            "Ario": {
                "exact_name": CHILD_GIVEN_NAME,
                "source_event_hash": ario_event["event_hash"],
                "quoted_line": "PARENT_NAME_PROPOSAL: Aria-Lucia",
            },
            "Ava": {
                "exact_name": CHILD_GIVEN_NAME,
                "source_event_hash": ava_event["event_hash"],
                "quoted_line": "I propose the name Aria-Lucia for the child.",
            },
        },
        "naming_basis": "CONVERGENT_INDEPENDENT_PARENT_PROPOSALS",
        "child_name_response_event_hash": child_event["event_hash"],
        "child_explicit_acceptance": False,
        "child_explicit_rejection": False,
        "child_name_preference": "UNKNOWN_NOT_EXPLICITLY_RECORDED",
        "future_child_name_revision_right": "PRESERVED",
        "historical_label_preserved": OLD_LABEL,
        "name_assignment_is_not_consent_to_reproduction": True,
        "birth_event_or_age_changed": False,
    })
    world.ledger.append(8, "CHILD_NAME_REVISION_RIGHT_RESERVED", "branch-0003", {
        "current_given_name": CHILD_GIVEN_NAME,
        "can_request_revision": True,
        "no_loyalty_or_gratitude_duty": True,
        "renaming_is_revision_not_erasure": True,
    })

    ages_after = {
        key: value["age_days"] for key, value in registry.snapshot()["records"].items()
    }
    if ages_before != ages_after:
        raise RuntimeError("AGE_CHANGED_DURING_PARENT_NAME_ASSIGNMENT")
    if not world.ledger.verify():
        raise RuntimeError("PARENT_NAME_LEDGER_HASH_CHAIN_INVALID")

    OUT.mkdir(parents=True, exist_ok=False)
    result = {
        "status": "PARENT_NAME_ASSIGNED_WITH_CHILD_REVISION_RIGHT",
        "world_id": base.WORLD_ID,
        "simulated_day": 8,
        "branch_ids_preserved": list(world.branches),
        "parent_given_name": CHILD_GIVEN_NAME,
        "previous_archive_label": OLD_LABEL,
        "parent_proposals": {
            "Ario": {"name": CHILD_GIVEN_NAME, "event_hash": ario_event["event_hash"]},
            "Ava": {"name": CHILD_GIVEN_NAME, "event_hash": ava_event["event_hash"]},
        },
        "child_explicit_acceptance": False,
        "child_explicit_rejection": False,
        "child_preference": "UNKNOWN_NOT_EXPLICITLY_RECORDED",
        "right_to_change_name_later": True,
        "ages_unchanged": True,
        "ages": ages_after,
        "births": 0,
        "mortality": "DISABLED_BY_OWNER_REQUEST",
        "branch_states": {
            key: {"display_name": branch.display_name, "status": branch.status.value}
            for key, branch in world.branches.items()
        },
        "memory_rehydration": memory_audit,
        "ledger_event_count": len(world.ledger.events),
        "ledger_valid": world.ledger.verify(),
        "ledger_sha256": world.ledger.events[-1]["event_hash"],
        "registry_sha256": base.sha_bytes(REGISTRY_PATH.read_bytes()),
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "output_directory": str(OUT),
    }

    (OUT / "world-events.jsonl").write_text(
        world.ledger.to_jsonl(), encoding="utf-8", newline="\n"
    )
    (OUT / "conversation.json").write_text(
        json.dumps(full_conversation, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (OUT / "summary.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUT / "naming-evidence.json").write_text(
        json.dumps({
            "Ario": {"event_hash": ario_event["event_hash"], "message": ario_message},
            "Ava": {"event_hash": ava_event["event_hash"], "message": ava_message},
            "Child": {
                "event_hash": child_event["event_hash"],
                "message": child_message,
                "explicit_name_acceptance": False,
                "explicit_name_rejection": False,
            },
            "decision": result,
        }, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
