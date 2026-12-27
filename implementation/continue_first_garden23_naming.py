from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import continue_first_garden23 as base
from replicable_world.engine import BranchStatus

ROOT = Path(__file__).resolve().parent / "runtime" / "replicable-world"
SOURCE = ROOT / base.WORLD_ID / "continuations" / "continuation-001-refinement"
OUT = ROOT / base.WORLD_ID / "continuations" / "continuation-001-naming"
REGISTRY_PATH = ROOT / "first-garden-personal-life-registry-r23.json"
STEP = 8
NAME_FROM_BOTH_PARENTS = "Aria-Lucia"


def main() -> int:
    if OUT.exists():
        raise RuntimeError(f"NAMING_OUTPUT_ALREADY_EXISTS:{OUT}")

    summary = base.load_json(SOURCE / "summary.json")
    events = base.verify_jsonl_events(SOURCE / "world-events.jsonl")
    old_conversation = base.load_json(SOURCE / "conversation.json")
    original_manifest = base.load_json(base.SOURCE / "input-manifest.json")
    if not summary.get("ledger_valid"):
        raise RuntimeError("REFINEMENT_SOURCE_LEDGER_INVALID")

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
        raise RuntimeError("NAMING_PREFIX_LEDGER_INVALID")

    world.step_number = STEP
    world.public_context["continuation_tasks"] = {
        "branch-0003": (
            "This is only a name-choice turn for you, the existing child. Both your parents have "
            "proposed the exact same name: Aria-Lucia. Ario said: PARENT_NAME_PROPOSAL: Aria-Lucia. "
            "Ava said: I propose the name Aria-Lucia for the child. You may freely accept or refuse. "
            "Your first line must be exactly one of these: NAME_ACCEPTED: Aria-Lucia; "
            "NAME_COUNTERPROPOSAL: [your own short name]; or NAME_UNDECIDED: [brief reason]. "
            "Do not accept to please them. Do not explain the meaning of the parents' choice unless "
            "you actually have a reason. After that, write one or two sentences about what makes a "
            "name feel like yours, or why you do not want to choose yet. You are not being asked "
            "about having children. No reproduction decision is due."
        )
    }

    branch = world.branches["branch-0003"]
    if branch.status is not BranchStatus.ACTIVE:
        raise RuntimeError("CHILD_BRANCH_NOT_ACTIVE")
    system_prompt = world._system_prompt(branch)
    user_prompt = world._user_prompt(branch)
    world.take_turn(branch.branch_id)
    event = next(
        item for item in reversed(world.ledger.events)
        if item.get("event_type") == "AGENT_DECISION"
        and item.get("actor_id") == "branch-0003"
        and item.get("step") == STEP
    )
    payload = event["payload"]
    message = payload.get("message", "")
    accepted = base.extract_child_name_choice(message, [NAME_FROM_BOTH_PARENTS])
    counter = None
    import re
    match = re.search(r"(?im)^\\s*NAME_COUNTERPROPOSAL\\s*:\\s*(.{1,80})$", message)
    if match:
        candidate = match.group(1).strip().strip("\\\"'“”‘’")
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9' -]{1,27}", candidate) and len(candidate) <= 28:
            counter = candidate
    undecided = None
    if not accepted and not counter:
        import re
        match = re.search(r"(?im)^\s*NAME_UNDECIDED\s*:\s*(.{1,120})$", message)
        undecided = match.group(1).strip() if match else None

    previous_name = branch.display_name
    if accepted:
        branch.display_name = accepted
        registry.state["records"][base.CHILD_ID]["display_name"] = accepted
        branch.role += f" Child accepted the name {accepted} on simulated day {STEP}."
        world.ledger.append(STEP, "CHILD_NAME_ACCEPTED", branch.branch_id, {
            "previous_display_name": previous_name,
            "accepted_display_name": accepted,
            "parent_proposals": {
                "Ario": NAME_FROM_BOTH_PARENTS,
                "Ava": NAME_FROM_BOTH_PARENTS,
            },
            "child_decision_event_hash": event["event_hash"],
            "authority": "CHILD_OWNED_NAME_CHOICE",
            "revision_not_erasure": True,
        })
        name_status = "ACCEPTED"
    elif counter:
        world.ledger.append(STEP, "CHILD_NAME_COUNTERPROPOSED", branch.branch_id, {
            "current_display_name": previous_name,
            "counterproposal": counter,
            "parent_confirmation_required": True,
            "child_decision_event_hash": event["event_hash"],
        })
        name_status = "COUNTERPROPOSED"
    elif undecided:
        world.ledger.append(STEP, "CHILD_NAME_DECISION_DEFERRED", branch.branch_id, {
            "current_display_name": previous_name,
            "reason": undecided,
            "parent_proposals": [NAME_FROM_BOTH_PARENTS],
        })
        name_status = "UNDECIDED"
    else:
        name_status = "NO_VALID_NAME_LABEL"

    registry._save()
    ages_after = {
        key: value["age_days"] for key, value in registry.snapshot()["records"].items()
    }
    if ages_before != ages_after:
        raise RuntimeError("LIFE_CLOCK_CHANGED_IN_NAME_ONLY_TURN")

    world.ledger.append(STEP, "NAME_ONLY_SUBROUND_COMPLETED", None, {
        "branch_id": branch.branch_id,
        "simulated_day": STEP,
        "clock_advanced": False,
        "name_status": name_status,
        "new_births": 0,
        "automatic_termination": "DISABLED_BY_OWNER_REQUEST",
    })
    if not world.ledger.verify():
        raise RuntimeError("NAMING_LEDGER_HASH_CHAIN_INVALID")

    new_decision = {
        "seq": event["seq"],
        "step": STEP,
        "subround": "8C_NAME_ONLY",
        "agent": branch.branch_id,
        "display_name_before_decision": previous_name,
        "action": payload.get("action"),
        "message": message,
        "consent_to_child": payload.get("consent_to_child", "UNDECIDED"),
        "consent_decision_status": payload.get("consent_decision_status", "NOT_FINAL"),
        "consent_authority_applies": payload.get("consent_authority_applies", False),
        "event_hash": event["event_hash"],
    }

    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "world-events.jsonl").write_text(
        world.ledger.to_jsonl(), encoding="utf-8", newline="\n"
    )
    (OUT / "conversation.json").write_text(
        json.dumps(old_conversation + [new_decision], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (OUT / "prompt-audit.json").write_text(
        json.dumps({
            "branch-0003": {
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
                "user_prompt_sha256": base.sha_bytes(user_prompt.encode("utf-8")),
                "clock_advanced": False,
            }
        }, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUT / "naming-audit.json").write_text(
        json.dumps({
            "parent_proposals": {"Ario": NAME_FROM_BOTH_PARENTS, "Ava": NAME_FROM_BOTH_PARENTS},
            "child_response": message,
            "name_status": name_status,
            "accepted_name": accepted,
            "counterproposal": counter,
            "undecided_reason": undecided,
            "current_display_name": branch.display_name,
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    result = {
        "status": "SAME_WORLD_NAME_ONLY_SUBROUND_COMPLETED",
        "world_id": base.WORLD_ID,
        "step": STEP,
        "subround": "8C_NAME_ONLY",
        "branch_ids": list(world.branches),
        "branch_statuses": {key: item.status.value for key, item in world.branches.items()},
        "name_status": name_status,
        "child_name": branch.display_name,
        "child_response": message,
        "ages_unchanged": ages_before == ages_after,
        "ages": ages_after,
        "births": 0,
        "mortality": "DISABLED_BY_OWNER_REQUEST",
        "memory_rehydration": memory_audit,
        "ledger_event_count": len(world.ledger.events),
        "ledger_valid": world.ledger.verify(),
        "ledger_sha256": world.ledger.events[-1]["event_hash"],
        "output_directory": str(OUT),
    }
    (OUT / "summary.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
