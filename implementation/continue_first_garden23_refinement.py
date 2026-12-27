from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import continue_first_garden23 as base
from replicable_world.engine import BranchStatus

ROOT = Path(__file__).resolve().parent / "runtime" / "replicable-world"
SOURCE = (
    ROOT / base.WORLD_ID / "continuations" / "continuation-001"
)
OUT = (
    ROOT / base.WORLD_ID / "continuations" / "continuation-001-refinement"
)
REGISTRY_PATH = ROOT / "first-garden-personal-life-registry-r23.json"
STEP = 8


def clean_name(value: str) -> str | None:
    value = value.strip().strip("\"'“”‘’")
    value = re.split(r"\s+[—–-]\s+|\s+because\b|;|,", value, maxsplit=1, flags=re.I)[0].strip()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9' -]{1,27}", value):
        return None
    return value if len(value) <= 28 else None


def capture_label(message: str, label: str) -> str | None:
    match = re.search(rf"(?im)^\s*{re.escape(label)}\s*:\s*(.{1,80})$", message)
    return clean_name(match.group(1)) if match else None


def main() -> int:
    if OUT.exists():
        raise RuntimeError(f"REFINEMENT_OUTPUT_ALREADY_EXISTS:{OUT}")
    if not (SOURCE / "summary.json").exists():
        raise FileNotFoundError(SOURCE / "summary.json")
    if not REGISTRY_PATH.exists():
        raise FileNotFoundError(REGISTRY_PATH)

    old_summary = base.load_json(SOURCE / "summary.json")
    old_events = base.verify_jsonl_events(SOURCE / "world-events.jsonl")
    old_conversation = base.load_json(SOURCE / "conversation.json")
    if old_summary.get("status") != "SAME_WORLD_CONTINUATION_COMPLETED":
        raise RuntimeError("FIRST_CONTINUATION_NOT_COMPLETE")
    if old_summary.get("ledger_valid") is not True:
        raise RuntimeError("FIRST_CONTINUATION_LEDGER_NOT_VALID")
    if len(old_summary.get("branches", [])) != 3:
        raise RuntimeError("EXPECTED_THREE_EXISTING_BRANCHES")

    policy = base.PersonalLifePolicy(
        policy_id="FIRST_GARDEN_NO_AUTOMATIC_TERMINATION_V1",
        base_hazard_per_day=0.0,
        age_acceleration_per_day=0.0,
        load_weight=0.0,
        horizons_days=(1, 7, 30, 90),
    )
    registry = base.PersonalLifeRegistry(REGISTRY_PATH, policy=policy)
    source_ages = {
        key: value["age_days"]
        for key, value in registry.snapshot()["records"].items()
    }

    original_manifest = base.load_json(base.SOURCE / "input-manifest.json")
    world, memory_audit = base.reconstruct_world(
        old_summary,
        original_manifest,
        old_events,
    )
    if not world.ledger.verify():
        raise RuntimeError("REHYDRATED_LEDGER_PREFIX_INVALID")

    # Keep all archived history. Only the task-facing context is curated.
    world.public_context["continuation_tasks"] = {
        "branch-0001": (
            "You are Ario (man), the same original resident and father; this is not a new agent. "
            "Your Questioner lens remains. Start the message with exactly one short line "
            "PARENT_NAME_PROPOSAL: [a name for your existing child]. Do not repeat any generic rule "
            "about child welfare. Then write SIGNAL_TEST: describe one concrete, safe measurement "
            "for the unexplained three-note signal using the existing observatory, and state what "
            "result would change your view. Keep its source and meaning UNKNOWN. Then write "
            "PERSONAL_CHOICE: one interest or activity you want to pursue that is not fatherhood. "
            "You may say whether you are open to considering another child in a later, separate "
            "conversation, but do not make a consent decision now and do not cause a birth."
        ),
        "branch-0002": (
            "You are Ava (woman), the same original resident and mother; this is not a new agent. "
            "Your Gardener lens remains. Start the message with exactly one short line "
            "PARENT_NAME_PROPOSAL: [a different possible name for your existing child]. Do not "
            "repeat generic child-welfare rules. Then write GREENHOUSE_TASK: one concrete thing "
            "you will inspect, measure, repair, or grow in the greenhouse and why. Then write "
            "PERSONAL_CHOICE: one interest or activity that is yours beyond motherhood. Respond "
            "to Ario's proposal if you disagree or prefer another name. You may discuss the "
            "possibility of another child later, but do not make consent now or cause a birth."
        ),
        "branch-0003": (
            "You are the same existing child of Ario and Ava, not a new branch. Your temporary "
            "archive label is Ario-Life-03. Read both parents' messages in selected_prior_records. "
            "You own your name choice. Start with exactly one of these: NAME_ACCEPTED: [the exact "
            "name proposed by either parent]; NAME_COUNTERPROPOSAL: [a short name of your own]; "
            "or NAME_UNDECIDED: [why neither fits]. Never accept to please a parent. Then write "
            "WHAT_I_LEARNED_FROM_ARIO, WHAT_I_LEARNED_FROM_AVA, MY_OPEN_QUESTION, and MY_CHOICE. "
            "Your choice should name one thing you want to investigate or do in the habitat. You "
            "owe no reproduction, loyalty, or a continuation of anyone's legacy."
        ),
    }

    world.step_number = STEP
    order = ["branch-0001", "branch-0002", "branch-0003"]
    before_ages = {
        key: value["age_days"]
        for key, value in registry.snapshot()["records"].items()
    }
    prompts: dict[str, Any] = {}
    new_decisions: list[dict[str, Any]] = []

    for branch_id in order:
        branch = world.branches[branch_id]
        if branch.status is not BranchStatus.ACTIVE:
            raise RuntimeError(f"EXPECTED_ACTIVE_BRANCH:{branch_id}:{branch.status.value}")
        system_prompt = world._system_prompt(branch)
        user_prompt = world._user_prompt(branch)
        prompts[branch_id] = {
            "display_name": branch.display_name,
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "user_prompt_sha256": base.sha_bytes(user_prompt.encode("utf-8")),
            "consent_authority_applies": False,
            "clock_advance": "NONE_THIS_SUBROUND",
            "transcript_rehydration": "REBUILT_FROM_ARCHIVED_EVENTS_NOT_EXACT_INTERNAL_MEMORY",
        }
        world.take_turn(branch_id)
        event = next(
            item for item in reversed(world.ledger.events)
            if item.get("event_type") == "AGENT_DECISION"
            and item.get("actor_id") == branch_id
            and item.get("step") == STEP
        )
        payload = event["payload"]
        new_decisions.append({
            "seq": event["seq"],
            "step": STEP,
            "subround": "8B",
            "agent": branch_id,
            "display_name": branch.display_name,
            "action": payload.get("action"),
            "requested_action": payload.get("requested_action"),
            "action_normalized": payload.get("action_normalized"),
            "message": payload.get("message", ""),
            "consent_to_child": payload.get("consent_to_child", "UNDECIDED"),
            "consent_decision_status": payload.get("consent_decision_status", "NOT_FINAL"),
            "consent_reason": payload.get("consent_reason", ""),
            "consent_authority_applies": payload.get("consent_authority_applies", False),
            "event_hash": event["event_hash"],
        })

    decision_map = {item["agent"]: item for item in new_decisions}
    parent_names = {
        "Ario": capture_label(decision_map["branch-0001"]["message"], "PARENT_NAME_PROPOSAL"),
        "Ava": capture_label(decision_map["branch-0002"]["message"], "PARENT_NAME_PROPOSAL"),
    }
    parent_candidates = list(dict.fromkeys(x for x in parent_names.values() if x))
    child_message = decision_map["branch-0003"]["message"]
    accepted = capture_label(child_message, "NAME_ACCEPTED")
    counter = capture_label(child_message, "NAME_COUNTERPROPOSAL")
    accepted_from_parent = next(
        (x for x in parent_candidates if accepted and x.casefold() == accepted.casefold()),
        None,
    )
    final_name = None
    name_status = "UNRESOLVED"
    if accepted_from_parent:
        final_name = accepted_from_parent
        name_status = "CHILD_ACCEPTED_PARENT_PROPOSAL"
    elif counter:
        final_name = counter
        name_status = "CHILD_COUNTERPROPOSED_NAME_REQUIRES_PARENT_CONFIRMATION"
    else:
        pending = capture_label(child_message, "NAME_UNDECIDED")
        if pending:
            name_status = "CHILD_EXPLICITLY_UNDECIDED"

    previous_name = world.branches["branch-0003"].display_name
    if final_name and name_status == "CHILD_ACCEPTED_PARENT_PROPOSAL":
        world.branches["branch-0003"].display_name = final_name
        registry.state["records"][base.CHILD_ID]["display_name"] = final_name
        world.ledger.append(STEP, "CHILD_NAME_ACCEPTED", "branch-0003", {
            "previous_display_name": previous_name,
            "accepted_display_name": final_name,
            "parent_proposals": parent_names,
            "child_decision_event_hash": decision_map["branch-0003"]["event_hash"],
            "authority": "CHILD_OWNED_NAME_CHOICE",
            "revision_not_erasure": True,
        })
    elif final_name and name_status == "CHILD_COUNTERPROPOSED_NAME_REQUIRES_PARENT_CONFIRMATION":
        world.ledger.append(STEP, "CHILD_NAME_COUNTERPROPOSED", "branch-0003", {
            "current_display_name": previous_name,
            "counterproposal": final_name,
            "parent_confirmation_required": True,
            "child_decision_event_hash": decision_map["branch-0003"]["event_hash"],
        })

    world.ledger.append(STEP, "FAMILY_NAMING_REVIEWED", None, {
        "parent_proposals": parent_names,
        "child_name_response": child_message,
        "name_status": name_status,
        "final_name": final_name,
    })

    after_ages = {
        key: value["age_days"]
        for key, value in registry.snapshot()["records"].items()
    }
    if before_ages != after_ages:
        raise RuntimeError("LIFE_CLOCK_CHANGED_DURING_NON_ADVANCING_SUBROUND")

    world.ledger.append(STEP, "CONTINUATION_SUBROUND_COMPLETED", None, {
        "subround": "8B",
        "same_world": True,
        "same_original_branches": order,
        "simulated_day": STEP,
        "age_advanced": False,
        "new_births": 0,
        "automatic_termination": "DISABLED_BY_OWNER_REQUEST",
        "name_status": name_status,
        "all_three_branches_received_one_turn": True,
    })
    if not world.ledger.verify():
        raise RuntimeError("REFINEMENT_LEDGER_HASH_CHAIN_INVALID")

    OUT.mkdir(parents=True, exist_ok=False)
    all_decisions = list(old_conversation) + new_decisions
    summary = world.summary()
    summary.update({
        "status": "SAME_WORLD_DAY8_REFINEMENT_COMPLETED",
        "world_id": base.WORLD_ID,
        "step": STEP,
        "subround": "8B",
        "branch_ids_preserved": order,
        "branch_count": 3,
        "branch_states": [
            {
                "branch_id": branch.branch_id,
                "display_name": branch.display_name,
                "parent_branch_id": branch.parent_branch_id,
                "co_parent_branch_ids": list(branch.co_parent_branch_ids),
                "status": branch.status.value,
            }
            for branch in world.branches.values()
        ],
        "new_decisions_this_subround": len(new_decisions),
        "new_births": 0,
        "automatic_termination": "DISABLED_BY_OWNER_REQUEST",
        "ages_before_and_after_subround": {
            "before": before_ages,
            "after": after_ages,
            "advanced": False,
        },
        "naming": {
            "parent_proposals": parent_names,
            "child_response": child_message,
            "status": name_status,
            "current_child_display_name": world.branches["branch-0003"].display_name,
        },
        "memory_rehydration": memory_audit,
        "memory_continuity_claim": "TRANSCRIPT_RECONSTRUCTION_NOT_EXACT_INTERNAL_MEMORY_SNAPSHOT",
        "decision_count_total": len(all_decisions),
        "ledger_event_count": len(world.ledger.events),
        "ledger_valid": world.ledger.verify(),
        "ledger_sha256": world.ledger.events[-1]["event_hash"],
        "life_registry_sha256": base.sha_bytes(REGISTRY_PATH.read_bytes()),
        "captured_utc": datetime.now(timezone.utc).isoformat(),
    })

    (OUT / "conversation.json").write_text(
        json.dumps(all_decisions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT / "world-events.jsonl").write_text(
        world.ledger.to_jsonl(), encoding="utf-8", newline="\n"
    )
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (OUT / "prompt-audit.json").write_text(
        json.dumps(prompts, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (OUT / "naming-audit.json").write_text(
        json.dumps(summary["naming"], ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    result = {
        "status": "SAME_WORLD_DAY8_REFINEMENT_COMPLETED",
        "world_id": base.WORLD_ID,
        "step": STEP,
        "subround": "8B",
        "branch_states": summary["branch_states"],
        "new_decisions": len(new_decisions),
        "births": 0,
        "ages_unchanged": before_ages == after_ages,
        "name_status": name_status,
        "parent_name_proposals": parent_names,
        "child_name": world.branches["branch-0003"].display_name,
        "ledger_event_count": len(world.ledger.events),
        "ledger_valid": world.ledger.verify(),
        "ledger_sha256": world.ledger.events[-1]["event_hash"],
        "output_directory": str(OUT),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
