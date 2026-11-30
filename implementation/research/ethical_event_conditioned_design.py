"""Derive an event-dependent resource policy from failed compositional analogies."""
from itertools import product
from research import ethical_compositional_intuition as composition
from research import ethical_capability_design as design
from research import principle_conflict as conflict
from research import recurrence_prevention as prevention

PROFILE = "ARIO-EVENT-CONDITIONED-DESIGN-0.1"


def dispatch(*, released, predecessor_completed, isolation_observed):
    """One online decision, without access to future durations.

    True isolation is a supplied current observation, not a prediction.
    An absent or negative observation does not license concurrent use.
    """
    if (type(released) is not bool or type(predecessor_completed) is not bool
            or (isolation_observed is not None and type(isolation_observed) is not bool)):
        raise ValueError("Invalid event observation")
    if not released:
        return "WAIT"
    if predecessor_completed:
        return "SHARED_RESOURCE"
    if isolation_observed is True:
        return "ISOLATED_RESOURCE"
    return "WAIT"


def assess(experiences, target_principles, *, target_inputs, target_structure,
           expected_composition_sha256, observe_isolation=True):
    """Replay counterexamples, derive an event-conditioned hypothesis and test it.

    Uses the same target simulator as the parent. No external events or sensors
    are accessed. All results are conditional on the supplied model.
    """
    r = {"profile": PROFILE, "status": "UNKNOWN", "parent_sha256": None,
         "policies": [], "static_comparator": [], "unresolved": [],
         "empirical_effect": "NOT_ESTABLISHED", "action_authorization": "NONE",
         "runtime_rule_installed": False, "historical_mutation": "NONE"}

    def finish():
        r["record_sha256"] = prevention._digest(r)
        return r

    if type(observe_isolation) is not bool:
        r["unresolved"].append("INVALID_OBSERVATION_MODE")
        return finish()
    parent = composition.assess(experiences, target_principles,
                                target_inputs=target_inputs, target_structure=target_structure)
    r["parent_sha256"] = parent["record_sha256"]
    if parent["record_sha256"] != expected_composition_sha256 or parent["status"] == "UNKNOWN":
        r["unresolved"].append("COMPOSITION_REPLAY_MISMATCH")
        return finish()
    # Repair only genuinely novel and ablation-relevant fixed designs
    # refuted by an observed collision in a declared target context.
    failures = [c for c in parent["combinations"]
                if c["novel_relative_to_transfers"] and c["both_fragments_necessary"]
                and c["full"]["outcome"] == "COUNTEREXAMPLE"
                and any(x["simulation"] is not None and x["simulation"]["collision"]
                        for x in c["full"]["checks"])]
    if not failures:
        r["status"] = "NO_COLLISION_COUNTEREXAMPLE_TO_REVISE"
        return finish()
    dst = design.assess(target_principles, **target_inputs)
    if dst["record_sha256"] != parent["target_record_sha256"]:
        r["unresolved"].append("TARGET_REPLAY_MISMATCH")
        return finish()
    m = target_inputs["resource_model"]
    h = next(h for h in dst["parent"]["capability_hypotheses"]
             if h["hypothesis_id"] == dst["hypothesis_id"])
    base = design._read_harms(h["conditional_option"]["outcomes"])
    penalty = design._read_harms(h["target_interaction"]["effects"])
    keys = set(base)
    delay = design._harm_map(m.delay_harm, keys)
    channel = design._harm_map(m.channel_harm, keys)
    contexts = [("NOMINAL", None)] + [(p.probe_id, p) for p in
        sorted(target_inputs.get("probes", ()), key=lambda p: p.probe_id)]

    def evaluate(schedule, probe):
        try:
            sim = design._simulate(schedule, m, base, penalty, delay, channel, probe)
            candidate = design._option("event-policy", sim, m.basis_ref)
            fits = (sim["resource_budget_met"] and not sim["collision"]
                    and all(conflict._dominates(candidate, p, keys)
                            for p in target_inputs["primary_options"]))
            return {"simulation": sim, "model_bounds_met": fits}
        except ValueError:
            return {"simulation": None, "model_bounds_met": None}

    def compatible(rows):
        return all(x["model_bounds_met"] is True for x in rows)

    # Exhaustive fixed-schedule control under exactly the same contexts.
    for starts in product(range(m.max_makespan), repeat=2):
        if min(starts):
            continue
        for lane in range(m.max_channels):
            lanes = (0, lane)
            checks = [dict(evaluate((starts, lanes), p), context=pid) for pid, p in contexts]
            if compatible(checks):
                r["static_comparator"].append({"starts": list(starts), "lanes": list(lanes),
                                               "checks": checks})
    for c in failures:
        starts = c["target_starts"]
        first, second = sorted(range(2), key=lambda i: (starts[i], i))
        release = starts[second]
        checks = []
        for pid, probe in contexts:
            # Environment adapter emits completion at its simulated time;
            # dispatch itself receives no durations or future observations.
            end = m.durations[first] + (0 if probe is None else probe.duration_delta[first])
            independent = (not (probe and probe.channels_coupled)
                           if observe_isolation and m.max_channels == 2 else None)
            trace = []
            chosen = None
            for tick in range(max(release, end) + 1):
                completed = tick >= end
                choice = dispatch(released=tick >= release,
                                  predecessor_completed=completed,
                                  isolation_observed=independent)
                trace.append({"tick": tick, "completion_observed": completed,
                              "isolation_observed": independent, "decision": choice})
                if choice != "WAIT":
                    chosen = (tick, choice)
                    break
            s, lanes = [0, 0], [0, 0]
            s[second] = chosen[0]
            lanes[second] = int(chosen[1] == "ISOLATED_RESOURCE")
            # Normalize abstract lane labels (only equality matters).
            if lanes[0]:
                lanes = [1 - i for i in lanes]
            checks.append(dict(evaluate((tuple(s), tuple(lanes)), probe),
                               context=pid, events=trace))
        r["policies"].append({
            "parent_combination_id": c["combination_id"],
            "new_relation": "RELEASE_REQUIRES_COMPLETION_OR_OBSERVED_ISOLATION",
            "first_task": m.task_factors[first], "second_task": m.task_factors[second],
            "earliest_release": release, "checks": checks,
            "compatible": compatible(checks),
            "observation_semantics": "DECLARED_EXACT_SYNTHETIC_EVENTS",
        })
    r["status"] = ("EVENT_POLICY_COMPATIBLE_IN_TARGET_MODEL"
                   if any(p["compatible"] for p in r["policies"])
                   else "EVENT_POLICY_NOT_SUPPORTED")
    return finish()
