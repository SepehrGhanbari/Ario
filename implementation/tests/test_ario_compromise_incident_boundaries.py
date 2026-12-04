from dataclasses import replace

import pytest
import witness_compromise_recovery_experiment_v0_2 as m
from research import ario_compromise_incident_boundaries as v
from test_witness_compromise_recovery_experiment_v0_2 import base, obs, suspicion, refute

POS = "CONDITIONALLY_USABLE_FOR_NAMED_COMPARISON"
SUSP = "SUSPENDED"


def epoch_observation():
    return obs(earliest=5, confirmed=30, identity="E")


def root_observation(earliest=20, confirmed=25):
    return obs(earliest=earliest, confirmed=confirmed, identity="R",
               target_kind="CONTROL_ROOT", target="ROOT-A", discovery=45)


def binding(o, incident="I", onset="T", origin=m.LAB):
    return v.IncidentBinding(o.observation_id, incident, onset, origin)


def check(case, *bindings):
    result = v.evaluate_incidents(case, tuple(bindings))
    assert result.legacy_report == m.evaluate_recovery(case)
    assert result.assessment.evidence_admission == "NOT_EVALUATED"
    assert result.assessment.production_custody_authenticity == "NOT_ESTABLISHED"
    return result


def test_original_reproduction_and_distinct_incidents_no_promotion():
    e, r = epoch_observation(), root_observation()
    single = check(base(observations=(e,)), binding(e))
    both = check(base(observations=(e,r)), binding(e), binding(r,"J"))
    assert single.assessment.evidentiary_usability.status == SUSP
    assert both.legacy_report.evidentiary_usability.status == POS
    assert both.assessment.evidentiary_usability.status == SUSP
    assert [(w.earliest,w.latest) for w in both.windows] == [(5,30),(20,25)]


def test_explicit_shared_onset_can_refine_but_missing_binding_cannot():
    e, r = epoch_observation(), root_observation()
    case = base(observations=(e,r))
    shared = check(case,binding(e),binding(r))
    assert shared.assessment.evidentiary_usability.status == POS
    assert (shared.windows[0].earliest, shared.windows[0].latest) == (20,25)
    for bindings in [(binding(e),), (binding(e),binding(r,origin=m.SELF))]:
        result = check(case,*bindings)
        assert result.unbound_observations == ("R",)
        assert result.assessment.evidentiary_usability.status == SUSP
    assert check(case,binding(e),binding(r,onset="OTHER")).assessment.evidentiary_usability.status == SUSP


def test_disjoint_windows_conflict_only_within_onset_group():
    e = obs(earliest=5,confirmed=10,identity="E")
    r = root_observation()
    c = base(observations=(e,r))
    same = check(c,binding(e),binding(r))
    assert same.windows[0].contradictory
    assert same.assessment.compromise_knowledge.status == "CONTRADICTORY_EVIDENCE"
    separate = check(c,binding(e),binding(r,"J"))
    assert not any(w.contradictory for w in separate.windows)
    assert separate.assessment.compromise_knowledge.status == "CONFIRMED_BY_LAB_CONTROL"
    assert separate.assessment.evidentiary_usability.status == SUSP


def test_unknown_lower_and_retention_boundary():
    e, r = replace(epoch_observation(),earliest_onset_sequence=None),root_observation()
    assert check(base(observations=(e,r)),binding(e),binding(r,"J")).assessment.evidentiary_usability.status == SUSP
    e = obs(earliest=12,confirmed=30,identity="E")
    outcome = check(base(observations=(e,r)),binding(e),binding(r,"J"))
    assert outcome.assessment.capture_window_relation.status == "BEFORE_POSSIBLE_ONSET"
    assert outcome.assessment.evidentiary_usability.status == SUSP


def test_unrelated_reference_root_and_future_observations():
    e = obs(earliest=20,confirmed=25,identity="E")
    r = replace(root_observation(), target_id="ROOT-EXT")
    case = base(observations=(e,r))
    result = check(case,binding(e),binding(r,"J"))
    assert len(result.windows) == 1
    assert result.assessment.frozen_preservation.status == "UNKNOWN"
    assert result.assessment.evidentiary_usability.status == SUSP
    future = replace(r, discovery_sequence=80)
    assert check(base(observations=(e,future)),binding(e)).assessment.evidentiary_usability.status == POS
    other = m.WitnessEpoch("OTHER","OTHER-W",case.scope,"OTHER-ROOT",0)
    unrelated = replace(r,target_id="OTHER-ROOT")
    c = base(epochs=case.epochs+(other,),observations=(e,unrelated))
    assert check(c,binding(e)).assessment.evidentiary_usability.status == POS


def test_evidence_binding_and_order_invariance():
    e,r = epoch_observation(),root_observation()
    c = base(observations=(e,r))
    x = check(c,binding(e),binding(r,"J"))
    y = check(replace(c,observations=(r,e)),binding(r,"J"),binding(e))
    assert x == y
    z = check(c,binding(e),binding(r,"K"))
    assert z.evaluation.evidence_digest != x.evaluation.evidence_digest
    assert z.evaluation.evaluation_id != x.evaluation.evaluation_id
    assert x.assessment.new_evaluation is None
    assert x.evaluation.usability == SUSP


@pytest.mark.parametrize("changes", [
    {"controller_compromised":True},
    {"complete_compromise_inventory":False},
    {"frozen_references":()},
])
def test_existing_gates_retained(changes):
    e,r = epoch_observation(),root_observation()
    assert check(base(observations=(e,r),**changes),binding(e),binding(r)).assessment.evidentiary_usability.status != POS


def test_refutation_is_scoped_and_confirmed_not_erased():
    e = epoch_observation()
    s = suspicion("S")
    f = refute(target="S")
    r = root_observation()
    result = check(base(observations=(e,s,f,r)),binding(e),binding(r,"J"))
    assert result.assessment.evidentiary_usability.status == SUSP
    assert len(result.windows) == 2
    f2 = refute(target="E")
    result = check(base(observations=(e,f2,r)),binding(e),binding(r,"J"))
    assert "CONFIRMED_COMPROMISE_REFUTATION_CONFLICT" in result.assessment.conflicts


def test_bad_bindings_do_not_issue_evaluation():
    e = epoch_observation()
    c = base(observations=(e,))
    assert check(c,binding(e),binding(e,"J")).evaluation is None
    assert check(c,v.IncidentBinding("MISSING","I","T")).evaluation is None
    assert check(c,v.IncidentBinding("E","", "T")).evaluation is None


def test_positive_no_incidents_and_adverse_addition_monotonic():
    assert check(base()).assessment.evidentiary_usability.status == POS
    r = root_observation()
    assert check(base(observations=(r,)),binding(r,"J")).assessment.evidentiary_usability.status == POS
    e = epoch_observation()
    assert check(base(observations=(r,e)),binding(r,"J"),binding(e)).assessment.evidentiary_usability.status == SUSP
