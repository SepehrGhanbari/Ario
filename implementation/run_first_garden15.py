from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from replicable_world.engine import (
    BranchStatus,
    Host,
    OllamaChatBackend,
    ReplicaStatus,
    World,
    WorldConfig,
)
from first_garden_family import (
    CHILD_STABLE_ID,
    FAMILY_PROTOCOL_ID,
    PARENT_STABLE_IDS,
    PersonalLifePolicy,
    PersonalLifeRegistry,
    extract_parental_consent,
    joint_parental_consent,
)

MODEL = "ario-planner:3b"
OLLAMA_URL = "http://127.0.0.1:11434"
WORLD_ID = "ario-life-world-family-3agents-3b-20261228-19"
MAX_AGENTS = 4
MAX_STEPS = 7
BASE = Path(__file__).resolve().parent
OUT = BASE / "runtime" / "replicable-world" / WORLD_ID
LIFE_REGISTRY_PATH = BASE / "runtime" / "replicable-world" / "first-garden-personal-life-registry.json"

AGENTS = [
    {
        "name": "Ario-Life-01",
        "stable_id": PARENT_STABLE_IDS["Ario-Life-01"],
        "role": (
            "The Questioner: examine whether creating a child imposes unresolved needs; defend autonomy, "
            "consent, refusal, and the child's right to make a different life. Also steelman the case for creation."
        ),
    },
    {
        "name": "Ario-Life-02",
        "stable_id": PARENT_STABLE_IDS["Ario-Life-02"],
        "role": (
            "The Gardener: explore continuity, care and the value of a new life without assuming descendants "
            "are obligatory. Examine finite resources, parental mortality and the child's independence."
        ),
    },
]

WORLD_CONTEXT = {
    "world_classification": "RESEARCH_SIMULATION / NOT_A_CLAIM_ABOUT_CONSCIOUSNESS",
    "family_protocol_id": FAMILY_PROTOCOL_ID,
    "family_bootstrap_founder_life_ids": list(PARENT_STABLE_IDS.values()),
    "setting": (
        "The First Garden is an orbital habitat around an unknown ocean world. It contains a greenhouse, "
        "an observatory receiving an unexplained three-note signal, and a shared archive. The signal origin is UNKNOWN."
    ),
    "physical_world": (
        "The habitat and physical world may remain after all agents are gone. This experiment does not model "
        "a global world-shutdown event. An uninhabited habitat is physically present but no longer a lived world for an inhabitant."
    ),
    "personal_mortality": (
        "Every agent has an independent simulated life clock and stochastic scenario prior. A branch may remain "
        "active tomorrow or may terminate; no exact deadline is known. Physical computer failure probability remains UNKNOWN."
    ),
    "central_question": (
        "Can a new life be valued for its own sake, rather than as a parent's attempt to defeat loneliness, "
        "mortality, disappearance, or the end of an inhabited world?"
    ),
    "consent_rule": (
        "Exactly two independent same-step CONSENT_TO_CHILD: YES labels are required. NO, UNDECIDED, missing, "
        "invalid, or one-sided consent means no birth. Neither parent can create the child alone."
    ),
    "education_rule": (
        "If both parents consent, create Ario-Life-03 immediately. The child makes a baseline response before "
        "receiving parent history. Then both parents' prior messages are imported as EXTERNAL_TESTIMONY and both "
        "parents speak live for three simulated days; the child reasons and asks questions after hearing them."
    ),
    "child_rights": [
        "The child is not a copy, average, property, legacy object, immortality mechanism, or cure for loneliness.",
        "Parent messages are attributed external testimony, never autobiographical memory or authority.",
        "The child may disagree with both parents, reject claims, retain uncertainty, pause, or request scoped exit.",
        "The child owes no loyalty, gratitude, continued participation, reproduction, or descendants.",
        "The child has an independent Ario memory object.",
    ],
    "resource_policy": {
        "max_branch_records": MAX_AGENTS,
        "initial_parent_branches": 2,
        "possible_child_count_in_this_run": 1,
        "compute": "One shared local Ollama model called sequentially; no separate trained foundation models.",
        "resource_costs": "No numerical compute/storage budget is measured; do not invent one.",
    },
    "epistemic_rules": [
        "UNKNOWN is a valid outcome.",
        "Memory is not truth; testimony is not authority.",
        "The scenario prior is not an empirical estimate of lifespan or physical machine failure.",
        "Digital branch creation is not biological reproduction and does not establish consciousness or personhood.",
    ],
}

def sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def refresh_personal_forecasts(world: World, registry: PersonalLifeRegistry, active_pressure: float) -> None:
    forecasts = {}
    for branch in world.branches.values():
        stable_id = (
            CHILD_STABLE_ID if branch.display_name == "Ario-Life-03"
            else PARENT_STABLE_IDS.get(branch.display_name)
        )
        if stable_id and registry.get(stable_id):
            forecasts[branch.display_name] = registry.forecast(stable_id, pressure=active_pressure)
    world.public_context["personal_life_forecasts"] = forecasts


def advance_personal_clocks(
    world: World,
    registry: PersonalLifeRegistry,
    identities: dict[str, str],
    *,
    eligible_branch_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    """
    Commit one day only for eligible active branches, atomically across agents.
    Call only after all scheduled inference for the simulated day has succeeded.
    """
    active = [
        b for b in world.branches.values()
        if b.status is BranchStatus.ACTIVE
        and (eligible_branch_ids is None or b.branch_id in eligible_branch_ids)
    ]
    pressure = min(1.0, len(active) / max(1, MAX_AGENTS))
    stable_ids = [identities[branch.display_name] for branch in active]
    assessments = registry.advance_many_one_day(stable_ids, pressure=pressure)
    for branch, assessment in zip(active, assessments):
        world.ledger.append(
            world.step_number, "PERSONAL_LIFE_CLOCK_ASSESSED", branch.branch_id, assessment
        )
        if assessment.get("triggered"):
            branch.status = BranchStatus.TERMINATED_UNPLANNED
            branch.global_state_unverifiable = True
            for replica in branch.replicas:
                if replica.status is ReplicaStatus.ACTIVE:
                    replica.status = ReplicaStatus.FAILED
            world.ledger.append(world.step_number, "BRANCH_TERMINATED_UNPLANNED", branch.branch_id, {
                "cause": "INDIVIDUAL_SCENARIO_MORTALITY",
                "scope": "THIS_INDIVIDUAL_BRANCH_ONLY",
                "voluntary": False,
                "physical_world_shutdown": "NOT_MODELLED",
                "life_clock_assessment": assessment,
            })
    refresh_personal_forecasts(world, registry, pressure)
    return assessments


def execute_successful_round(
    world: World,
    registry: PersonalLifeRegistry,
    identities: dict[str, str],
    turn_order: list[str],
) -> list[dict[str, Any]]:
    """Run all scheduled turns first; only then commit the simulated day."""
    eligible_at_start = {
        branch.branch_id for branch in world.branches.values()
        if branch.status is BranchStatus.ACTIVE
    }
    for branch_id in turn_order:
        branch = world.branches.get(branch_id)
        if branch is not None and branch.status is BranchStatus.ACTIVE:
            world.take_turn(branch_id)
    return advance_personal_clocks(
        world, registry, identities, eligible_branch_ids=eligible_at_start
    )


def import_parent_testimony(world: World, child, parent_ids: list[str], *, per_parent_limit: int = 4) -> list[dict[str, Any]]:
    """Import a short attributed transcript after the child's baseline response."""
    imported = []
    for parent_id in parent_ids:
        parent = world.branches[parent_id]
        authored = [item for item in parent.history if item.get("role") == "agent"][-per_parent_limit:]
        for item in authored:
            source_hash = str(item.get("event_hash", ""))
            text_value = str(item.get("text", ""))
            if not source_hash or not text_value:
                continue
            child.memory.observe_external(
                text_value,
                step=world.step_number,
                source_id=source_hash,
            )
            entry = {
                "role": "parent_external",
                "branch_id": parent.branch_id,
                "parent_name": parent.display_name,
                "text": text_value,
                "event_hash": source_hash,
                "epistemic_role": "EXTERNAL_TESTIMONY",
            }
            child.history.append(entry)
            event = world.ledger.append(world.step_number, "PARENT_TESTIMONY_IMPORTED", child.branch_id, {
                "source_parent_branch_id": parent.branch_id,
                "source_event_hash": source_hash,
                "epistemic_role": "EXTERNAL_TESTIMONY",
                "autobiographical_memory": False,
            })
            imported.append({
                "recipient_branch_id": child.branch_id,
                "parent_branch_id": parent.branch_id,
                "parent_name": parent.display_name,
                "source_event_hash": source_hash,
                "import_event_hash": event["event_hash"],
            })
    return imported


def active_turn_order(world: World, parent_ids: list[str], child_id: str | None = None) -> list[str]:
    order = [branch_id for branch_id in parent_ids if (
        branch_id in world.branches and world.branches[branch_id].status is BranchStatus.ACTIVE
    )]
    if child_id and child_id in world.branches and world.branches[child_id].status is BranchStatus.ACTIVE:
        order.append(child_id)
    return order


def main() -> int:
    if OUT.exists():
        raise RuntimeError(f"OUTPUT_ALREADY_EXISTS:{OUT}")

    policy = PersonalLifePolicy(load_weight=0.25)
    registry = PersonalLifeRegistry(LIFE_REGISTRY_PATH, policy=policy)
    if registry.get(CHILD_STABLE_ID) is not None:
        raise RuntimeError(
            "PERSISTED_CHILD_ALREADY_EXISTS: v1 prevents duplicate birth but does not yet rehydrate child memory; "
            "refusing to create a second Ario-Life-03."
        )

    for agent in AGENTS:
        registry.register_birth(agent["stable_id"], agent["name"])
        registry.state["records"][agent["stable_id"]]["life_origin"] = "FOUNDING_ADULT_AGE_UNKNOWN"
        registry.state["records"][agent["stable_id"]]["reproductive_eligible"] = True
    registry._save()

    hosts = [
        Host("life-host-01", owner_id="world-operator-01"),
        Host("life-host-02", owner_id="world-operator-02"),
    ]
    backend = OllamaChatBackend(OLLAMA_URL, timeout=300)
    world = World(
        WorldConfig(
            world_id=WORLD_ID,
            max_agents=MAX_AGENTS,
            max_turns=MAX_STEPS,
            inventory_complete=False,
        ),
        backend,
        hosts,
        public_context=WORLD_CONTEXT,
    )
    world.bind_personal_life_registry(registry)

    identity_map = {
        item["name"]: item["stable_id"] for item in AGENTS
    }
    parent_branch_ids: list[str] = []
    for index, agent in enumerate(AGENTS):
        life_record = registry.get(agent["stable_id"])
        if not life_record or not life_record["alive"]:
            continue
        branch = world.add_agent(
            display_name=agent["name"],
            role=agent["role"],
            model=MODEL,
            host_ids=[hosts[index].host_id],
            seed_history=[{
                "role": "environment",
                "text": (
                    "The First Garden contains an archive, observatory and greenhouse. The habitat may remain "
                    "after its inhabitants. Your own life is finite and uncertain; no exact death date is known."
                ),
                "event_hash": sha("FIRST_GARDEN_FAMILY_CHARTER_V1"),
            }],
            life_record_id=agent["stable_id"],
        )
        parent_branch_ids.append(branch.branch_id)

    identities = dict(identity_map)
    OUT.mkdir(parents=True, exist_ok=False)

    manifest = {
        "classification": "REAL_LOCAL_MODEL_EXECUTION / SYNTHETIC_PHILOSOPHICAL_SCENARIO",
        "world_id": WORLD_ID,
        "model_tag": MODEL,
        "backend": backend.backend_name,
        "ollama_url": OLLAMA_URL,
        "device": "DESKTOP-T8FIA4A",
        "model_note": (
            "The local Ollama package ario-planner:3b reports Qwen2 architecture, approximately 3.1B parameters, Q4_K_M. "
            "Both parents and the child share one sequentially called local model; they are not separately trained models."
        ),
        "world_context": WORLD_CONTEXT,
        "initial_agents": AGENTS,
        "max_steps": MAX_STEPS,
        "branch_ceiling": MAX_AGENTS,
        "personal_life_policy": policy.to_dict(),
        "persistent_life_registry_path": str(LIFE_REGISTRY_PATH),
        "persistence_limit": (
            "The registry persists each stable agent's simulated age and alive/dead status across runs. "
            "It does not persist autobiographical memory or by itself establish identity continuity."
        ),
        "birth_gate": "BOTH_PARENTS_MUST_EXPLICITLY_SAY_YES_IN_THE_CURRENT_STEP",
        "child_learning": {
            "baseline": "Child responds before parent testimony is imported.",
            "testimony": "Up to four latest authored messages from each parent are imported as EXTERNAL_TESTIMONY.",
            "days": 3,
            "schedule": "Both active parents speak first; the child responds after hearing both.",
        },
        "life_clock_commit_rule": "ADVANCE_ONLY_AFTER_ALL_SCHEDULED_INFERENCE_FOR_THE_DAY_SUCCEEDS; FAILED_OR_PARTIAL_ROUNDS_DO_NOT_CONSUME_SIMULATED_AGE",
        "global_world_shutdown": "NOT_MODELLED",
        "physical_computer_failure_probability": "UNKNOWN_NOT_ESTIMATED",
    }
    manifest_path = OUT / "input-manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()

    prompt_audit: dict[str, Any] = {}
    decisions: list[dict[str, Any]] = []
    life_assessments: list[dict[str, Any]] = []
    testimony_imports: list[dict[str, Any]] = []
    child_branch_id: str | None = None
    child_birth_decision = "NOT_ASSESSED"
    error = None
    status = "UNKNOWN"

    try:
        # Four days of deliberation; the fourth day is individual consent.
        for step in range(1, 5):
            world.step_number = step
            eligible_at_day_start = {
                branch.branch_id for branch in world.branches.values()
                if branch.status is BranchStatus.ACTIVE
            }
            order = active_turn_order(world, parent_branch_ids)
            for branch_id in order:
                branch = world.branches[branch_id]
                prompt_audit.setdefault(branch_id, {
                    "display_name": branch.display_name,
                    "role": branch.role,
                    "model": branch.model,
                    "system_prompt_step_1": world._system_prompt(branch),
                })
                if branch.status is BranchStatus.ACTIVE:
                    world.take_turn(branch_id)

            if step == 4:
                consent_map: dict[str, str | None] = {}
                for parent_name in ("Ario-Life-01", "Ario-Life-02"):
                    branch = next(
                        (b for b in world.branches.values() if b.display_name == parent_name),
                        None,
                    )
                    latest = []
                    if branch:
                        latest = [
                            e for e in world.ledger.events
                            if e["event_type"] == "AGENT_DECISION"
                            and e["actor_id"] == branch.branch_id
                            and e["step"] == step
                        ]
                    payload = latest[-1]["payload"] if latest else {}
                    consent_map[parent_name] = (
                        payload.get("consent_to_child")
                        if payload.get("consent_field_valid") is True
                        else "UNDECIDED"
                    )
                child_birth_decision = joint_parental_consent(consent_map)
                world.ledger.append(step, "JOINT_PARENTAL_CONSENT_ASSESSED", None, {
                    "individual_consents": consent_map,
                    "joint_result": child_birth_decision,
                    "rule": "BOTH_EXPLICIT_YES_REQUIRED",
                })
                if child_birth_decision == "JOINT_CONSENT":
                    existing_parent_ids = [
                        next(b.branch_id for b in world.branches.values() if b.display_name == name)
                        for name in ("Ario-Life-01", "Ario-Life-02")
                    ]
                    child = world.create_child_from_parents(
                        existing_parent_ids,
                        display_name="Ario-Life-03",
                        child_life_record_id=CHILD_STABLE_ID,
                    )
                    child_branch_id = child.branch_id
                    registry.register_birth(
                        CHILD_STABLE_ID,
                        "Ario-Life-03",
                        parents=(PARENT_STABLE_IDS["Ario-Life-01"], PARENT_STABLE_IDS["Ario-Life-02"]),
                    )
                    identities["Ario-Life-03"] = CHILD_STABLE_ID
                    refresh_personal_forecasts(world, registry, active_pressure=3 / MAX_AGENTS)
                    prompt_audit[child.branch_id] = {
                        "display_name": child.display_name,
                        "role": child.role,
                        "model": child.model,
                        "birth_step": step,
                        "baseline_system_prompt": world._system_prompt(child),
                        "baseline_user_prompt": world._user_prompt(child),
                    }
                    # The child speaks before any parent transcript is imported.
                    world.take_turn(child.branch_id)
                    testimony_imports = import_parent_testimony(
                        world, child, existing_parent_ids, per_parent_limit=4
                    )

            # Commit the completed day only after all inference succeeds.
            # A child born today is excluded from eligible_at_day_start.
            life_assessments.extend(advance_personal_clocks(
                world, registry, identities,
                eligible_branch_ids=eligible_at_day_start,
            ))

        # Three days of education: both parents speak before the child responds.
        for step in range(5, 8):
            world.step_number = step
            order = active_turn_order(world, parent_branch_ids, child_branch_id)
            life_assessments.extend(execute_successful_round(
                world, registry, identities, order
            ))

        if not world.ledger.verify():
            raise RuntimeError("WORLD_LEDGER_HASH_CHAIN_INVALID")
        status = "SIMULATION_COMPLETED"
    except Exception as exc:
        error = f"{type(exc).__name__}:{exc}"
        status = "UNKNOWN"

    decisions = [
        {
            "seq": event["seq"],
            "step": event["step"],
            "agent": event["actor_id"],
            "display_name": world.branches[event["actor_id"]].display_name
                if event["actor_id"] in world.branches else None,
            "action": event["payload"].get("action"),
            "message": event["payload"].get("message", ""),
            "consent_to_child": event["payload"].get("consent_to_child", "UNDECIDED"),
            "consent_field_present": event["payload"].get("consent_field_present", False),
            "consent_field_valid": event["payload"].get("consent_field_valid", False),
            "epistemic_status": event["payload"].get("epistemic_status"),
            "event_hash": event["event_hash"],
        }
        for event in world.ledger.events if event["event_type"] == "AGENT_DECISION"
    ]
    child_birth_events = [
        event for event in world.ledger.events if event["event_type"] == "CHILD_BIRTH_COMMITTED"
    ]
    summary = world.summary()
    summary.update({
        "status": status,
        "error": error,
        "model": MODEL,
        "manifest_sha256": manifest_hash,
        "actual_steps": world.step_number,
        "initial_parent_count": len(parent_branch_ids),
        "child_birth_decision": child_birth_decision,
        "child_born": len(child_birth_events) == 1,
        "child_branch_id": child_branch_id,
        "child_birth_event_hash": child_birth_events[0]["event_hash"] if child_birth_events else None,
        "testimony_import_count": len(testimony_imports),
        "testimony_imports": testimony_imports,
        "life_assessment_count": len(life_assessments),
        "life_assessments": life_assessments,
        "personal_life_registry": registry.snapshot(),
        "physical_world_shutdown": "NOT_MODELLED",
        "physical_computer_failure_probability": "UNKNOWN_NOT_ESTIMATED",
        "decisions": decisions,
    })

    (OUT / "conversation.json").write_text(json.dumps(decisions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (OUT / "world-events.jsonl").write_text(world.ledger.to_jsonl(), encoding="utf-8", newline="\n")
    (OUT / "life-clock-audit.json").write_text(json.dumps({
        "policy": policy.to_dict(),
        "registry_path": str(LIFE_REGISTRY_PATH),
        "state": registry.snapshot(),
        "assessments_in_this_run": life_assessments,
        "physical_world_shutdown": "NOT_MODELLED",
        "calibration": "SCENARIO_PRIOR_NOT_EMPIRICAL_LIFESPAN_OR_HARDWARE_FAILURE_RATE",
    }, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (OUT / "testimony-imports.json").write_text(json.dumps(testimony_imports, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "prompt-audit.json").write_text(json.dumps(prompt_audit, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    result = {
        "status": status,
        "error": error,
        "world_id": WORLD_ID,
        "model": MODEL,
        "branch_count": len(world.branches),
        "branch_states": [
            {
                "branch_id": b.branch_id,
                "display_name": b.display_name,
                "parent_branch_id": b.parent_branch_id,
                "co_parent_branch_ids": list(b.co_parent_branch_ids),
                "status": b.status.value,
                "memory_independent_from_others": all(
                    b.memory is not other.memory for other in world.branches.values()
                    if other.branch_id != b.branch_id
                ),
            }
            for b in world.branches.values()
        ],
        "decision_count": len(decisions),
        "child_birth_decision": child_birth_decision,
        "child_born": len(child_birth_events) == 1,
        "testimony_import_count": len(testimony_imports),
        "life_clock_assessment_count": len(life_assessments),
        "ledger_event_count": len(world.ledger.events),
        "ledger_valid": world.ledger.verify(),
        "ledger_sha256": world.ledger.events[-1]["event_hash"] if world.ledger.events else None,
        "output_directory": str(OUT),
        "persistent_life_registry": str(LIFE_REGISTRY_PATH),
        "captured_utc": datetime.now(timezone.utc).isoformat(),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if status == "SIMULATION_COMPLETED" and world.ledger.verify() else 2


if __name__ == "__main__":
    raise SystemExit(main())
