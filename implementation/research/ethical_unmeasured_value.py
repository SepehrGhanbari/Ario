"""Qualitative value-dimension proposals from matched outcome discrepancies.

Companion to success criteria evolution; not a semantic or causal discovery
engine. Explicit qualitative annotations are inputs, not inferred consent.
"""
from dataclasses import asdict, dataclass
from itertools import product
from research import ethical_success_criteria as criteria
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE = "ARIO-UNMEASURED-VALUE-0.1"
MAX_CUES = 256


@dataclass(frozen=True)
class Cue:
    outcome_id: str
    party: str
    theme: str
    description: str
    state: str  # PRESENT / ABSENT / UNKNOWN; explicit, not silence
    statement_ref: str


def _signature(row):
    return tuple((k, row[1][k].lower, row[1][k].upper,
                  row[2][k].lower, row[2][k].upper) for k in sorted(row[2]))


def _pairs(rows):
    good = [x for x in rows if x[0].value_judgment == "USEFUL"]
    bad = [x for x in rows if x[0].value_judgment == "INSUFFICIENT"]
    return [(a,b) for a,b in product(good,bad)
            if a[0].party == b[0].party and _signature(a) == _signature(b)]


def _cue_index(cues, rows, reserved_refs, known_names):
    if type(cues) is not tuple or len(cues)>MAX_CUES:
        raise ValueError("INVALID_CUES")
    index = {x[0].outcome_id:x[0] for x in rows}
    used = set(reserved_refs)
    out, definitions = {}, {}
    for c in cues:
        if (type(c) is not Cue or not all(paired._id(x) for x in
                (c.outcome_id,c.party,c.theme,c.statement_ref))
                or type(c.description) is not str or not 1<=len(c.description.strip())<=1000
                or c.state not in ("PRESENT","ABSENT","UNKNOWN")
                or c.outcome_id not in index or index[c.outcome_id].party != c.party
                or c.statement_ref in used):
            raise ValueError("INVALID_OR_REUSED_CUE")
        theme = c.theme.strip().casefold()
        if theme in known_names:
            raise ValueError("KNOWN_DIMENSION_RENAMED")
        key = (c.party,theme)
        definition = c.description.strip()
        if key in definitions and definitions[key]!=definition:
            raise ValueError("AMBIGUOUS_THEME_DEFINITION")
        definitions[key]=definition
        if (key,c.outcome_id) in out:
            raise ValueError("DUPLICATE_CUE")
        out[key,c.outcome_id] = c
        used.add(c.statement_ref)
    return out,definitions,used


def _state(index,key,row):
    cue = index.get((key,row[0].outcome_id))
    return cue.state if cue else "UNKNOWN"


def _rows_report(rows):
    return [asdict(row[0]) for row in rows]


def discover(*, expected_parent_sha256, discovery_cues, **parent_inputs):
    """Find equal measured outcomes with opposite judgments, propose a concept.

    Only discovery rows and cues choose proposals. The parent holdout is never
    used to select a theme. A theme is a caller annotation of a qualitative
    statement; its semantic novelty is not proved by a string comparison.
    """
    r = {"profile":PROFILE,"status":"UNKNOWN","parent_sha256":None,
         "scope":None,"target_sha256":None,"matched_discrepancies":[],
         "discovery_outcomes":[],"discovery_cues":[],"discovery_refs":[],
         "known_measurements":[],"reserved_parent_holdout_ids":[],
         "reserved_parent_holdout_contexts":[],"reserved_parent_holdout_refs":[],
         "freeze_sequence":None,"candidates":[],"unresolved":[],
         "value_endorsement":"NOT_ESTABLISHED","normative_authority":"NONE",
         "action_authorization":"NONE","runtime_rule_installed":False,
         "historical_mutation":"NONE"}

    def finish():
        r["record_sha256"]=prevention._digest(r)
        return r

    p=criteria.assess(**parent_inputs)
    r["parent_sha256"]=p["record_sha256"]
    if (p["record_sha256"]!=expected_parent_sha256
            or p["status"] not in ("NO_SEPARATING_CRITERION_IN_DECLARED_GRAMMAR",
                                  "CRITERIA_HYPOTHESIS_NOT_VALIDATED",
                                  "COMPLEMENTARY_CRITERIA_CANDIDATES")):
        r["unresolved"].append("CRITERIA_REPLAY_NOT_ESTABLISHED")
        return finish()
    scope,artifact=parent_inputs["scope"],parent_inputs["target_artifact_sha256"]
    r["scope"],r["target_sha256"]=scope,artifact
    train=criteria._read(parent_inputs["discovery"],scope,artifact)
    hold=criteria._read(parent_inputs["validation"],scope,artifact)
    pairs=_pairs(train)
    r["matched_discrepancies"]=[{"useful":a[0].outcome_id,"insufficient":b[0].outcome_id,
                                 "party":a[0].party} for a,b in pairs]
    r["discovery_outcomes"]=_rows_report(train)
    r["freeze_sequence"]=max(x[0].sequence for x in train)
    known={k[1].strip().casefold() for k in train[0][2]}
    r["known_measurements"]=[list(k) for k in sorted(train[0][2])]
    train_refs=set().union(*(x[3] for x in train))
    hold_refs=set().union(*(x[3] for x in hold))
    r["reserved_parent_holdout_ids"]=[x[0].outcome_id for x in hold]
    r["reserved_parent_holdout_contexts"]=[x[0].context_ref for x in hold]
    r["reserved_parent_holdout_refs"]=sorted(hold_refs)
    try:
        idx,defs,used=_cue_index(discovery_cues,train,train_refs|hold_refs,known)
    except (ValueError,TypeError,AttributeError) as e:
        r["unresolved"].append(str(e))
        return finish()
    r["discovery_cues"]=[asdict(c) for c in sorted(discovery_cues,
                        key=lambda x:(x.party,x.theme,x.outcome_id))]
    r["discovery_refs"]=sorted(used-hold_refs)
    if not pairs:
        r["status"]="NO_MATCHED_VALUE_DISCREPANCY"
        return finish()
    for key,definition in sorted(defs.items()):
        relevant=[(a,b) for a,b in pairs if a[0].party==key[0]]
        if not relevant:
            continue
        # Require every matched contrast to agree and two distinct cases
        # per class; overlapping pair products are not independent evidence.
        for useful_state,insufficient_state in (("PRESENT","ABSENT"),("ABSENT","PRESENT")):
            if not all(_state(idx,key,a)==useful_state and _state(idx,key,b)==insufficient_state
                       for a,b in relevant):
                continue
            if min(len({a[0].outcome_id for a,b in relevant}),
                   len({b[0].outcome_id for a,b in relevant}))<2:
                continue
            # Contrary explicit nonmatched statements also remain visible.
            contrary=[x[0].outcome_id for x in train if x[0].party==key[0]
                       and x[0].value_judgment in ("USEFUL","INSUFFICIENT")
                       and _state(idx,key,x) not in ("UNKNOWN", useful_state
                           if x[0].value_judgment=="USEFUL" else insufficient_state)]
            if contrary:
                continue
            proposal={"party":key[0],"concept_name":key[1],
                      "operational_definition":definition,
                      "definition_origin":"DECLARED_QUALITATIVE_ANNOTATION",
                      "useful_prediction":useful_state,"insufficient_prediction":insufficient_state,
                      "source_contrasts":[[a[0].outcome_id,b[0].outcome_id] for a,b in relevant],
                      "source_statement_refs":sorted({idx[key,x[0].outcome_id].statement_ref
                          for pair in relevant for x in pair}),
                      "instrument":{"kind":"OPTIONAL_PARTICIPANT_SELF_REPORT",
                          "question":"In this experience, was the following description applicable?",
                          "description":definition,
                          "responses":["PRESENT","ABSENT","UNKNOWN","DECLINE"],
                          "meaning_question":"Does this aspect matter to you, or not, or is it unclear?",
                          "calibration":"Check interpretation with the participant; do not infer from silence.",
                          "comparison":"Compare fresh cases equal on existing measurements.",
                          "null_rival":"The theme does not distinguish usefulness in fresh matched cases.",
                          "other_rivals":["Context-dependent preference","Unmeasured alternative explanation"],
                          "execution":"PROPOSED_ONLY"},
                      "status":"UNMEASURED_DIMENSION_HYPOTHESIS"}
            proposal["candidate_id"]=prevention._digest(proposal)
            r["candidates"].append(proposal)
    r["status"]=("UNMEASURED_VALUE_DIMENSIONS_PROPOSED" if r["candidates"]
                 else "UNEXPLAINED_VALUE_DISCREPANCY")
    return finish()


def validate(plan, *, expected_plan_sha256, candidate_id, readings, fresh_outcomes,
             parent_inputs, discovery_cues):
    """Replay discovery and assess fresh, declared participant readings.

    A result tests an association, not endorsement or moral importance.
    The parent holdout is reserved and cannot be used again here.
    """
    r={"profile":PROFILE,"status":"UNKNOWN","plan_sha256":expected_plan_sha256,
       "candidate_id":candidate_id,"comparisons":[],"unresolved":[],
       "value_endorsement":"NOT_ESTABLISHED","normative_authority":"NONE",
       "action_authorization":"NONE","historical_mutation":"NONE"}

    def finish():
        r["record_sha256"]=prevention._digest(r)
        return r
    try:
        if type(plan) is not dict or plan.get("record_sha256")!=expected_plan_sha256:
            raise ValueError("PLAN_DIGEST_MISMATCH")
        replay=discover(expected_parent_sha256=plan["parent_sha256"],
                        discovery_cues=discovery_cues,**parent_inputs)
        if replay!=plan or plan["status"]!="UNMEASURED_VALUE_DIMENSIONS_PROPOSED":
            raise ValueError("PLAN_REPLAY_MISMATCH")
        candidate=next(x for x in plan["candidates"] if x["candidate_id"]==candidate_id)
        rows=criteria._read(fresh_outcomes,plan["scope"],plan["target_sha256"])
        # Declared prospective sequence must follow both original splits.
        latest=max(x.sequence for x in parent_inputs["discovery"]+parent_inputs["validation"])
        ids={x["outcome_id"] for x in plan["discovery_outcomes"]}|set(plan["reserved_parent_holdout_ids"])
        contexts={x["context_ref"] for x in plan["discovery_outcomes"]}|set(plan["reserved_parent_holdout_contexts"])
        refs=set(plan["discovery_refs"])|set(plan["reserved_parent_holdout_refs"])
        known={k[1].strip().casefold() for k in plan["known_measurements"]}
        for row in rows:
            x=row[0]
            if (x.outcome_id in ids or x.context_ref in contexts or refs.intersection(row[3])
                    or x.baseline.sequence<=latest or x.party!=candidate["party"]
                    or set(row[2])!={tuple(k) for k in plan["known_measurements"]}
                    or criteria._criterion_result(parent_inputs["old_criteria"],row[2])!="PASS"):
                raise ValueError("REUSED_INCOMPARABLE_OR_NONPROSPECTIVE_OUTCOME")
            ids.add(x.outcome_id);contexts.add(x.context_ref);refs.update(row[3])
        idx,defs,_=_cue_index(readings,rows,refs,known)
        key=(candidate["party"],candidate["concept_name"])
        if set(defs)-{key} or (key in defs and defs[key]!=candidate["operational_definition"]):
            raise ValueError("INSTRUMENT_DEFINITION_CHANGED")
    except (ValueError,TypeError,KeyError,AttributeError,StopIteration) as e:
        r["unresolved"].append(str(e) or "INVALID_VALIDATION")
        return finish()
    r["fresh_outcomes"]=_rows_report(rows)
    r["readings"]=[asdict(c) for c in sorted(readings,key=lambda x:x.outcome_id)]
    for a,b in _pairs(rows):
        sa,sb=_state(idx,key,a),_state(idx,key,b)
        result=("UNKNOWN" if "UNKNOWN" in (sa,sb) else "SUPPORTS" if
                (sa,sb)==(candidate["useful_prediction"],candidate["insufficient_prediction"])
                else "COUNTEREXAMPLE")
        r["comparisons"].append({"useful":a[0].outcome_id,"insufficient":b[0].outcome_id,
                                "readings":[sa,sb],"result":result})
    findings={x["result"] for x in r["comparisons"]}
    covered={x[k] for x in r["comparisons"] for k in ("useful","insufficient")}
    r["status"]=("CONCEPT_PREDICTION_REFUTED" if "COUNTEREXAMPLE" in findings else
                 "BOUNDED_ASSOCIATION_SUPPORTED" if findings=={"SUPPORTS"} and
                 covered=={x[0].outcome_id for x in rows} else "ASSOCIATION_UNRESOLVED")
    return finish()
