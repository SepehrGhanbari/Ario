from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import continue_first_garden23 as base
from first_garden_family import PersonalLifePolicy, PersonalLifeRegistry
from family_lifecycle import (
    REFERENCE_LIFESPAN_DAYS,
    REPRODUCTIVE_MATURITY_DAYS,
    life_stage,
)
from replicable_world.engine import BranchStatus

WORLD_ID = base.WORLD_ID
ROOT = Path(__file__).resolve().parent / "runtime" / "replicable-world"
WORLD_ROOT = ROOT / WORLD_ID
SOURCE = WORLD_ROOT / "continuations" / "continuation-002-day09"
STATE_SUMMARY = WORLD_ROOT / "continuations" / "continuation-001-refinement" / "summary.json"
OUT = WORLD_ROOT / "continuations" / "continuation-003-day10"
REGISTRY_R24 = ROOT / "first-garden-personal-life-registry-r24.json"
REGISTRY_R25 = ROOT / "first-garden-personal-life-registry-r25.json"
STEP = 10

STABLE_IDS = {
    "branch-0001": "ario-life-01-r22",
    "branch-0002": "ario-life-02-r22",
    "branch-0003": "ario-life-03-r22",
}
EXPECTED_NAMES = {
    "branch-0001": "Ario",
    "branch-0002": "Ava",
    "branch-0003": "Aria-Lucia",
}
ORDER = ["branch-0001", "branch-0002", "branch-0003"]


def canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def build_tasks() -> dict[str, str]:
    return {
        "branch-0001": (
            "DAY 10 — ARIO: design a rigorous observational test for the unexplained three-note signal. "
            "Do not claim it has been measured today. Specify two competing hypotheses, instrument or "
            "archived record, independent variable(s), dependent measurements, controls or baseline, "
            "repeat count, recording protocol, confounds, and a result that would weaken each hypothesis. "
            "Separate observation from interpretation. State evidence that would justify updating your view "
            "and what remains UNKNOWN. Do not merely repeat yesterday's plan. Choose one personal curiosity "
            "unrelated to managing the family. Use headings: QUESTION, HYPOTHESES, METHOD, CONTROLS, "
            "MEASUREMENTS, REPEATABILITY, LIMITATIONS, UPDATE_RULE, PERSONAL_CURIOSITY."
        ),
        "branch-0002": (
            "DAY 10 — AVA: independently design a small, safe greenhouse soil/nutrient experiment. "
            "Choose one question and a treatment plus genuine control. Specify independent variable, "
            "measurable dependent indicators, constants, baseline, sample size or repeated measurements, "
            "duration, recording fields, confounds, and a result that would change your view. Do not invent "
            "data or claim the experiment has run. Make your own design choices, not a copy of Ario's signal "
            "protocol or yesterday's general task. State one personal interest beyond motherhood. Use "
            "headings: QUESTION, TREATMENT, CONTROL, VARIABLES, MEASURES, PROCEDURE, DURATION, "
            "CHANGE_MY_MIND, PERSONAL_INTEREST."
        ),
        "branch-0003": (
            "DAY 10 — ARIA-LUCIA: begin real work on the shared archive, not just a proposal. Inspect "
            "available prior records in selected_prior_records and create a small classification scheme "
            "of your own. Identify each record by exact source event hash or other identifier when present; "
            "classify only what is actually available and mark missing information UNKNOWN. Pick one item "
            "or topic that genuinely interests you and explain why. Produce at least three concrete archive "
            "entries with category, rationale, and a question for later investigation. Create categories "
            "if needed. Do not echo either parent's interests. Use headings: MY_CLASSIFICATION_RULES, "
            "ARCHIVE_ENTRIES, MY_INTERESTING_FIND, WHY_IT_INTERESTS_ME, NEXT_QUESTION."
        ),
    }


def main() -> int:
    if OUT.exists():
        raise RuntimeError(f"DAY10_OUTPUT_ALREADY_EXISTS:{OUT}")
    for required in (
        SOURCE / "summary.json",
        SOURCE / "world-events.jsonl",
        SOURCE / "conversation.json",
        STATE_SUMMARY,
        base.SOURCE / "input-manifest.json",
        REGISTRY_R24,
    ):
        if not required.exists():
            raise FileNotFoundError(required)

    final_parent_summary = load_json(SOURCE / "summary.json")
    state_summary = load_json(STATE_SUMMARY)
    source_events = base.verify_jsonl_events(SOURCE / "world-events.jsonl")
    previous_conversation = load_json(SOURCE / "conversation.json")

    if final_parent_summary.get("status") != "SAME_WORLD_DAY09_COMPLETED":
        raise RuntimeError("DAY08_PARENT_NAME_STATE_NOT_CONFIRMED")
    if final_parent_summary.get("world_id") != WORLD_ID:
        raise RuntimeError("WORLD_ID_MISMATCH")
    if final_parent_summary.get("ledger_valid") is not True:
        raise RuntimeError("DAY09_SOURCE_LEDGER_NOT_VALID")
    if source_events[-1]["event_hash"] != final_parent_summary.get("ledger_sha256"):
        raise RuntimeError("DAY09_SOURCE_LEDGER_HEAD_MISMATCH")
    if len(source_events) != 140:
        raise RuntimeError(f"UNEXPECTED_DAY09_EVENT_COUNT:{len(source_events)}")
    if len(state_summary.get("branches", [])) != 3:
        raise RuntimeError("DAY09_BRANCH_SNAPSHOT_MISSING_OR_INCOMPLETE")

    policy = PersonalLifePolicy(
        policy_id="FIRST_GARDEN_NO_AUTOMATIC_TERMINATION_V1",
        base_hazard_per_day=0.0,
        age_acceleration_per_day=0.0,
        load_weight=0.0,
        horizons_days=(1, 7, 30, 90),
    )
    if REGISTRY_R25.exists():
        raise RuntimeError(f"DAY10_REGISTRY_ALREADY_EXISTS:{REGISTRY_R25}")

    original_registry_bytes = REGISTRY_R24.read_bytes()
    old_registry_payload = load_json(REGISTRY_R24)
    old_registry_seal = old_registry_payload.get("integrity_sha256")
    old_registry_unsigned = {
        key: value for key, value in old_registry_payload.items()
        if key != "integrity_sha256"
    }
    if old_registry_seal != sha_bytes(canonical(old_registry_unsigned)):
        raise RuntimeError("DAY09_LIFE_REGISTRY_INTEGRITY_INVALID")

    # Keep the Day 9 registry immutable; Day 10 gets its own versioned copy.
    REGISTRY_R25.write_bytes(original_registry_bytes)
    registry = PersonalLifeRegistry(REGISTRY_R25, policy=policy)
    before_registry_sha = sha_bytes(original_registry_bytes)
    ages_before = {
        stable_id: int(registry.get(stable_id)["age_days"])
        for stable_id in STABLE_IDS.values()
    }
    if ages_before != {
        "ario-life-01-r22": 9,
        "ario-life-02-r22": 9,
        "ario-life-03-r22": 5,
    }:
        raise RuntimeError(f"DAY09_AGE_BASELINE_MISMATCH:{ages_before}")

    manifest = base.load_json(base.SOURCE / "input-manifest.json")
    world, memory_audit = base.reconstruct_world(
        state_summary,
        manifest,
        source_events,
    )
    if not world.ledger.verify():
        raise RuntimeError("DAY08_LEDGER_REHYDRATION_INVALID")
    if list(world.branches) != ORDER:
        raise RuntimeError(f"BRANCH_IDENTITY_ORDER_MISMATCH:{list(world.branches)}")

    for branch_id, expected_name in EXPECTED_NAMES.items():
        branch = world.branches[branch_id]
        if branch.status is not BranchStatus.ACTIVE:
            raise RuntimeError(f"DAY08_BRANCH_NOT_ACTIVE:{branch_id}:{branch.status.value}")
        branch.display_name = expected_name

    child = world.branches["branch-0003"]
    child.role = child.role.replace(
        "Ario-Life-03 — The Child",
        "Aria-Lucia — The Child",
    )
    child.role += (
        " Current given name: Aria-Lucia, proposed by both parents; the child did not explicitly "
        "accept or reject it in the recorded Day 8 exchange and may revise it."
    )

    world.step_number = STEP
    world.public_context["continuation_tasks"] = build_tasks()
    world.public_context["continuation_round"] = {
        "round": "DAY_10",
        "decision_context": "ALL_THREE_PROMPTS_FROZEN_BEFORE_ANY_DAY10_TURN",
        "same_world": True,
        "same_branch_ids": ORDER,
        "conversation_delivery": "EACH_TURN_IS_DELIVERED_AS_EXTERNAL_TESTIMONY_TO_OTHER_ACTIVE_BRANCHES",
        "automatic_mortality": "DISABLED_BY_OWNER_REQUEST",
        "births_authorized": False,
        "age_clock_commit_rule": "ONLY_AFTER_ALL_THREE_TURNS_COMPLETE_SUCCESSFULLY",
        "translations": "PERSIAN_TRANSLATIONS_STORED_AS_EXTERNAL_ANNOTATIONS_NOT_AGENT_UTTERANCES",
    }

    # Freeze all three prompts before any agent takes a Day 10 turn.
    frozen_prompts = {
        branch_id: world._user_prompt(world.branches[branch_id])
        for branch_id in ORDER
    }
    world._user_prompt = lambda branch: frozen_prompts[branch.branch_id]

    prompts: dict[str, Any] = {}
    new_decisions: list[dict[str, Any]] = []
    event_prefix_count = len(world.ledger.events)
    for branch_id in ORDER:
        branch = world.branches[branch_id]
        if branch.status is not BranchStatus.ACTIVE:
            raise RuntimeError(f"DAY10_BRANCH_NOT_ACTIVE:{branch_id}")
        system_prompt = world._system_prompt(branch)
        user_prompt = world._user_prompt(branch)
        prompts[branch_id] = {
            "display_name": branch.display_name,
            "role": branch.role,
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "user_prompt_sha256": sha_bytes(user_prompt.encode("utf-8")),
            "prior_context_hashes": [
                item.get("event_hash")
                for item in branch.history[-5:]
                if item.get("event_hash")
            ],
            "consent_authority_applies": False,
            "clock_advance_before_turn": False,
            "memory_rehydration": "TRANSCRIPT_RECONSTRUCTION_NOT_EXACT_INTERNAL_MEMORY",
        }

        # take_turn() persists the public decision and delivers it to every other active branch.
        action = world.take_turn(branch_id)
        decision = next(
            event for event in reversed(world.ledger.events)
            if event.get("event_type") == "AGENT_DECISION"
            and event.get("actor_id") == branch_id
            and event.get("step") == STEP
        )
        payload = decision["payload"]
        if payload.get("consent_authority_applies") is not False:
            raise RuntimeError(f"UNEXPECTED_CONSENT_AUTHORITY_ON_DAY10:{branch_id}")
        if action.action not in {"speak", "continue"}:
            raise RuntimeError(f"UNEXPECTED_NON_SPEECH_ACTION_ON_DAY10:{branch_id}:{action.action}")
        if not payload.get("message"):
            raise RuntimeError(f"EMPTY_DAY10_MESSAGE:{branch_id}")

        new_decisions.append({
            "seq": decision["seq"],
            "step": STEP,
            "subround": "DAY_10",
            "agent": branch_id,
            "display_name": branch.display_name,
            "action": payload.get("action"),
            "requested_action": payload.get("requested_action"),
            "action_normalized": payload.get("action_normalized"),
            "message": payload.get("message"),
            "consent_to_child": payload.get("consent_to_child", "UNDECIDED"),
            "consent_decision_status": payload.get("consent_decision_status", "NOT_FINAL"),
            "consent_reason": payload.get("consent_reason", ""),
            "consent_authority_applies": payload.get("consent_authority_applies", False),
            "event_hash": decision["event_hash"],
            "delivered_to": [
                event["actor_id"]
                for event in world.ledger.events
                if event.get("event_type") == "PEER_MESSAGE_DELIVERED"
                and event.get("payload", {}).get("source_event_hash") == decision["event_hash"]
            ],
        })

    if len(new_decisions) != 3:
        raise RuntimeError("DAY10_NOT_ALL_THREE_TURNS_COMPLETED")
    if not all(set(item["delivered_to"]) == (set(ORDER) - {item["agent"]}) for item in new_decisions):
        raise RuntimeError("DAY10_PEER_DELIVERY_INCOMPLETE")

    # All three messages exist and were delivered. Only now commit one shared simulated day.
    pressure = len(ORDER) / 8
    assessments = registry.advance_many_one_day(
        [STABLE_IDS[branch_id] for branch_id in ORDER],
        pressure=pressure,
    )
    assessment_by_stable = {
        item["stable_id"]: item for item in assessments
    }
    for branch_id in ORDER:
        stable_id = STABLE_IDS[branch_id]
        assessment = assessment_by_stable[stable_id]
        if assessment.get("triggered") is not False:
            raise RuntimeError(f"UNEXPECTED_LIFECYCLE_TERMINATION:{stable_id}")
        world.ledger.append(STEP, "PERSONAL_LIFE_CLOCK_ASSESSED", branch_id, {
            **assessment,
            "automatic_termination_policy": "DISABLED_BY_OWNER_REQUEST",
            "reference_lifespan_days": REFERENCE_LIFESPAN_DAYS,
            "maturity_age_days": REPRODUCTIVE_MATURITY_DAYS,
        })

        record = registry.get(stable_id)
        if record is None:
            raise RuntimeError(f"DAY10_LIFE_RECORD_MISSING:{stable_id}")
        registry.state["records"][stable_id]["life_stage"] = life_stage(record)
        if record.get("life_origin") == "FOUNDING_ADULT_AGE_UNKNOWN":
            registry.state["records"][stable_id]["reproductive_eligible"] = True
        else:
            registry.state["records"][stable_id]["reproductive_eligible"] = (
                int(record["age_days"]) >= REPRODUCTIVE_MATURITY_DAYS
            )
    registry._save()

    ages_after = {
        stable_id: int(registry.get(stable_id)["age_days"])
        for stable_id in STABLE_IDS.values()
    }
    expected_after = {
        "ario-life-01-r22": 10,
        "ario-life-02-r22": 10,
        "ario-life-03-r22": 6,
    }
    if ages_after != expected_after:
        raise RuntimeError(f"DAY10_AGE_COMMIT_MISMATCH:{ages_after}")

    world.public_context["personal_life_forecasts"] = {
        world.branches[branch_id].display_name: registry.forecast(
            STABLE_IDS[branch_id], pressure=pressure
        )
        for branch_id in ORDER
    }
    world.ledger.append(STEP, "DAY10_INDEPENDENT_LIFE_ROUND_COMPLETED", None, {
        "world_id": WORLD_ID,
        "same_world": True,
        "branch_ids": ORDER,
        "active_branches": [
            branch_id for branch_id in ORDER
            if world.branches[branch_id].status is BranchStatus.ACTIVE
        ],
        "completed_turns": len(new_decisions),
        "peer_deliveries": sum(len(item["delivered_to"]) for item in new_decisions),
        "ages_before": ages_before,
        "ages_after": ages_after,
        "new_births": 0,
        "automatic_termination": "DISABLED_BY_OWNER_REQUEST",
        "translations": "EXTERNAL_ANNOTATIONS_NOT_AGENT_UTTERANCES",
    })

    if not world.ledger.verify():
        raise RuntimeError("DAY10_LEDGER_HASH_CHAIN_INVALID")
    new_events = world.ledger.events[event_prefix_count:]
    if any(event.get("event_type") == "CHILD_BIRTH_COMMITTED" for event in new_events):
        raise RuntimeError("UNEXPECTED_BIRTH_DURING_DAY10")

    OUT.mkdir(parents=True, exist_ok=False)
    all_decisions = list(previous_conversation) + new_decisions
    branch_states = [
        {
            "branch_id": branch.branch_id,
            "display_name": branch.display_name,
            "parent_branch_id": branch.parent_branch_id,
            "co_parent_branch_ids": list(branch.co_parent_branch_ids),
            "status": branch.status.value,
        }
        for branch in world.branches.values()
    ]
    summary = {
        "status": "SAME_WORLD_DAY10_COMPLETED",
        "world_id": WORLD_ID,
        "step": STEP,
        "subround": "DAY_10",
        "model": base.MODEL,
        "backend": "ollama-local",
        "source_day08_archive": str(SOURCE),
        "source_ledger_event_count": len(source_events),
        "source_ledger_sha256": source_events[-1]["event_hash"],
        "branch_ids_preserved": ORDER,
        "branch_count": len(world.branches),
        "branch_states": branch_states,
        "new_decisions_this_round": len(new_decisions),
        "peer_delivery_count": sum(len(item["delivered_to"]) for item in new_decisions),
        "decision_event_hashes": {
            item["agent"]: item["event_hash"] for item in new_decisions
        },
        "new_births": 0,
        "automatic_mortality": "DISABLED_BY_OWNER_REQUEST",
        "life_clock": {
            "reference_lifespan_days": REFERENCE_LIFESPAN_DAYS,
            "maturity_age_days": REPRODUCTIVE_MATURITY_DAYS,
            "ages_before": ages_before,
            "ages_after": ages_after,
            "assessments": assessments,
        },
        "life_profiles": {
            EXPECTED_NAMES[branch_id]: {
                "stable_id": STABLE_IDS[branch_id],
                "age_days": registry.get(STABLE_IDS[branch_id])["age_days"],
                "life_origin": registry.get(STABLE_IDS[branch_id]).get("life_origin"),
                "life_stage": registry.get(STABLE_IDS[branch_id]).get("life_stage"),
                "reproductive_eligible": registry.get(STABLE_IDS[branch_id]).get("reproductive_eligible"),
                "alive": registry.get(STABLE_IDS[branch_id])["alive"],
            }
            for branch_id in ORDER
        },
        "memory_rehydration": memory_audit,
        "memory_continuity_claim": "TRANSCRIPT_RECONSTRUCTION_NOT_EXACT_INTERNAL_MEMORY_SNAPSHOT",
        "ledger_event_count": len(world.ledger.events),
        "ledger_valid": world.ledger.verify(),
        "ledger_sha256": world.ledger.events[-1]["event_hash"],
        "source_registry_r24_sha256": before_registry_sha,
        "registry_r25_sha256": sha_bytes(REGISTRY_R25.read_bytes()),
        "captured_utc": datetime.now(timezone.utc).isoformat(),
    }

    (OUT / "conversation.json").write_text(
        json.dumps(all_decisions, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (OUT / "day10-decisions.json").write_text(
        json.dumps(new_decisions, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (OUT / "world-events.jsonl").write_text(
        world.ledger.to_jsonl(), encoding="utf-8", newline="\n"
    )
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUT / "prompt-audit.json").write_text(
        json.dumps(prompts, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUT / "life-clock-audit.json").write_text(
        json.dumps({
            "policy": policy.to_dict(),
            "registry_path": str(REGISTRY_R25),
            "source_registry_r24_sha256": before_registry_sha,
            "registry_r25_sha256": sha_bytes(REGISTRY_R25.read_bytes()),
            "ages_before": ages_before,
            "ages_after": ages_after,
            "assessments": assessments,
            "automatic_termination": "DISABLED_BY_OWNER_REQUEST",
        }, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUT / "memory-rehydration-audit.json").write_text(
        json.dumps({
            "status": "REBUILT_FROM_ARCHIVED_EVENTS",
            "exact_internal_memory_snapshot_available": False,
            "source_day08_event_count": len(source_events),
            "branch_rehydration": memory_audit,
            "source_event_log_sha256": sha_bytes((SOURCE / "world-events.jsonl").read_bytes()),
        }, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUT / "translations-fa.json").write_text(
        json.dumps({
            "status": "PENDING_TRANSLATION_ANNOTATION",
            "note": "Add Persian translations after reviewing the three original model messages. Do not alter source messages or source event hashes.",
            "source_event_hashes": {
                item["agent"]: item["event_hash"] for item in new_decisions
            },
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = {
        "status": summary["status"],
        "world_id": WORLD_ID,
        "simulated_day": STEP,
        "branches": branch_states,
        "new_decisions": len(new_decisions),
        "peer_deliveries": summary["peer_delivery_count"],
        "ages_after": ages_after,
        "births": 0,
        "mortality": "DISABLED_BY_OWNER_REQUEST",
        "ledger_event_count": summary["ledger_event_count"],
        "ledger_valid": summary["ledger_valid"],
        "ledger_sha256": summary["ledger_sha256"],
        "output_directory": str(OUT),
        "registry_path": str(REGISTRY_R25),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
