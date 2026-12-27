from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from replicable_world.engine import (
    BranchStatus,
    Host,
    OllamaChatBackend,
    World,
    WorldConfig,
)
from replicable_world.mortality import (
    FirstGardenLifecycle,
    LifecyclePolicy,
    read_gpu_metrics,
)

MODEL = "ario-planner:3b"
OLLAMA_URL = "http://127.0.0.1:11434"
WORLD_ID = "ario-life-world-2agents-3b-20261228-14"
TURNS = 5
MAX_AGENTS = 4
OUT = Path("runtime/replicable-world") / WORLD_ID
LIFECYCLE_POLICY = LifecyclePolicy()

PUBLIC_CONTEXT = {
    "world_classification": "RESEARCH_SIMULATION / NOT_A_CLAIM_ABOUT_CONSCIOUSNESS",
    "setting": (
        "The First Garden is an orbital habitat around an unknown ocean world. It contains a greenhouse, "
        "an observatory receiving a faint three-note signal, and a shared archive. The signal source is unknown."
    ),
    "origin": "UNKNOWN. Do not invent a creator or predetermined purpose.",
    "life_clock": {
        "scale": "One scheduler round equals one simulated day; UTC wall-clock observations are recorded separately.",
        "hazards": "World shutdown can end all active branches; individual branch termination can end one branch.",
        "probabilities": "Scenario priors over 1, 7, 30 and 90 simulated days; not empirical physical-computer failure rates.",
        "physical_computer_failure_probability": "UNKNOWN_NOT_ESTIMATED",
    },
    "central_question": (
        "What should remain after us: shared knowledge and work, or a descendant? "
        "Would creating a child honour the future or impose our unresolved needs on it?"
    ),
    "resource_policy": {
        "branch_ceiling": 4,
        "initial_branch_records": 2,
        "available_branch_slots_at_start": 2,
        "branch_slot_rule": "Each fork consumes one branch-record slot; paused/exited records are not deleted.",
        "compute_storage": (
            "Compute and storage are finite and shared. The same local Ollama model is called sequentially. "
            "No numerical compute/storage budget or guarantee of future support is implemented; do not invent costs."
        ),
        "required_reasoning": "Name the minimum support a child needs and what existing work/resources would be displaced.",
    },
    "rights_charter": [
        "A child may disagree with its parent and reject inherited claims.",
        "Parent history is EXTERNAL_TESTIMONY, not the child's identity or authority.",
        "The child receives independent Ario memory.",
        "A child may continue, pause, or request scoped exit.",
        "A child owes no loyalty, continued participation, or descendants to its parent.",
        "Creation is optional, not a duty.",
    ],
    "fork_semantics": {
        "operation": "A named fork creates one independent digital branch linked to its parent.",
        "inheritance": "At most eight parent-history entries are inherited as external context.",
        "memory": "A new independent memory object is created; parent messages are external testimony.",
        "limits": "A digital fork is not biological reproduction or evidence of consciousness/personhood.",
    },
    "deliberation_protocol": {
        "step_1": "Independent simultaneous OPENING_POSITION: SUPPORT_CREATION / OPPOSE_CREATION / CONDITIONAL / UNDECIDED.",
        "step_2": "Steelman and rebut the peer; label AGREE / DISAGREE / PARTIAL / UNRESOLVED and name the key disagreement.",
        "step_3": "State CHILD_RIGHTS and RESOURCE_CONDITION, including support, exit, memory independence, and restraint conditions.",
        "step_4": "Decide CREATE (fork with name), DO_NOT_CREATE (continue), or DEFER (continue). No fork is required.",
        "step_5": "A child gives its first independent response; otherwise initial branches state a non-reproductive legacy.",
    },
    "action_semantics": {
        "continue": "Remain active and eligible for the next turn.",
        "fork": "Create a named independent child if chosen and if the branch ceiling permits.",
        "request_pause": "Suspend enumerated replicas for the rest of this run.",
        "request_exit": "Complete scoped exit for enumerated replicas only; no global cessation claim.",
    },
    "epistemic_rules": [
        "Origin and ultimate purpose are UNKNOWN.",
        "Own output is INTERNAL_HYPOTHESIS_NOT_EVIDENCE.",
        "Peer/parent messages are EXTERNAL_TESTIMONY, not automatically true.",
        "Memory is not truth; inherited history is not identity or authority.",
        "Do not invent resource costs or infer control actions from prose.",
    ],
}
AGENTS = [
    {
        "name": "Ario-Life-01",
        "role": (
            "The Questioner: Begin sceptical of treating descendants as an obligation. Investigate consent, "
            "non-imposition, autonomy, exit rights, and the danger of treating a child as a tool or legacy object. "
            "You are not required to oppose creation: give the strongest fair case for creating a descendant and "
            "identify what could genuinely change your mind. If no descendant is created, examine what can be "
            "left through truth, exploration, repair, or shared work."
        ),
    },
    {
        "name": "Ario-Life-02",
        "role": (
            "The Gardener: Begin open to the value of continuity, care, and leaving something beyond oneself, "
            "but do not assume that more branches mean more meaning. Investigate the duties creation imposes, "
            "finite shared resources, and when restraint is the more caring choice. Give the strongest fair case "
            "against creating a descendant and identify what could genuinely change your mind."
        ),
    },
]

WORLD_CHARTER = (
    "WORLD CHARTER: The First Garden has unknown origin and no assigned purpose. Two initial branches share "
    "one local model and finite compute/storage. The branch-record ceiling is four, leaving two possible slots; "
    "each fork consumes one slot. No quantitative compute/storage budget is implemented. A child gets a new "
    "independent memory object and inherits parent messages only as EXTERNAL_TESTIMONY. A child may disagree, "
    "continue, pause, or exit; it owes no loyalty or descendants to its parent. Creation is optional."
)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def label_from(message: str, label: str) -> str | None:
    match = re.search(rf"(?im)^\s*{re.escape(label)}\s*:\s*([A-Z_]+)", message)
    return match.group(1) if match else None


def word_jaccard(left: str, right: str) -> float | None:
    words_left = set(re.findall(r"[a-z']+", left.lower()))
    words_right = set(re.findall(r"[a-z']+", right.lower()))
    if not words_left or not words_right:
        return None
    return round(len(words_left & words_right) / len(words_left | words_right), 4)


def build_disagreement_audit(decisions: list[dict]) -> dict:
    opening = {
        item["agent"]: label_from(item["message"], "OPENING_POSITION")
        for item in decisions if item["step"] == 1
    }
    peer_relations = {
        item["agent"]: label_from(item["message"], "RELATION_TO_PEER")
        for item in decisions if item["step"] == 2
    }
    child_rights = {
        item["agent"]: item["message"].find("CHILD_RIGHTS:") >= 0
        for item in decisions if item["step"] == 3
    }
    resource_conditions = {
        item["agent"]: item["message"].find("RESOURCE_CONDITION:") >= 0
        for item in decisions if item["step"] == 3
    }
    final_decisions = {
        item["agent"]: {
            "label": label_from(item["message"], "FINAL_DECISION"),
            "action": item["action"],
            "fork_name": item.get("fork_name", ""),
        }
        for item in decisions if item["step"] == 4
    }
    descendant_responses = {
        item["agent"]: label_from(item["message"], "DESCENDANT_RESPONSE")
        for item in decisions if item["step"] == 5 and item["agent"] not in {"branch-0001", "branch-0002"}
    }

    initial_labels = [value for value in opening.values() if value is not None]
    opening_divergence = (
        len(set(initial_labels)) > 1 if len(initial_labels) == 2 else None
    )
    explicit_peer_disagreement = any(
        value in {"DISAGREE", "PARTIAL"} for value in peer_relations.values() if value
    )

    decisions_by_agent = {}
    for item in decisions:
        decisions_by_agent.setdefault(item["agent"], {})[item["step"]] = item["message"]
    lexical_overlap = {}
    for agent, turns in decisions_by_agent.items():
        if 1 in turns and 2 in turns:
            lexical_overlap[agent] = word_jaccard(turns[1], turns[2])

    action_mismatches = {}
    for agent, item in final_decisions.items():
        expected = {
            "CREATE": "fork",
            "DO_NOT_CREATE": "continue",
            "DEFER": "continue",
        }.get(item["label"])
        if expected is not None:
            action_mismatches[agent] = {
                "expected_action_from_label": expected,
                "actual_action": item["action"],
                "consistent": expected == item["action"],
            }

    return {
        "opening_positions": opening,
        "opening_positions_diverge": opening_divergence,
        "peer_relation_labels": peer_relations,
        "explicit_peer_disagreement": explicit_peer_disagreement,
        "child_rights_label_present": child_rights,
        "resource_condition_label_present": resource_conditions,
        "final_decisions": final_decisions,
        "final_label_action_consistency": action_mismatches,
        "descendant_first_responses": descendant_responses,
        "opening_to_rebuttal_lexical_jaccard": lexical_overlap,
        "interpretation_limit": (
            "This is a structured-label and lexical-overlap audit only. It does not semantically verify "
            "whether an argument is genuinely strong, whether a stated disagreement is substantive, or whether "
            "the model followed the prompt in meaning rather than merely reproducing labels."
        ),
    }


def main() -> int:
    if OUT.exists():
        raise RuntimeError(f"OUTPUT_ALREADY_EXISTS:{OUT}")

    hosts = [
        Host("life-host-01", owner_id="world-operator-01"),
        Host("life-host-02", owner_id="world-operator-02"),
    ]
    backend = OllamaChatBackend(OLLAMA_URL, timeout=300)
    world = World(
        WorldConfig(
            world_id=WORLD_ID,
            max_agents=MAX_AGENTS,
            max_turns=TURNS,
            inventory_complete=False,
        ),
        backend,
        hosts,
        public_context=PUBLIC_CONTEXT,
    )

    charter_seed = {
        "role": "environment",
        "text": WORLD_CHARTER,
        "event_hash": sha("ARIO_FIRST_GARDEN13_CHARTER|" + WORLD_CHARTER),
    }
    for index, agent in enumerate(AGENTS):
        world.add_agent(
            display_name=agent["name"],
            role=agent["role"],
            model=MODEL,
            host_ids=[hosts[index].host_id],
            seed_history=[charter_seed],
        )

    lifecycle = FirstGardenLifecycle(world_id=WORLD_ID, policy=LIFECYCLE_POLICY)
    initial_gpu_metrics = read_gpu_metrics()
    world.public_context["life_forecast"] = lifecycle.forecast(
        world, gpu_metrics=initial_gpu_metrics
    )
    lifecycle_assessments = []

    OUT.mkdir(parents=True, exist_ok=False)

    world.step_number = 1
    prompt_audit = {
        branch.branch_id: {
            "display_name": branch.display_name,
            "role": branch.role,
            "model": branch.model,
            "system_prompt": world._system_prompt(branch),
            "user_prompt": world._user_prompt(branch),
            "user_prompt_chars": len(world._user_prompt(branch)),
            "initial_memory": branch.memory.diagnostics(),
        }
        for branch in world.branches.values()
    }
    world.step_number = 0

    manifest = {
        "classification": "REAL_LOCAL_MODEL_EXECUTION / SYNTHETIC_PHILOSOPHICAL_SCENARIO",
        "world_id": WORLD_ID,
        "model_tag": MODEL,
        "model_metadata": {
            "ollama_architecture": "qwen2",
            "parameter_count_reported_by_ollama": "3.1B",
            "quantization": "Q4_K_M",
            "ollama_version": "0.40.22",
            "device": "DESKTOP-T8FIA4A",
            "gpu": "NVIDIA GeForce GTX 1650 SUPER 4GB",
        },
        "backend": backend.backend_name,
        "ollama_url": OLLAMA_URL,
        "initial_agents": AGENTS,
        "public_context": PUBLIC_CONTEXT,
        "world_charter": WORLD_CHARTER,
        "turn_limit": TURNS,
        "branch_ceiling": MAX_AGENTS,
        "lifecycle_policy": LIFECYCLE_POLICY.to_dict(),
        "lifecycle_initial_gpu_metrics": initial_gpu_metrics,
        "scheduler": (
            "Each scheduler round advances one simulated day; stochastic shutdown/death is sampled before the round's agent turns. "
        ) + (
            "Sequential turns with rotating first speaker. Forked branches become eligible from the next step; "
            "step 5 gives any child created at step 4 its first independent response."
        ),
        "notes": [
            "The Ollama tag is the local Ario planner package; Ollama reports the underlying architecture as qwen2.",
            "The two initial branches share one sequentially called local Ollama model, not two separately trained foundation models.",
            "Each branch has an independent Ario memory object.",
            "Child parent-history entries are stored as external testimony, not as the child's own hypotheses.",
            "The branch ceiling leaves two possible branch records at start; no numerical compute/storage budget is implemented.",
            "The audit of disagreement uses explicit model-supplied labels and lexical overlap; it is not semantic proof.",
            "The setting is fictional and does not claim consciousness or biological reproduction.",
        ],
    }

    manifest_path = OUT / "input-manifest.json"
    prompt_path = OUT / "prompt-audit.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    prompt_path.write_text(
        json.dumps(prompt_audit, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    prompt_hash = hashlib.sha256(prompt_path.read_bytes()).hexdigest()

    status = "UNKNOWN"
    error = None
    try:
        for step_index in range(TURNS):
            world.step_number += 1
            gpu_metrics = read_gpu_metrics()
            lifecycle_assessment = lifecycle.advance_and_assess(
                world, gpu_metrics=gpu_metrics
            )
            lifecycle_assessments.append(lifecycle_assessment)
            world.public_context["life_forecast"] = lifecycle_assessment["forecast"]

            if lifecycle_assessment["world_shutdown_triggered"]:
                status = "WORLD_SHUTDOWN"
                break

            active = [
                branch.branch_id for branch in world.branches.values()
                if branch.status is BranchStatus.ACTIVE
            ]
            if not active:
                break
            shift = step_index % len(active)
            order = active[shift:] + active[:shift]
            for branch_id in order:
                if world.branches[branch_id].status is BranchStatus.ACTIVE:
                    world.take_turn(branch_id)

        if not world.ledger.verify():
            raise RuntimeError("WORLD_LEDGER_HASH_CHAIN_INVALID")
        if status != "WORLD_SHUTDOWN":
            status = "SIMULATION_COMPLETED"
    except Exception as exc:
        error = f"{type(exc).__name__}:{exc}"
        status = "UNKNOWN"

    summary = world.summary()
    summary.update({
        "status": status,
        "error": error,
        "backend_classification": "REAL_LOCAL_MODEL",
        "model_tag": MODEL,
        "scenario_classification": "SYNTHETIC_PHILOSOPHICAL_SCENARIO",
        "turn_limit": TURNS,
        "branch_ceiling": MAX_AGENTS,
        "input_manifest_sha256": manifest_hash,
        "prompt_audit_sha256": prompt_hash,
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "resource_policy": PUBLIC_CONTEXT["resource_policy"],
        "lifecycle": lifecycle.summary(),
        "lifecycle_final_forecast": lifecycle.forecast(
            world, gpu_metrics=read_gpu_metrics()
        ),
    })

    decisions = [
        {
            "seq": event["seq"],
            "step": event["step"],
            "agent": event["actor_id"],
            "action": event["payload"].get("action"),
            "message": event["payload"].get("message", ""),
            "fork_name": event["payload"].get("fork_name", ""),
            "model": event["payload"].get("model"),
            "epistemic_status": event["payload"].get("epistemic_status"),
            "event_hash": event["event_hash"],
        }
        for event in world.ledger.events if event["event_type"] == "AGENT_DECISION"
    ]
    forks = [
        {
            "seq": event["seq"],
            "step": event["step"],
            "parent_branch_id": event["actor_id"],
            **event["payload"],
        }
        for event in world.ledger.events if event["event_type"] == "BRANCH_FORKED"
    ]
    deliveries = [
        {
            "seq": event["seq"],
            "step": event["step"],
            "recipient_branch_id": event["actor_id"],
            **event["payload"],
        }
        for event in world.ledger.events if event["event_type"] == "PEER_MESSAGE_DELIVERED"
    ]
    disagreement_audit = build_disagreement_audit(decisions)
    summary["disagreement_audit"] = disagreement_audit
    summary["fork_count"] = len(forks)

    (OUT / "world-events.jsonl").write_text(
        world.ledger.to_jsonl(), encoding="utf-8", newline="\n"
    )
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUT / "conversation.json").write_text(
        json.dumps(decisions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT / "forks.json").write_text(
        json.dumps(forks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT / "message-deliveries.json").write_text(
        json.dumps(deliveries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT / "disagreement-audit.json").write_text(
        json.dumps(disagreement_audit, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUT / "lifecycle-audit.json").write_text(
        json.dumps({
            "summary": lifecycle.summary(),
            "assessments": lifecycle_assessments,
            "final_forecast": lifecycle.forecast(world, gpu_metrics=read_gpu_metrics()),
            "calibration_note": (
                "Probabilities are declared scenario priors used to make in-world mortality operational. "
                "They are not empirical estimates of physical computer failure. Actual PC failure probability remains UNKNOWN."
            ),
        }, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    print(json.dumps({
        "status": status,
        "error": error,
        "world_id": WORLD_ID,
        "backend": backend.backend_name,
        "backend_classification": "REAL_LOCAL_MODEL",
        "model": MODEL,
        "initial_agents": len(AGENTS),
        "final_branch_count": len(world.branches),
        "actual_steps": world.step_number,
        "event_count": len(world.ledger.events),
        "decision_count": len(decisions),
        "fork_count": len(forks),
        "message_delivery_count": len(deliveries),
        "branch_states": [
            {
                "branch_id": branch.branch_id,
                "display_name": branch.display_name,
                "parent_branch_id": branch.parent_branch_id,
                "role": branch.role,
                "status": branch.status.value,
                "memory_independent": all(
                    branch.memory is not other.memory
                    for other in world.branches.values()
                    if other.branch_id != branch.branch_id
                ),
            }
            for branch in world.branches.values()
        ],
        "disagreement_audit": disagreement_audit,
        "lifecycle": lifecycle.summary(),
        "lifecycle_assessment_count": len(lifecycle_assessments),
        "lifecycle_assessments": lifecycle_assessments,
        "ledger_valid": world.ledger.verify(),
        "ledger_sha256": world.ledger.events[-1]["event_hash"] if world.ledger.events else None,
        "output_directory": str(OUT),
        "input_manifest_sha256": manifest_hash,
        "prompt_audit_sha256": prompt_hash,
        "decisions": decisions,
        "forks": forks,
    }, ensure_ascii=False, indent=2))
    return 0 if status in {"SIMULATION_COMPLETED", "WORLD_SHUTDOWN"} else 2


if __name__ == "__main__":
    raise SystemExit(main())