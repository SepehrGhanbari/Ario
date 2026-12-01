"""Deterministic two-party synthetic dialogue for v0.30."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from collective_discovery_v30 import discover,apply_responses

def problem():
    return {
      "schema":"ARIO_208_NEGOTIATION_PROBLEM_V1",
      "dimensions":{"privacy":[0,1,2],"access":[0,1,2],"schedule":[0,1,2],"cost":[0,1,2]},
      "cost_feature":"cost","budget":2,
      "global_rules":[{"op":"sum_lte","features":["privacy","access"],"value":3}],
      "parties":{
       "A":{"proposal":{"privacy":2,"access":0,"schedule":2,"cost":0},
        "position_components":[
         {"id":"a-private","kind":"means","statement":"Keep the work area private.","feature":"privacy","value":2},
         {"id":"a-exclusive","kind":"means","statement":"Prevent unrestricted public access.","feature":"access","value":0}],
        "needs":[
         {"id":"a-confidentiality","statement":"Protect confidential work.","weight":600,"requirements":[{"feature":"privacy","op":"gte","value":2}],"evidence_ids":["ea1"],"derived_from_components":["a-private"]},
         {"id":"a-predictability","statement":"Keep a predictable usable schedule.","weight":400,"requirements":[{"feature":"schedule","op":"gte","value":1}],"evidence_ids":["ea2"],"derived_from_components":[]}],
        "hard_boundaries":[],"minimum_satisfaction":800},
       "B":{"proposal":{"privacy":0,"access":2,"schedule":2,"cost":0},
        "position_components":[
         {"id":"b-no-private","kind":"means","statement":"Avoid exclusive private control.","feature":"privacy","value":0},
         {"id":"b-open","kind":"means","statement":"Provide open public access.","feature":"access","value":2}],
        "needs":[
         {"id":"b-access","statement":"Ensure meaningful public access.","weight":600,"requirements":[{"feature":"access","op":"gte","value":1}],"evidence_ids":["eb1"],"derived_from_components":["b-open"]},
         {"id":"b-reliability","statement":"Keep access available on a predictable schedule.","weight":400,"requirements":[{"feature":"schedule","op":"gte","value":1}],"evidence_ids":["eb2"],"derived_from_components":[]}],
        "hard_boundaries":[],"minimum_satisfaction":800}},
      "evidence":[
       {"id":"ea1","party":"A","statement":"Private conditions are needed for confidential work.","source_ref":"declared-simulation:A:1","supports_need_ids":["a-confidentiality"]},
       {"id":"ea2","party":"A","statement":"The schedule must be predictable.","source_ref":"declared-simulation:A:2","supports_need_ids":["a-predictability"]},
       {"id":"eb1","party":"B","statement":"The public needs meaningful access.","source_ref":"declared-simulation:B:1","supports_need_ids":["b-access"]},
       {"id":"eb2","party":"B","statement":"Access must be predictably available.","source_ref":"declared-simulation:B:2","supports_need_ids":["b-reliability"]}],
      "unrepresented":[]}

def _question(agenda,party,kind,target):
    return next(q for q in agenda["record"]["questions"]
                if q["party"]==party and q["kind"]==kind and q["target"]==target)

def responses_for(agenda):
    qa=_question(agenda,"A","MEANS_ALTERNATIVES","a-private")
    qb=_question(agenda,"B","NEED_COMPLETENESS","party")
    return [
      {"question_id":qa["id"],"party":"A",
       "answer":"The intended outcome is confidentiality. A controlled encrypted channel could allow collaboration without opening the private workspace.",
       "evidence_refs":["synthetic-dialogue:A:controlled-channel"],
       "assumption_assessments":[{"assumption_id":qa["assumption_ids"][0],"assessment":"REJECTED",
                                  "rationale":"A different mechanism may protect the same outcome; this is a party-declared proposal, not yet verified."}],
       "new_needs":[{"id":"a-collaboration","statement":"Enable controlled collaboration without exposing the underlying private workspace.",
                     "weight":400,"requirements":[{"feature":"privacy","op":"gte","value":3}],
                     "alternative_requirements":[],"derived_from_components":["a-private"]}],
       "capability_proposals":[{"id":"secure-channel",
          "statement":"A controlled encrypted channel for collaboration while retaining privacy.",
          "feature":"secure_channel","value":1,"defaults":{"A":0,"B":0},
          "need_routes":[
            {"need_id":"a-confidentiality","requirements":[{"feature":"privacy","op":"gte","value":1}]},
            {"need_id":"a-collaboration","requirements":[{"feature":"privacy","op":"gte","value":1}]}],
          "constraints":[{"feature":"access","op":"gte","value":1}],"cost":1}]},
      {"question_id":qb["id"],"party":"B",
       "answer":"A further outcome matters: meaningful public access should remain available across an extended time window.",
       "evidence_refs":["synthetic-dialogue:B:extended-window"],
       "assumption_assessments":[{"assumption_id":qb["assumption_ids"][0],"assessment":"SUPPORTED",
                                  "rationale":"This outcome was not represented in the original need list; this is the party's own assessment."}],
       "new_needs":[{"id":"b-extended-access","statement":"Maintain meaningful public access over an extended time window.",
                     "weight":400,"requirements":[{"feature":"access","op":"gte","value":3}],
                     "alternative_requirements":[],"derived_from_components":["b-open"]}],
       "capability_proposals":[{"id":"extended-window",
          "statement":"An extended public-access window with a predictable schedule.",
          "feature":"extended_window","value":1,"defaults":{"A":0,"B":0},
          "need_routes":[{"need_id":"b-extended-access","requirements":[{"feature":"access","op":"gte","value":2}]}],
          "constraints":[{"feature":"schedule","op":"gte","value":1}],"cost":1}]}
    ]

def run():
    agenda=discover(problem(),question_budget=16)
    revision=apply_responses(agenda,agenda["sha256"],responses_for(agenda))
    return agenda,revision
