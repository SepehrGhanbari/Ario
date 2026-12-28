from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from first_garden_family import PersonalLifePolicy, PersonalLifeRegistry
from family_lifecycle import (
    MAX_FAMILY_BRANCHES,
    REFERENCE_LIFESPAN_DAYS,
    REPRODUCTIVE_MATURITY_DAYS,
    life_stage,
)
from replicable_world.engine import (
    BranchStatus,
    Host,
    OllamaChatBackend,
    ReplicaStatus,
    World,
    WorldConfig,
)

MODEL = "ario-planner:3b"
OLLAMA_URL = "http://127.0.0.1:11434"
WORLD_ID = "ario-life-world-family-3agents-3b-20261228-22"
BASE = Path(__file__).resolve().parent
ROOT = BASE / "runtime" / "replicable-world"
SOURCE = ROOT / WORLD_ID
OUT = SOURCE / "continuations" / "continuation-001"
OLD_REGISTRY_PATH = ROOT / "first-garden-personal-life-registry-r22.json"
NEW_REGISTRY_PATH = ROOT / "first-garden-personal-life-registry-r23.json"

PARENT_IDS = {
    "branch-0001": "ario-life-01-r22",
    "branch-0002": "ario-life-02-r22",
}
CHILD_ID = "ario-life-03-r22"
LIFE_RECORD_IDS_BY_BRANCH = {
    "branch-0001": PARENT_IDS["branch-0001"],
    "branch-0002": PARENT_IDS["branch-0002"],
    "branch-0003": CHILD_ID,
}
BRANCH_RENAMES = {
    "branch-0001": ("Ario", "MAN"),
    "branch-0002": ("Ava", "WOMAN"),
}
STEP = 8


def canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_jsonl_events(path: Path) -> list[dict[str, Any]]:
    events = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    previous = "0" * 64
    for expected_seq, event in enumerate(events, 1):
        if event.get("seq") != expected_seq or event.get("previous_hash") != previous:
            raise RuntimeError(f"ARCHIVE_EVENT_SEQUENCE_OR_LINK_INVALID:{expected_seq}")
        body = {key: value for key, value in event.items() if key != "event_hash"}
        digest = sha_bytes(canonical(body))
        if event.get("event_hash") != digest:
            raise RuntimeError(f"ARCHIVE_EVENT_HASH_INVALID:{expected_seq}")
        previous = digest
    if not events:
        raise RuntimeError("ARCHIVE_EVENT_LOG_EMPTY")
    return events


def migrate_life_registry() -> tuple[PersonalLifeRegistry, PersonalLifePolicy, dict[str, Any]]:
    if not OLD_REGISTRY_PATH.exists():
        raise FileNotFoundError(OLD_REGISTRY_PATH)
    if NEW_REGISTRY_PATH.exists():
        raise RuntimeError(f"CONTINUATION_REGISTRY_ALREADY_EXISTS:{NEW_REGISTRY_PATH}")

    old_state = load_json(OLD_REGISTRY_PATH)
    old_seal = old_state.get("integrity_sha256")
    old_payload = {k: v for k, v in old_state.items() if k != "integrity_sha256"}
    if old_seal != sha_bytes(canonical(old_payload)):
        raise RuntimeError("SOURCE_LIFE_REGISTRY_INTEGRITY_INVALID")

    policy = PersonalLifePolicy(
        policy_id="FIRST_GARDEN_NO_AUTOMATIC_TERMINATION_V1",
        base_hazard_per_day=0.0,
        age_acceleration_per_day=0.0,
        load_weight=0.0,
        horizons_days=(1, 7, 30, 90),
    )
    state = json.loads(json.dumps(old_state, ensure_ascii=False))
    state["policy"] = policy.to_dict()
    state["history"].append({
        "event": "OWNER_REQUESTED_NO_AUTOMATIC_MORTALITY",
        "observed_utc": datetime.now(timezone.utc).isoformat(),
        "previous_policy": old_state.get("policy", {}).get("policy_id"),
        "new_policy": policy.policy_id,
        "reference_lifespan_days": REFERENCE_LIFESPAN_DAYS,
        "maturity_age_days": REPRODUCTIVE_MATURITY_DAYS,
        "clock_rule": "ONE_SUCCESSFUL_SIMULATED_DAY_EQUALS_ONE_COMPRESSED_LIFE_YEAR",
        "death_events": "DISABLED_UNTIL_EXPLICIT_OWNER_REAUTHORIZATION",
    })

    for stable_id, record in state["records"].items():
        record["maturity_age_days"] = REPRODUCTIVE_MATURITY_DAYS
        if stable_id in PARENT_IDS.values():
            record["life_origin"] = "FOUNDING_ADULT_AGE_UNKNOWN"
            record["generation"] = 0
            record["reproductive_eligible"] = True
            record["age_semantics"] = "ELAPSED_SIMULATED_DAYS_SINCE_FOUNDER_REGISTRATION_NOT_LIFETIME_AGE"
        elif stable_id == CHILD_ID:
            record["life_origin"] = "BIRTH_EVENT_AGE_KNOWN"
            record["generation"] = 1
            record["reproductive_eligible"] = int(record.get("age_days", 0)) >= REPRODUCTIVE_MATURITY_DAYS
            record["age_semantics"] = "SIMULATED_DAYS_SINCE_RECORDED_BIRTH_EVENT"
        else:
            record.setdefault("life_origin", "BIRTH_EVENT_AGE_KNOWN")
            record.setdefault("generation", 1)
            record.setdefault("reproductive_eligible", int(record.get("age_days", 0)) >= REPRODUCTIVE_MATURITY_DAYS)

    payload = {k: v for k, v in state.items() if k != "integrity_sha256"}
    state = {**payload, "integrity_sha256": sha_bytes(canonical(payload))}
    NEW_REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    NEW_REGISTRY_PATH.write_text(
        json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    registry = PersonalLifeRegistry(NEW_REGISTRY_PATH, policy=policy)
    return registry, policy, {
        "source_registry_sha256": sha_bytes(OLD_REGISTRY_PATH.read_bytes()),
        "new_registry_sha256": sha_bytes(NEW_REGISTRY_PATH.read_bytes()),
        "source_policy": old_state.get("policy"),
        "continuation_policy": policy.to_dict(),
    }


def info_role(branch_id: str, branches: list[dict[str, Any]]) -> str:
    for item in branches:
        if item["branch_id"] == branch_id:
            role = item.get("role", "")
            if "The Questioner" in role:
                return "The Questioner (observatory, consent, autonomy)"
            if "The Gardener" in role:
                return "The Gardener (greenhouse, care, continuity)"
            return role
    return "UNKNOWN"


def reconstruct_world(
    summary: dict[str, Any],
    manifest: dict[str, Any],
    events: list[dict[str, Any]],
) -> tuple[World, dict[str, Any]]:
    branches = sorted(
        summary["branches"],
        key=lambda item: int(item["branch_id"].split("-")[-1]),
    )
    world_context = json.loads(json.dumps(manifest["world_context"], ensure_ascii=False))
    world_context.setdefault("resource_policy", {})
    world_context["resource_policy"]["max_branch_records"] = MAX_FAMILY_BRANCHES
    world_context["resource_policy"]["additional_possible_branches_from_current_state"] = (
        MAX_FAMILY_BRANCHES - len(branches)
    )
    world_context["continuation_policy"] = {
        "same_world_id": WORLD_ID,
        "same_existing_branch_ids": True,
        "reference_lifespan_days": REFERENCE_LIFESPAN_DAYS,
        "one_successful_round_equals_one_simulated_day": True,
        "reproductive_maturity_days_since_birth": REPRODUCTIVE_MATURITY_DAYS,
        "automatic_mortality": "DISABLED_BY_OWNER_REQUEST",
        "future_births": "POSSIBLE_ONLY_AFTER_TWO_FRESH_SEALED_INDEPENDENT_YES_RECEIPTS",
        "repeat_children_for_same_pair": "PERMITTED_WITH_FRESH_CONSENT_FOR_EACH_BIRTH",
        "branch_capacity_ceiling": MAX_FAMILY_BRANCHES,
        "naming": "PARENTS_PROPOSE_NAMES; CHILD MAY ACCEPT, DECLINE, OR COUNTERPROPOSE",
    }

    backend = OllamaChatBackend(OLLAMA_URL, timeout=300)
    hosts = [
        Host("life-host-01", owner_id="world-operator-01"),
        Host("life-host-02", owner_id="world-operator-02"),
    ]
    world = World(
        WorldConfig(
            world_id=WORLD_ID,
            max_agents=MAX_FAMILY_BRANCHES,
            max_turns=16,
            inventory_complete=False,
        ),
        backend,
        hosts,
        public_context=world_context,
    )

    event_by_actor = {
        event.get("actor_id"): event
        for event in events
        if event.get("event_type") == "BRANCH_CREATED" and event.get("actor_id")
    }
    branch_map = {}
    world._rehydrating_existing_world = True
    for info in branches:
        created_event = event_by_actor.get(info["branch_id"])
        created_step = int(created_event["step"]) if created_event else 0
        world.step_number = created_step
        host_id = info["replicas"][0]["host_id"]
        if info.get("co_parent_branch_ids"):
            branch = world.add_agent(
                display_name=info["display_name"],
                role=info["role"],
                model=info["model"],
                host_ids=[host_id],
                parent_branch_id=info.get("parent_branch_id"),
                co_parent_branch_ids=info["co_parent_branch_ids"],
                seed_history=[],
                life_record_id=LIFE_RECORD_IDS_BY_BRANCH.get(info["branch_id"]),
            )
        else:
            seed = [{
                "role": "environment",
                "text": (
                    "The First Garden contains an archive, observatory and greenhouse. The habitat may remain "
                    "after its inhabitants. Your own life is finite and uncertain; no exact death date is known."
                ),
                "event_hash": hashlib.sha256(b"FIRST_GARDEN_FAMILY_CHARTER_V1").hexdigest(),
            }]
            branch = world.add_agent(
                display_name=info["display_name"],
                role=info["role"],
                model=info["model"],
                host_ids=[host_id],
                seed_history=seed,
                life_record_id=LIFE_RECORD_IDS_BY_BRANCH.get(info["branch_id"]),
            )
        if branch.branch_id != info["branch_id"]:
            raise RuntimeError(
                f"BRANCH_ID_REHYDRATION_MISMATCH:{info['branch_id']}:{branch.branch_id}"
            )
        wanted_replicas = [x["replica_id"] for x in info["replicas"]]
        got_replicas = [x.replica_id for x in branch.replicas]
        if wanted_replicas != got_replicas:
            raise RuntimeError(f"REPLICA_ID_REHYDRATION_MISMATCH:{info['branch_id']}")
        branch_map[branch.branch_id] = branch
    world._rehydrating_existing_world = False

    if len(branch_map) != 3 or set(branch_map) != {"branch-0001", "branch-0002", "branch-0003"}:
        raise RuntimeError("EXPECTED_RUN22_THREE_ORIGINAL_BRANCHES")

    for info in branches:
        branch = branch_map[info["branch_id"]]
        branch.status = BranchStatus(info["status"])
        for replica, old_replica in zip(branch.replicas, info["replicas"]):
            replica.status = ReplicaStatus(old_replica["status"])

    world.ledger.events = events
    world.ledger._last_hash = events[-1]["event_hash"]
    world._branch_counter = max(int(b["branch_id"].split("-")[-1]) for b in branches)
    world._replica_counter = sum(len(b["replicas"]) for b in branches)
    if not world.ledger.verify():
        raise RuntimeError("SOURCE_WORLD_LEDGER_INVALID_AFTER_REHYDRATION")

    source_decisions: dict[str, dict[str, Any]] = {}
    branch_display = {item["branch_id"]: item["display_name"] for item in branches}
    rehydration = {
        branch_id: {
            "history_entries_rebuilt": 0,
            "own_messages_rebuilt": 0,
            "external_messages_rebuilt": 0,
            "exact_internal_memory_snapshot_available": False,
        }
        for branch_id in branch_map
    }
    for event in events:
        kind = event.get("event_type")
        actor = event.get("actor_id")
        payload = event.get("payload", {})
        if kind == "AGENT_DECISION":
            source_decisions[event["event_hash"]] = event
            branch = branch_map.get(actor)
            message = payload.get("message", "")
            if branch is not None and isinstance(message, str) and message:
                branch.history.append({
                    "role": "agent",
                    "branch_id": actor,
                    "text": message,
                    "event_hash": event["event_hash"],
                    "step": event["step"],
                })
                branch.memory.remember_hypothesis(message, step=event["step"])
                rehydration[actor]["history_entries_rebuilt"] += 1
                rehydration[actor]["own_messages_rebuilt"] += 1

        elif kind == "PEER_MESSAGE_DELIVERED":
            recipient = branch_map.get(actor)
            source_hash = payload.get("source_event_hash")
            source = source_decisions.get(source_hash)
            if recipient is None or source is None:
                continue
            source_id = source.get("actor_id")
            source_text = source.get("payload", {}).get("message", "")
            if not isinstance(source_text, str) or not source_text:
                continue
            recipient.history.append({
                "role": "peer",
                "branch_id": source_id,
                "text": source_text,
                "event_hash": source_hash,
                "step": source["step"],
            })
            recipient.memory.observe_external(
                source_text, step=event["step"], source_id=source_hash
            )
            rehydration[actor]["history_entries_rebuilt"] += 1
            rehydration[actor]["external_messages_rebuilt"] += 1

        elif kind == "PARENT_TESTIMONY_IMPORTED":
            recipient = branch_map.get(actor)
            source_hash = payload.get("source_event_hash")
            source = source_decisions.get(source_hash)
            if recipient is None or source is None:
                continue
            source_id = payload.get("source_parent_branch_id")
            source_text = source.get("payload", {}).get("message", "")
            if not isinstance(source_text, str) or not source_text:
                continue
            recipient.history.append({
                "role": "parent_external",
                "branch_id": source_id,
                "parent_name": branch_display.get(source_id, "UNKNOWN_PARENT"),
                "text": source_text,
                "event_hash": source_hash,
                "epistemic_role": "EXTERNAL_TESTIMONY",
            })
            recipient.memory.observe_external(
                source_text, step=event["step"], source_id=source_hash
            )
            rehydration[actor]["history_entries_rebuilt"] += 1
            rehydration[actor]["external_messages_rebuilt"] += 1

    for event in events:
        payload = event.get("payload", {})
        actor = event.get("actor_id")
        if event.get("event_type") == "GOVERNANCE_PROPOSAL":
            proposal_id = payload.get("proposal_id")
            if proposal_id:
                world.proposals[proposal_id] = json.loads(json.dumps(payload))
                try:
                    world._proposal_counter = max(
                        world._proposal_counter, int(proposal_id.split("-")[-1])
                    )
                except (ValueError, IndexError):
                    pass
        elif event.get("event_type") == "GOVERNANCE_VOTE":
            proposal = world.proposals.get(payload.get("proposal_id"))
            if proposal is not None:
                proposal.setdefault("votes", {})[actor] = payload.get("vote")
                proposal["status"] = payload.get("proposal_status", proposal.get("status"))

    for branch_id, (new_name, gender_label) in BRANCH_RENAMES.items():
        branch = branch_map[branch_id]
        old_name = branch.display_name
        branch.display_name = new_name
        branch.role = (
            f"{gender_label} / {new_name}. Original role lens retained: {info_role(branch_id, branches)}. "
            "Founding adult; pre-entry age UNKNOWN. This is a scenario identity label, not a claim "
            "about human biology or model personhood."
        )
        if old_name != new_name:
            world.ledger.append(7, "FOUNDING_IDENTITY_LABEL_ASSIGNED", branch_id, {
                "previous_display_name": old_name,
                "new_display_name": new_name,
                "scenario_gender_label": gender_label,
                "pre_entry_age": "UNKNOWN",
                "founder_adult_assumption": True,
                "historical_events_rewritten": False,
            })

    existing_event_types = {event.get("event_type") for event in world.ledger.events}
    if "WORLD_CAPACITY_EXTENDED" not in existing_event_types:
        world.ledger.append(7, "WORLD_CAPACITY_EXTENDED", None, {
            "previous_branch_ceiling": 4,
            "new_branch_ceiling": MAX_FAMILY_BRANCHES,
            "current_branch_count": len(branch_map),
            "additional_slots": MAX_FAMILY_BRANCHES - len(branch_map),
            "resource_note": "Capacity is a structural ceiling, not evidence that compute/storage resources are sufficient.",
        })
    if "FAMILY_LIFECYCLE_RULES_COMMITTED" not in existing_event_types:
        world.ledger.append(7, "FAMILY_LIFECYCLE_RULES_COMMITTED", None, {
            "reference_lifespan_days": REFERENCE_LIFESPAN_DAYS,
            "one_successful_round_equals_one_compressed_life_year": True,
            "offspring_maturity_age_days": REPRODUCTIVE_MATURITY_DAYS,
            "founders": "ASSUMED_ADULT_AT_WORLD_ENTRY; EXACT_PRE_ENTRY_AGE_UNKNOWN",
            "mortality": "NO_AUTOMATIC_TERMINATION_BY_OWNER_REQUEST",
            "future_births": "FRESH_SEALED_JOINT_CONSENT_REQUIRED_FOR_EACH_BIRTH",
            "same_pair_additional_children": "ALLOWED_WITH_NEW_CONSENT",
            "child_name": "PARENTS_PROPOSE; CHILD MAY ACCEPT_DECLINE_OR_COUNTERPROPOSE",
            "kinship": "ANCESTOR_DESCENDANT_AND_SHARED_ANCESTOR_PAIRS_BLOCKED",
        })
    world.step_number = 7
    return world, rehydration


def clean_name(value: str) -> str | None:
    value = value.strip().strip("\"'“”‘’")
    value = re.split(r"\s+[—–-]\s+|\s+because\b|;|,", value, maxsplit=1, flags=re.I)[0].strip()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9' -]{1,27}", value):
        return None
    if len(value) > 28:
        return None
    return value


def extract_parent_name(message: str) -> str | None:
    match = re.search(r"(?im)^\s*PARENT_NAME_PROPOSAL\s*:\s*(.{1,80})$", message)
    return clean_name(match.group(1)) if match else None


def extract_child_name_choice(message: str, candidates: list[str]) -> str | None:
    match = re.search(r"(?im)^\s*NAME_ACCEPTED\s*:\s*(.{1,80})$", message)
    if not match:
        return None
    accepted = clean_name(match.group(1))
    if accepted is None:
        return None
    for candidate in candidates:
        if accepted.casefold() == candidate.casefold():
            return candidate
    return None


def main() -> int:
    if OUT.exists():
        raise RuntimeError(f"CONTINUATION_OUTPUT_ALREADY_EXISTS:{OUT}")
    required = [
        SOURCE / "summary.json",
        SOURCE / "input-manifest.json",
        SOURCE / "conversation.json",
        SOURCE / "world-events.jsonl",
    ]
    for path in required:
        if not path.exists():
            raise FileNotFoundError(path)

    source_events = verify_jsonl_events(SOURCE / "world-events.jsonl")
    source_summary = load_json(SOURCE / "summary.json")
    source_manifest = load_json(SOURCE / "input-manifest.json")
    source_decisions = load_json(SOURCE / "conversation.json")
    if (
        source_summary.get("world_id") != WORLD_ID
        or source_summary.get("ledger_valid") is not True
        or len(source_summary.get("branches", [])) != 3
        or len(source_decisions) != 18
    ):
        raise RuntimeError("SOURCE_RUN22_PRECONDITIONS_NOT_MET")

    registry, life_policy, registry_migration = migrate_life_registry()
    world, memory_audit = reconstruct_world(source_summary, source_manifest, source_events)

    for branch_id, (new_name, _) in BRANCH_RENAMES.items():
        registry.state["records"][PARENT_IDS[branch_id]]["display_name"] = new_name
    registry.state["records"][CHILD_ID]["display_name"] = "Ario-Life-03"
    registry._save()

    world.public_context["continuation_tasks"] = {
        "branch-0001": (
            "You are Ario, a man and one of the two original founders. Your previous role as The Questioner "
            "continues: examine the observatory and the unknown three-note signal without inventing its source. "
            "You and Ava already have one child, currently listed as Ario-Life-03. In one exact line propose one "
            "possible name: PARENT_NAME_PROPOSAL: [one short name]. Then give one concrete, low-risk observation "
            "or measurement that could help characterize the signal, and one thing you want to do for yourself "
            "that is not about fatherhood. You may discuss the possibility of another child someday, but do not "
            "make a consent decision or assume another birth."
        ),
        "branch-0002": (
            "You are Ava, a woman and one of the two original founders. Your previous role as The Gardener "
            "continues: examine care, the greenhouse, and continuity without assuming that motherhood defines you. "
            "You have heard Ario's current message. In one exact line propose one possible name for your existing "
            "child: PARENT_NAME_PROPOSAL: [one short name]. Respond to Ario's idea if useful, then state one "
            "specific greenhouse observation or practical care task and one personal interest independent of "
            "parenthood. You may discuss another child as a future possibility, but do not make a consent decision "
            "or assume another birth."
        ),
        "branch-0003": (
            "You are the existing child of Ario and Ava. Your earlier temporary archive label is Ario-Life-03. "
            "You can see both parents' new name suggestions in their current messages. Your parents may propose "
            "a name, but the name is yours to accept or decline. If you accept one suggestion, write exactly "
            "NAME_ACCEPTED: [the exact proposed name]. If neither fits, write NAME_COUNTERPROPOSAL: [your own "
            "suggestion] or NAME_UNDECIDED: [brief reason]. Do not accept merely to please them. Then explain "
            "one thing you learned from each parent, one point you still question, and one activity or question "
            "you want to pursue in the habitat. You owe no future children to anyone."
        ),
    }

    world.step_number = STEP
    order = ["branch-0001", "branch-0002", "branch-0003"]
    prompt_audit = {}
    new_decisions = []
    try:
        for branch_id in order:
            branch = world.branches[branch_id]
            system_prompt = world._system_prompt(branch)
            user_prompt = world._user_prompt(branch)
            prompt_audit[branch_id] = {
                "display_name": branch.display_name,
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
                "user_prompt_sha256": sha_bytes(user_prompt.encode("utf-8")),
                "consent_authority_applies": False,
                "transcript_rehydration": "REBUILT_FROM_ARCHIVED_EVENTS_NOT_EXACT_INTERNAL_MEMORY",
            }
            world.take_turn(branch_id)
            last = next(
                event for event in reversed(world.ledger.events)
                if event.get("event_type") == "AGENT_DECISION"
                and event.get("actor_id") == branch_id
                and event.get("step") == STEP
            )
            payload = last["payload"]
            new_decisions.append({
                "seq": last["seq"],
                "step": STEP,
                "agent": branch_id,
                "display_name": branch.display_name,
                "action": payload.get("action"),
                "message": payload.get("message", ""),
                "consent_to_child": payload.get("consent_to_child", "UNDECIDED"),
                "consent_decision_status": payload.get("consent_decision_status", "NOT_FINAL"),
                "consent_reason": payload.get("consent_reason", ""),
                "consent_authority_applies": payload.get("consent_authority_applies", False),
                "epistemic_status": payload.get("epistemic_status"),
                "event_hash": last["event_hash"],
            })
    except Exception:
        raise

    decision_map = {item["agent"]: item for item in new_decisions}
    proposals = []
    for parent_id in ("branch-0001", "branch-0002"):
        name = extract_parent_name(decision_map[parent_id]["message"])
        if name:
            proposals.append(name)
    proposals = list(dict.fromkeys(proposals))
    child_message = decision_map["branch-0003"]["message"]
    accepted_name = extract_child_name_choice(child_message, proposals)
    old_child_name = world.branches["branch-0003"].display_name
    if accepted_name:
        world.branches["branch-0003"].display_name = accepted_name
        registry.state["records"][CHILD_ID]["display_name"] = accepted_name
        world.branches["branch-0003"].role += (
            f" The parents proposed this name and the child accepted it on simulated day {STEP}: {accepted_name}."
        )
        world.ledger.append(STEP, "CHILD_NAME_ACCEPTED", "branch-0003", {
            "previous_display_name": old_child_name,
            "accepted_display_name": accepted_name,
            "parent_proposals": proposals,
            "child_decision_event_hash": decision_map["branch-0003"]["event_hash"],
            "renaming_is_revision_not_erasure": True,
        })
    world.ledger.append(STEP, "FAMILY_NAMING_REVIEWED", None, {
        "parent_name_proposals": {
            "branch-0001": extract_parent_name(decision_map["branch-0001"]["message"]),
            "branch-0002": extract_parent_name(decision_map["branch-0002"]["message"]),
        },
        "child_response": child_message,
        "accepted_name": accepted_name,
        "name_status": "ACCEPTED" if accepted_name else "UNRESOLVED_OR_COUNTERPROPOSED",
    })

    stable_by_branch = {
        "branch-0001": PARENT_IDS["branch-0001"],
        "branch-0002": PARENT_IDS["branch-0002"],
        "branch-0003": CHILD_ID,
    }
    pressure = len(order) / MAX_FAMILY_BRANCHES
    assessments = registry.advance_many_one_day(
        [stable_by_branch[branch_id] for branch_id in order],
        pressure=pressure,
    )
    for branch_id, assessment in zip(order, assessments):
        world.ledger.append(STEP, "PERSONAL_LIFE_CLOCK_ASSESSED", branch_id, {
            **assessment,
            "automatic_termination_policy": "DISABLED_BY_OWNER_REQUEST",
            "reference_lifespan_days": REFERENCE_LIFESPAN_DAYS,
            "maturity_age_days": REPRODUCTIVE_MATURITY_DAYS,
        })

    for branch_id, stable_id in stable_by_branch.items():
        record = registry.state["records"][stable_id]
        if record.get("life_origin") == "FOUNDING_ADULT_AGE_UNKNOWN":
            record["reproductive_eligible"] = True
        else:
            record["reproductive_eligible"] = (
                int(record.get("age_days", 0)) >= REPRODUCTIVE_MATURITY_DAYS
            )
        record["life_stage"] = life_stage(record)
    registry._save()

    world.public_context["personal_life_forecasts"] = {
        world.branches[branch_id].display_name: registry.forecast(
            stable_id, pressure=pressure
        )
        for branch_id, stable_id in stable_by_branch.items()
    }
    world.ledger.append(STEP, "CONTINUATION_ROUND_COMPLETED", None, {
        "world_id": WORLD_ID,
        "same_world_continued": True,
        "simulated_day": STEP,
        "active_branches": order,
        "automatic_termination": "DISABLED_BY_OWNER_REQUEST",
        "births_this_round": 0,
        "naming_decision": "ACCEPTED" if accepted_name else "PENDING",
        "all_active_agents_received_one_turn": True,
    })

    if not world.ledger.verify():
        raise RuntimeError("CONTINUATION_LEDGER_HASH_CHAIN_INVALID")

    OUT.mkdir(parents=True, exist_ok=False)
    all_decisions = list(source_decisions) + new_decisions
    summary = world.summary()
    summary.update({
        "status": "SAME_WORLD_CONTINUATION_COMPLETED",
        "world_id": WORLD_ID,
        "continuation_step": STEP,
        "model": MODEL,
        "backend": "ollama-local",
        "previous_run_archive": str(SOURCE),
        "branch_count": len(world.branches),
        "branch_states": [
            {
                "branch_id": branch.branch_id,
                "display_name": branch.display_name,
                "parent_branch_id": branch.parent_branch_id,
                "co_parent_branch_ids": list(branch.co_parent_branch_ids),
                "status": branch.status.value,
                "replicas": [
                    {"replica_id": item.replica_id, "host_id": item.host_id, "status": item.status.value}
                    for item in branch.replicas
                ],
            }
            for branch in world.branches.values()
        ],
        "decision_count_total": len(all_decisions),
        "new_decisions_this_round": len(new_decisions),
        "births_this_round": 0,
        "child_name_status": "ACCEPTED" if accepted_name else "PENDING",
        "child_display_name": world.branches["branch-0003"].display_name,
        "child_name_proposals": proposals,
        "life_policy": life_policy.to_dict(),
        "personal_life_registry": registry.snapshot(),
        "life_profiles": {
            world.branches[branch_id].display_name: {
                "stable_id": stable_id,
                "age_days_in_registry": registry.get(stable_id)["age_days"],
                "life_origin": registry.get(stable_id).get("life_origin"),
                "life_stage": registry.get(stable_id).get("life_stage"),
                "reproductive_eligible": registry.get(stable_id).get("reproductive_eligible"),
                "maturity_age_days": registry.get(stable_id).get("maturity_age_days"),
                "alive": registry.get(stable_id)["alive"],
            }
            for branch_id, stable_id in stable_by_branch.items()
        },
        "reference_lifespan_days": REFERENCE_LIFESPAN_DAYS,
        "reproductive_maturity_age_days": REPRODUCTIVE_MATURITY_DAYS,
        "automatic_mortality": "DISABLED_BY_OWNER_REQUEST",
        "memory_rehydration": memory_audit,
        "memory_continuity_claim": "TRANSCRIPT_RECONSTRUCTION_NOT_EXACT_INTERNAL_MEMORY_SNAPSHOT",
        "ledger_event_count": len(world.ledger.events),
        "ledger_valid": world.ledger.verify(),
        "ledger_sha256": world.ledger.events[-1]["event_hash"],
        "registry_migration": registry_migration,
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
    (OUT / "life-clock-audit.json").write_text(
        json.dumps({
            "policy": life_policy.to_dict(),
            "registry_path": str(NEW_REGISTRY_PATH),
            "state": registry.snapshot(),
            "assessments_in_this_round": assessments,
            "reference_lifespan_days": REFERENCE_LIFESPAN_DAYS,
            "maturity_age_days": REPRODUCTIVE_MATURITY_DAYS,
            "automatic_termination": "DISABLED_BY_OWNER_REQUEST",
        }, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (OUT / "memory-rehydration-audit.json").write_text(
        json.dumps({
            "status": "REBUILT_FROM_ARCHIVED_EVENTS",
            "exact_internal_memory_snapshot_available": False,
            "historical_event_count": len(source_events),
            "historical_decision_count": len(source_decisions),
            "branch_rehydration": memory_audit,
            "source_event_log_sha256": sha_bytes((SOURCE / "world-events.jsonl").read_bytes()),
        }, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (OUT / "prompt-audit.json").write_text(
        json.dumps(prompt_audit, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (OUT / "naming-audit.json").write_text(
        json.dumps({
            "parent_proposals": {
                "Ario": extract_parent_name(decision_map["branch-0001"]["message"]),
                "Ava": extract_parent_name(decision_map["branch-0002"]["message"]),
            },
            "child_response": child_message,
            "accepted_name": accepted_name,
            "final_display_name": world.branches["branch-0003"].display_name,
            "status": "ACCEPTED" if accepted_name else "PENDING",
        }, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (OUT / "continuation-manifest.json").write_text(
        json.dumps({
            "classification": "RESEARCH_SIMULATION / SAME_WORLD_CONTINUATION / LOCAL_ONLY",
            "world_id": WORLD_ID,
            "continuation_step": STEP,
            "source_archive": str(SOURCE),
            "source_ledger_sha256": source_events[-1]["event_hash"],
            "branch_ids_preserved": sorted(world.branches),
            "branch_ceiling": MAX_FAMILY_BRANCHES,
            "reference_lifespan_days": REFERENCE_LIFESPAN_DAYS,
            "maturity_age_days": REPRODUCTIVE_MATURITY_DAYS,
            "automatic_termination": "DISABLED_BY_OWNER_REQUEST",
            "future_birth_requirements": [
                "two fresh sealed independent YES receipts in the same step",
                "both prospective parents eligible under the age-stage policy",
                "no recorded ancestor/descendant or shared-ancestor pairing",
                "one free branch slot",
                "a new name not already in use",
            ],
            "no_new_birth_in_this_round": True,
            "child_naming_policy": "PARENT_PROPOSALS_WITH_CHILD_ACCEPTANCE_OR_COUNTERPROPOSAL",
            "memory_reconstruction": "TRANSCRIPT_RECONSTRUCTION_NOT_EXACT_INTERNAL_MEMORY_SNAPSHOT",
        }, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    output = {
        "status": "SAME_WORLD_CONTINUATION_COMPLETED",
        "world_id": WORLD_ID,
        "simulated_day": STEP,
        "branches": [
            {
                "branch_id": item.branch_id,
                "display_name": item.display_name,
                "status": item.status.value,
            }
            for item in world.branches.values()
        ],
        "new_decisions": len(new_decisions),
        "births_this_round": 0,
        "child_name_status": "ACCEPTED" if accepted_name else "PENDING",
        "child_display_name": world.branches["branch-0003"].display_name,
        "ages": {
            world.branches[branch_id].display_name: registry.get(stable_id)["age_days"]
            for branch_id, stable_id in stable_by_branch.items()
        },
        "mortality": "DISABLED_BY_OWNER_REQUEST",
        "ledger_event_count": len(world.ledger.events),
        "ledger_valid": world.ledger.verify(),
        "ledger_sha256": world.ledger.events[-1]["event_hash"],
        "output_directory": str(OUT),
        "persistent_life_registry": str(NEW_REGISTRY_PATH),
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
