"""Preserve distinct declared lenses and generate local recovery inquiries.

Companion to the joint creation workshop. Controls equalize the selected
measurement lens, not people or values; no inference of real-world causality.
"""
from dataclasses import asdict, dataclass
from itertools import combinations
from research import ethical_joint_creation as joint
from research import recurrence_prevention as prevention
from research import action_omission_review as paired


PROFILE = "ARIO-DIFFERENCE-INQUIRY-0.1"


@dataclass(frozen=True)
class Lens:
    actor: str
    interest: tuple[str, str, str]
    declaration_ref: str


def _seal(r):
    return dict(r, record_sha256=prevention._digest(r))


def _compare(before, after, coordinate):
    delta = after[coordinate] - before[coordinate]
    return {"change": delta, "assessment": "IMPROVES" if delta < 0 else
            "WORSENS" if delta > 0 else "UNCHANGED"}


def _contrast(before, after, indices):
    readings = [_compare(before, after, i) for i in indices]
    return {"readings": readings, "opposed": {x["assessment"] for x in readings}
            == {"IMPROVES", "WORSENS"}}


def _recovery(states, start, end, indices):
    """Inspect later states, without choosing which interest matters more."""
    before = states[start]
    after = states[end]
    rows = []
    for i in range(end + 1, len(states)):
        candidate = states[i]
        changes = [y-x for x,y in zip(before,candidate)]
        rows.append({"cursor": i, "state": list(candidate),
                     "change_from_start": changes,
                     "worsened_lens_recovered": all(candidate[k] <= before[k]
                         for k in indices if after[k] > before[k]),
                     "improved_lens_gain_retained": all(candidate[k] <= after[k]
                         for k in indices if after[k] < before[k]),
                     "all_modeled_interests_no_worse_than_start": all(x <= 0 for x in changes)})
    return rows


def assess(plan, session, workshop, lenses, *, expected_workshop_sha256):
    """Replay the co-designed comparison tool, then compare distinct lenses.

    No participant preference is estimated. The inquiries concern the model
    and can be used without a shared judgment on the disputed transition.
    """
    r={"profile":PROFILE,"status":"UNKNOWN","workshop_sha256":expected_workshop_sha256,
       "lenses":[],"comparisons":[],"inquiries":[],"unresolved":[],
       "agreement_required":False,"value_endorsement":"NOT_INFERRED",
       "real_world_effect":"NOT_ESTABLISHED","action_authorization":"NONE",
       "runtime_rule_installed":False}
    try:
        s,item=joint._replay(plan,session,workshop,expected_workshop_sha256)
        if s["phase"]!="ACTIVE":
            raise ValueError("ACTIVE_WORKSHOP_REQUIRED")
        if "COMPARE_BOOKMARKS" not in s["enabled"]:
            raise ValueError("ACCEPTED_COMPARISON_REQUIRED")
        if type(lenses) is not tuple or len(lenses)!=2 or not all(
                type(x) is Lens and x.actor in ("HUMAN","ARIO")
                and type(x.interest) is tuple and paired._id(x.declaration_ref)
                for x in lenses):
            raise ValueError("INVALID_LENSES")
        if {x.actor for x in lenses}!={"HUMAN","ARIO"} or len(
                {x.declaration_ref for x in lenses})!=2:
            raise ValueError("DISTINCT_DECLARATIONS_REQUIRED")
        interests=[tuple(k) for k in item["interests"]]
        if len(set(interests))!=len(interests) or any(x.interest not in interests for x in lenses):
            raise ValueError("UNKNOWN_OR_AMBIGUOUS_LENS")
        lenses=sorted(lenses,key=lambda x:x.actor)
        indices=tuple(interests.index(x.interest) for x in lenses)
    except (ValueError,TypeError,KeyError,AttributeError) as e:
        r["unresolved"].append(str(e) or "INVALID_INPUT")
        return _seal(r)
    r["lenses"]=[asdict(x) for x in lenses]
    # Bookmark names are labels; duplicate cursors do not multiply evidence.
    marks=sorted(set(s["bookmarks"].values()))
    for a,b in combinations(marks,2):
        before,after=item["states"][a],item["states"][b]
        distinct=_contrast(before,after,indices)
        controls=[{"shared_lens":lenses[i].actor,
                   **_contrast(before,after,(indices[i],indices[i]))} for i in range(2)]
        row={"from_cursor":a,"to_cursor":b,"before":list(before),"after":list(after),
             "distinct_lenses":distinct,"equal_lens_controls":controls,
             "all_coordinate_changes":[y-x for x,y in zip(before,after)]}
        r["comparisons"].append(row)
        if not distinct["opposed"] or any(c["opposed"] for c in controls):
            continue
        # A new inquiry is executable: inspect the same fixed suffix for a
        # state that repairs the loss while retaining the gain. No transition
        # is invented or executed and no aggregate utility is used.
        recovery=_recovery(item["states"],a,b,indices)
        matches=[x["cursor"] for x in recovery if x["worsened_lens_recovered"]
                 and x["improved_lens_gain_retained"]
                 and x["all_modeled_interests_no_worse_than_start"]]
        inquiry={"comparison":[a,b],"kind":"RECOVER_LOSS_WHILE_RETAINING_GAIN",
                 "prompt":"Can a later modeled state recover the loss without giving up the gain?",
                 "later_states":recovery,"matching_cursors":matches,
                 "result":"MODELED_RECOVERY_WITNESS" if matches else
                          "NO_RECOVERY_ON_THIS_DECLARED_SUFFIX",
                 "difference_dependency":"OPPOSED_LENS_CLASSIFICATION_ONLY",
                 "dissent_retained":True,"recommendation":None}
        inquiry["inquiry_id"]=prevention._digest(inquiry)
        r["inquiries"].append(inquiry)
    r["status"]="DIFFERENCE_GENERATED_INQUIRIES" if r["inquiries"] else (
        "NO_OPPOSED_LENSES_IN_MARKED_STATES" if r["comparisons"] else "INSUFFICIENT_MARKED_STATES")
    return _seal(r)
