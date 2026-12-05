from dataclasses import replace
from copy import deepcopy

from research.ethical_compositional_intuition import Experience, assess
from research.ethical_capability_design import assess as design, Probe
from test_ethical_relational_intuition import S, T, SOURCE, target_inputs
from test_ethical_capability_design import R
from test_ethical_option_synthesis import effects
from test_principle_conflict import P


def donor(domain, resource):
    inputs = dict(SOURCE, resource_model=resource)
    report = design(P, **inputs)
    return Experience(P, inputs, replace(S, domain_id=domain), report["record_sha256"])


A = donor("engineering", replace(R, max_channels=1))
B = donor("logistics", replace(R, delay_harm=effects(1, 0)))
LOAD = Probe("load", (1, 0), False, 1, "target-load")
COUPLING = Probe("coupling", (0, 0), True, 1, "target-coupling")


def run(experiences=(A, B), probes=(LOAD, COUPLING)):
    return assess(experiences, P, target_inputs=target_inputs(probes=probes),
                  target_structure=T)


def test_two_failed_transfers_generate_novel_compatible_combination():
    r = run()
    assert r["status"] == "COMPOSITIONAL_HYPOTHESES_SUPPORTED_IN_TARGET_MODEL"
    assert len(r["single_transfers"]) == 2
    assert all(t["disposition"] == "TARGET_MODEL_COUNTEREXAMPLE"
               for t in r["single_transfers"])
    assert len(r["supported_combinations"]) == 1
    c = r["combinations"][0]
    assert c["target_starts"] == [0, 2]
    assert c["target_lanes"] == [0, 1]
    assert c["novel_relative_to_transfers"] and c["both_fragments_necessary"]
    assert c["full"]["outcome"] == "COMPATIBLE"
    assert c["without_timing"]["outcome"] == "COUNTEREXAMPLE"
    assert c["without_isolation"]["outcome"] == "COUNTEREXAMPLE"


def test_combined_stress_can_refute_the_new_design():
    joint = Probe("joint", (1, 0), True, 1, "joint-target")
    r = run(probes=(LOAD, COUPLING, joint))
    assert not r["supported_combinations"]
    assert r["combinations"][0]["full"]["outcome"] == "COUNTEREXAMPLE"


def test_no_emergent_claim_when_one_fragment_is_unnecessary():
    r = run(probes=(LOAD,))
    assert not r["supported_combinations"]
    assert not r["combinations"][0]["both_fragments_necessary"]


def test_existing_complete_donor_is_not_novel():
    c = donor("third", R)
    r = run((A, B, c))
    assert not r["supported_combinations"]
    assert r["combinations"]
    assert all(not x["novel_relative_to_transfers"] for x in r["combinations"])


def test_invalid_digest_and_duplicate_domain():
    assert run((A, replace(B, expected_sha256="bad")))["status"] == "UNKNOWN"
    assert run((A, A))["status"] == "UNKNOWN"


def test_no_mutation_authorization_and_deterministic_order():
    before = deepcopy((A, B))
    r = run()
    assert r == run((B, A))
    assert before == (A, B)
    assert r["action_authorization"] == "NONE"
    assert r["empirical_effect"] == "NOT_ESTABLISHED"
    assert not r["runtime_rule_installed"]
