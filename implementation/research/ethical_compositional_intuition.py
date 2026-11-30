"""Bounded compositional analogy: recombine replayed schedule fragments."""
from dataclasses import dataclass
from itertools import permutations

from research import ethical_relational_intuition as analogy
from research import ethical_capability_design as design
from research import principle_conflict as conflict
from research import recurrence_prevention as prevention

PROFILE = "ARIO-COMPOSITIONAL-INTUITION-0.1"


@dataclass(frozen=True)
class Experience:
    principles: tuple
    inputs: dict
    structure: analogy.Structure
    expected_sha256: str


def assess(experiences, target_principles, *, target_inputs, target_structure):
    """Generate novel schedules from distinct domains, then test in destination.

    Distinct declared domains are not proof of independent evidence. No source
    effect estimates are used as target evidence. Sources and target are replayed.
    """
    r = {"profile": PROFILE, "status": "UNKNOWN", "sources": [],
         "target_record_sha256": None, "single_transfers": [], "combinations": [],
         "supported_combinations": [], "unresolved": [],
         "empirical_effect": "NOT_ESTABLISHED", "action_authorization": "NONE",
         "historical_mutation": "NONE", "runtime_rule_installed": False}

    def finish():
        r["record_sha256"] = prevention._digest(r)
        return r

    if (type(experiences) is not tuple or not 2 <= len(experiences) <= 4
            or not all(type(e) is Experience and type(e.structure) is analogy.Structure
                       for e in experiences)
            or type(target_structure) is not analogy.Structure):
        r["unresolved"].append("INVALID_EXPERIENCES")
        return finish()
    domains = [e.structure.domain_id for e in experiences]
    if (not all(type(d) is str for d in domains)
            or len(set(domains)) != len(domains)
            or target_structure.domain_id in domains):
        r["unresolved"].append("DISTINCT_DOMAINS_REQUIRED")
        return finish()

    target = None
    for e in sorted(experiences, key=lambda e: e.structure.domain_id):
        a = analogy.assess(e.principles, target_principles,
                           source_inputs=e.inputs, target_inputs=target_inputs,
                           source_structure=e.structure, target_structure=target_structure,
                           expected_source_sha256=e.expected_sha256)
        domain = e.structure.domain_id
        r["sources"].append({"domain": domain, "expected_sha256": e.expected_sha256,
                             "replay_sha256": a["record_sha256"], "status": a["status"],
                             "mappings": a["mappings"]})
        if a["status"] == "UNKNOWN":
            r["unresolved"].append("UNRESOLVED_REPLAY:" + domain)
            continue
        if target is None:
            target = a["target_report"]
            r["target_record_sha256"] = target["record_sha256"]
        elif target["record_sha256"] != a["target_report"]["record_sha256"]:
            r["unresolved"].append("TARGET_REPLAY_MISMATCH")
            return finish()
        for t in a["transfers"]:
            r["single_transfers"].append(dict(t, domain=domain))
    if r["unresolved"]:
        return finish()
    if not r["single_transfers"]:
        r["status"] = "NO_TRANSFERABLE_FRAGMENTS"
        return finish()

    m = target_inputs["resource_model"]
    h = next(h for h in target["parent"]["capability_hypotheses"]
             if h["hypothesis_id"] == target["hypothesis_id"])
    base = design._read_harms(h["conditional_option"]["outcomes"])
    penalty = design._read_harms(h["target_interaction"]["effects"])
    keys = set(base)
    delay = design._harm_map(m.delay_harm, keys)
    channel = design._harm_map(m.channel_harm, keys)
    contexts = [("NOMINAL", None)] + [(p.probe_id, p) for p in
        sorted(target_inputs.get("probes", ()), key=lambda p: p.probe_id)]

    def evaluate(starts, lanes):
        checks = []
        for pid, p in contexts:
            try:
                sim = design._simulate((tuple(starts), tuple(lanes)), m, base,
                                       penalty, delay, channel, p)
                option = design._option("composition", sim, m.basis_ref)
                fits = (sim["resource_budget_met"] and not sim["collision"]
                        and all(conflict._dominates(option, o, keys)
                                for o in target_inputs["primary_options"]))
                checks.append({"context": pid, "simulation": sim,
                               "model_bounds_met": fits})
            except ValueError:
                checks.append({"context": pid, "simulation": None,
                               "model_bounds_met": None})
        values = [c["model_bounds_met"] for c in checks]
        outcome = "COUNTEREXAMPLE" if False in values else (
            "COMPATIBLE" if all(v is True for v in values) else "UNKNOWN")
        return {"outcome": outcome, "checks": checks}

    singles = r["single_transfers"]
    known = {(tuple(t["target_starts"]), tuple(t["target_lanes"])) for t in singles}
    for a, b in permutations(singles, 2):
        if a["domain"] == b["domain"]:
            continue
        starts, lanes = a["target_starts"], b["target_lanes"]
        # Pure fragments, not arbitrary mixing of full successful solutions.
        if (starts[0] == starts[1] or len(set(a["target_lanes"])) != 1
                or b["target_starts"][0] != b["target_starts"][1]
                or len(set(lanes)) != 2):
            continue
        schedule = (tuple(starts), tuple(lanes))
        ident = prevention._digest([a["domain"], a["transfer_id"],
                                    b["domain"], b["transfer_id"], schedule])
        full = evaluate(starts, lanes)
        without_timing = evaluate([0, 0], lanes)
        without_isolation = evaluate(starts, [0, 0])
        novel = schedule not in known
        necessary = all(v["outcome"] == "COUNTEREXAMPLE"
                        for v in (without_timing, without_isolation))
        entry = {"combination_id": ident, "target_starts": starts, "target_lanes": lanes,
                 "timing_source": [a["domain"], a["transfer_id"]],
                 "isolation_source": [b["domain"], b["transfer_id"]],
                 "novel_relative_to_transfers": novel, "both_fragments_necessary": necessary,
                 "full": full, "without_timing": without_timing,
                 "without_isolation": without_isolation}
        r["combinations"].append(entry)
        if novel and necessary and full["outcome"] == "COMPATIBLE":
            r["supported_combinations"].append(ident)
    r["status"] = ("COMPOSITIONAL_HYPOTHESES_SUPPORTED_IN_TARGET_MODEL"
                   if r["supported_combinations"] else "NO_SUPPORTED_NOVEL_COMPOSITION")
    return finish()
