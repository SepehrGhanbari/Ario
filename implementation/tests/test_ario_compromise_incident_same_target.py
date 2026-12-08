"""Issue #176: discriminate incident binding from target identity in TB-004 v0.3.

Synthetic controls only. The original v0.1/v0.2 and v0.3 sources are unchanged.
"""
import pytest

from test_ario_compromise_incident_boundaries import binding, check, POS, SUSP
from test_witness_compromise_recovery_experiment_v0_2 import base, obs


@pytest.mark.parametrize("early_upper", [8, 30])
def test_same_target_distinct_incidents_are_not_one_onset(early_upper):
    early = obs(earliest=5, confirmed=early_upper, identity="EARLY")
    late = obs(earliest=20, confirmed=25, identity="LATE", discovery=45)
    assert early.target_id == late.target_id
    assert check(base(observations=(late,)), binding(late, "J")).assessment.evidentiary_usability.status == POS
    assert check(base(observations=(early,)), binding(early)).assessment.evidentiary_usability.status == SUSP

    case = base(observations=(early, late))
    separate = check(case, binding(early), binding(late, "J"))
    assert separate.assessment.evidentiary_usability.status == SUSP
    assert sorted((w.earliest, w.latest) for w in separate.windows) == [(5, early_upper), (20, 25)]
    assert not any(w.contradictory for w in separate.windows)
    assert separate.assessment.compromise_knowledge.status == "CONFIRMED_BY_LAB_CONTROL"
    reversed_case = base(observations=(late, early))
    assert separate == check(reversed_case, binding(late, "J"), binding(early))

    shared = check(case, binding(early), binding(late))
    assert len(shared.windows) == 1
    if early_upper == 8:
        assert shared.windows[0].contradictory
        assert shared.assessment.compromise_knowledge.status == "CONTRADICTORY_EVIDENCE"
        assert shared.assessment.evidentiary_usability.status == SUSP
    else:
        assert not shared.windows[0].contradictory
        assert (shared.windows[0].earliest, shared.windows[0].latest) == (20, 25)
        assert shared.assessment.evidentiary_usability.status == POS
    assert shared == check(reversed_case, binding(late), binding(early))

    unbound = check(case, binding(late, "J"))
    assert unbound.unbound_observations == ("EARLY",)
    assert unbound.assessment.evidentiary_usability.status == SUSP
