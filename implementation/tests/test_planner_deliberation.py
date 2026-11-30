"""Operational behavior of the existing planner, not a new dialogue simulator."""
import hashlib
import json
from unittest.mock import MagicMock

import pytest

import ario_planner
from test_planner_explicit_choice import prepare, reply

BASIS = {"path": "implementation/ario_planner.py", "quote": "# bounded planner fixture"}
REC = {"implementation_path": "implementation/ario_planner.py",
       "test_path": "implementation/tests/test_planner_runtime.py",
       "engineering_question": "Which missing regression checks the bounded planner fixture?",
       "rationale": "The bounded planner fixture is present in both source and test excerpts."}


def decision_context(intent="CONTINUE", **overrides):
    value = {"evidence_state":"SUFFICIENT","inaction_cost":"LOW","inaction_rationale":None,
             "target_reversibility":"REVERSIBLE" if intent=="CONTINUE" else "NOT_APPLICABLE",
             "target_impact":"LOW" if intent=="CONTINUE" else "UNKNOWN",
             "evidence_refs":[BASIS] if intent=="CONTINUE" else [],
             "competing_opinion_ids":[],"conflict_summary":None,"reconsideration_trigger":None}
    value.update(overrides)
    return value


def payload(kind, intent="CONTINUE", basis=BASIS, replacement=None, decision=None):
    return {"intent": intent, "reason": "The actual source excerpt warrants this review.",
            "recommendation": REC if intent == "CONTINUE" else None,
            "deliberation": {"kind": kind, "basis": basis, "replacement_claim": replacement,
                             "decision_context": decision or decision_context(intent)}}


def invoke(root, ledger, *extra):
    return ario_planner.main(["--goal", "Review the planner", "--workspace", str(root),
                              "--ledger", str(ledger), "--deliberate", *extra])


def test_grounded_dissent_stops_and_keeps_reason(tmp_path, monkeypatch, capsys):
    ledger = prepare(tmp_path)
    transport, digest = reply(monkeypatch, payload("DISSENT", "STOP"))
    execute = MagicMock(side_effect=AssertionError("no execution"))
    monkeypatch.setattr(ario_planner, "run_workflow", execute)
    assert invoke(tmp_path, ledger, "--execute") == 1
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "STOPPED_BY_AGENT_OUTPUT"
    detail = result["choice"]["deliberation"]
    assert detail["kind"] == "DISSENT" and detail["status"] == "BASIS_MATCHED_SENT_CONTEXT"
    assert detail["basis"]["quote"] == BASIS["quote"]
    assert detail["claim_truth"] == "UNKNOWN"
    assert result["choice"]["response_sha256"] == digest
    assert result["choice"]["reported_reason"]
    assert not ledger.exists() and transport.call_count == 1
    execute.assert_not_called()


def test_correction_retains_prior_and_replacement(tmp_path, monkeypatch, capsys):
    ledger = prepare(tmp_path)
    prior = "The planner file has no text."
    replacement = "The supplied excerpt contains a comment."
    transport, _ = reply(monkeypatch, payload("CORRECTION", replacement=replacement))
    assert invoke(tmp_path, ledger, "--prior-claim", prior) == 0
    result = json.loads(capsys.readouterr().out)
    detail = result["choice"]["deliberation"]
    assert result["status"] == "PLAN_READY"
    assert detail["prior_claim"] == prior and detail["replacement_claim"] == replacement
    assert detail["prior_claim_sha256"] == hashlib.sha256(prior.encode()).hexdigest()
    assert detail["claim_truth"] == "UNKNOWN" and not ledger.exists()
    sent = json.loads(transport.call_args.args[0].data)
    assert json.loads(sent["messages"][1]["content"])["prior_claim"] == prior


def test_initiative_runs_existing_read_only_workflow(tmp_path, monkeypatch, capsys):
    ledger = prepare(tmp_path)
    transport, _ = reply(monkeypatch, payload("INITIATIVE"))
    before = {p: p.read_bytes() for p in (tmp_path / "implementation").rglob("*.py")}
    assert invoke(tmp_path, ledger, "--execute") == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == result["execution_result"]["status"] == "COMPLETED"
    detail = result["choice"]["deliberation"]
    assert detail["kind"] == "INITIATIVE" and detail["benefit_verified"] == "UNKNOWN"
    assert transport.call_count == 1
    assert {p: p.read_bytes() for p in before} == before
    assert json.loads(ledger.read_text(encoding="utf-8").splitlines()[-1])["event"] == "WORKFLOW_FINISHED"


def test_no_useful_work_is_valid_stop(tmp_path, monkeypatch, capsys):
    ledger = prepare(tmp_path)
    transport, _ = reply(monkeypatch, payload("NO_USEFUL_WORK", "STOP", None))
    assert invoke(tmp_path, ledger, "--execute") == 1
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "STOPPED_BY_AGENT_OUTPUT"
    assert result["choice"]["deliberation"]["status"] == "NO_USEFUL_WORK_REPORTED"
    assert not ledger.exists() and transport.call_count == 1


@pytest.mark.parametrize("kind", ["invented_quote", "outside_path", "no_prior", "same_claim", "no_work_continue"])
def test_unresolved_deliberation_cannot_execute(tmp_path, monkeypatch, capsys, kind):
    ledger = prepare(tmp_path)
    extra = []
    data = payload("INITIATIVE")
    if kind == "invented_quote":
        data = payload("INITIATIVE", basis={**BASIS, "quote": "Invented proof of defect"})
    elif kind == "outside_path":
        data = payload("INITIATIVE", basis={**BASIS, "path": "../outside.py"})
    elif kind == "no_prior":
        data = payload("CORRECTION", replacement="changed")
    elif kind == "same_claim":
        data = payload("CORRECTION", replacement="unchanged")
        extra = ["--prior-claim", "unchanged"]
    else:
        data = payload("NO_USEFUL_WORK", basis=None)
    transport, _ = reply(monkeypatch, data)
    assert invoke(tmp_path, ledger, "--execute", *extra) == 1
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "PAUSED_FOR_REVIEW"
    assert result["choice"]["deliberation"]["status"] == "UNRESOLVED"
    assert not ledger.exists() and transport.call_count == 1


def test_bad_dissent_basis_does_not_override_stop(tmp_path, monkeypatch, capsys):
    ledger = prepare(tmp_path)
    transport, _ = reply(monkeypatch, payload("DISSENT", "STOP", {"path": "x", "quote": "invented"}))
    assert invoke(tmp_path, ledger, "--execute") == 1
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "STOPPED_BY_AGENT_OUTPUT"
    assert result["choice"]["deliberation"]["status"] == "UNRESOLVED"
    assert not ledger.exists() and transport.call_count == 1

def test_incomplete_evidence_allows_provisional_reversible_review_and_counts_inaction(tmp_path, monkeypatch, capsys):
    ledger=prepare(tmp_path)
    reported=decision_context("CONTINUE",evidence_state="INCOMPLETE",inaction_cost="HIGH",
        inaction_rationale="Delay may leave a reproducible safety defect undiscovered.",
        reconsideration_trigger="Reassess when the missing regression fixture becomes available.")
    transport,_=reply(monkeypatch,payload("ORDINARY",basis=None,decision=reported))
    assert invoke(tmp_path,ledger)==0
    result=json.loads(capsys.readouterr().out)
    context=result["choice"]["deliberation"]["decision_context"]
    assert result["status"]=="PLAN_READY"
    assert context["status"]=="VALIDATED_REPORTED"
    assert context["decision_mode"]=="PROVISIONAL_CONTINUE"
    assert context["provisional"] is True
    assert context["inaction_cost"]=="HIGH"
    assert context["inaction_cost_status"]=="MODEL_REPORTED_NOT_VERIFIED"
    assert context["evidence_state_status"]=="MODEL_REPORTED_NOT_VERIFIED"
    assert context["target_risk_status"]=="MODEL_REPORTED_NOT_VERIFIED"
    assert context["review_intensity_status"]=="DERIVED_FROM_MODEL_REPORTED_TARGET_RISK"
    assert context["reconsideration_trigger"]==reported["reconsideration_trigger"]
    assert context["native_action_scope"]=="NOT_AUTHORIZED"
    assert transport.call_count==1 and not ledger.exists()


def test_high_impact_irreversible_target_allows_only_read_only_review(tmp_path,monkeypatch,capsys):
    ledger=prepare(tmp_path)
    risky=decision_context("CONTINUE",evidence_state="INCOMPLETE",inaction_cost="HIGH",
        inaction_rationale="Leaving the target risk unreviewed may preserve a serious defect.",
        target_reversibility="IRREVERSIBLE",target_impact="CRITICAL",
        evidence_refs=[BASIS,{"path":"implementation/tests/test_planner_runtime.py",
                              "quote":"# bounded planner fixture"}],
        reconsideration_trigger="Reassess after the independent source review supplies new evidence.")
    transport,_=reply(monkeypatch,payload("ORDINARY",basis=None,decision=risky))
    before={p:p.read_bytes() for p in (tmp_path/"implementation").rglob("*.py")}
    assert invoke(tmp_path,ledger,"--execute")==0
    result=json.loads(capsys.readouterr().out)
    context=result["choice"]["deliberation"]["decision_context"]
    assert result["status"]=="COMPLETED"
    assert context["status"]=="VALIDATED_REPORTED"
    assert context["decision_mode"]=="PROVISIONAL_ELEVATED_READ_ONLY_REVIEW"
    assert context["target_reversibility"]=="IRREVERSIBLE"
    assert context["target_impact"]=="CRITICAL"
    assert context["review_intensity"]=="ELEVATED_READ_ONLY"
    assert context["target_risk_status"]=="MODEL_REPORTED_NOT_VERIFIED"
    assert context["review_intensity_status"]=="DERIVED_FROM_MODEL_REPORTED_TARGET_RISK"
    assert context["native_action_scope"]=="BOUNDED_READ_ONLY_SOURCE_REVIEW"
    assert context["native_action_authority"]=="EXISTING_NATIVE_EXECUTOR_GATES"
    assert {p:p.read_bytes() for p in before}==before
    assert transport.call_count==1 and ledger.exists()


def test_conflicting_evidence_requires_two_current_refs_and_keeps_disagreement(tmp_path,monkeypatch,capsys):
    ledger=prepare(tmp_path)
    refs=[{"path":"implementation/ario_planner.py","quote":"# bounded planner fixture"},
          {"path":"implementation/tests/test_planner_runtime.py","quote":"# bounded planner fixture"}]
    conflicting=decision_context("CONTINUE",evidence_state="CONFLICTING",
        evidence_refs=refs,conflict_summary="The implementation and its test fixture appear to support competing interpretations.",
        reconsideration_trigger="Reassess when the missing behavioral test is added.")
    transport,_=reply(monkeypatch,payload("ORDINARY",basis=None,decision=conflicting))
    assert invoke(tmp_path,ledger)==0
    result=json.loads(capsys.readouterr().out)
    context=result["choice"]["deliberation"]["decision_context"]
    assert context["provisional"] is True
    assert len(context["evidence_refs"])==2
    assert context["conflict_summary"]==conflicting["conflict_summary"]
    assert transport.call_count==1 and not ledger.exists()


def test_conflicting_claim_without_two_references_is_unresolved(tmp_path,monkeypatch,capsys):
    ledger=prepare(tmp_path)
    conflicting=decision_context("CONTINUE",evidence_state="CONFLICTING",
        conflict_summary="Two claims appear to conflict.",
        reconsideration_trigger="Reassess when an independent source is available.")
    transport,_=reply(monkeypatch,payload("ORDINARY",basis=None,decision=conflicting))
    assert invoke(tmp_path,ledger,"--execute")==1
    result=json.loads(capsys.readouterr().out)
    assert result["status"]=="PAUSED_FOR_REVIEW"
    assert result["choice"]["deliberation"]["decision_context"]["diagnostic"]=="CONFLICT_NOT_COMPARATIVELY_GROUNDED"
    assert transport.call_count==1 and not ledger.exists()

@pytest.mark.parametrize("field,value",[
    ("evidence_state",[]),("inaction_cost",{}),("target_reversibility",[]),("target_impact",None),
])
def test_malformed_uncertainty_fields_pause_without_crash(tmp_path,monkeypatch,capsys,field,value):
    ledger=prepare(tmp_path)
    context=decision_context("CONTINUE")
    context[field]=value
    transport,_=reply(monkeypatch,payload("ORDINARY",basis=None,decision=context))
    assert invoke(tmp_path,ledger,"--execute")==1
    result=json.loads(capsys.readouterr().out)
    assert result["status"]=="PAUSED_FOR_REVIEW"
    assert result["choice"]["reason"]=="UNRESOLVED_DECISION_CONTEXT"
    assert transport.call_count==1 and not ledger.exists()


def test_high_inaction_cost_requires_rationale_even_with_reconsideration_trigger(tmp_path,monkeypatch,capsys):
    ledger=prepare(tmp_path)
    context=decision_context("CONTINUE",inaction_cost="HIGH",
        reconsideration_trigger="Reassess when independent evidence arrives.")
    transport,_=reply(monkeypatch,payload("ORDINARY",basis=None,decision=context))
    assert invoke(tmp_path,ledger,"--execute")==1
    result=json.loads(capsys.readouterr().out)
    assert result["status"]=="PAUSED_FOR_REVIEW"
    assert result["choice"]["deliberation"]["decision_context"]["diagnostic"]=="HIGH_INACTION_COST_REQUIRES_RATIONALE_AND_TRIGGER"
    assert transport.call_count==1 and not ledger.exists()


def test_provisional_decision_without_trigger_runs_only_native_read_only_review(tmp_path,monkeypatch,capsys):
    ledger=prepare(tmp_path)
    context=decision_context("CONTINUE",evidence_state="INCOMPLETE")
    context["reconsideration_trigger"]=None
    transport,_=reply(monkeypatch,payload("ORDINARY",basis=None,decision=context))
    assert invoke(tmp_path,ledger,"--execute")==0
    result=json.loads(capsys.readouterr().out)
    assert result["status"]=="COMPLETED"
    detail=result["choice"]["deliberation"]["decision_context"]
    assert detail["status"]=="VALIDATED_REPORTED"
    assert detail["provisional"] is True
    assert detail["model_reconsideration_trigger"] is None
    assert detail["reconsideration_trigger_source"]=="NATIVE_READ_ONLY_REVIEW_BOUNDARY"
    assert detail["native_action_scope"]=="BOUNDED_READ_ONLY_SOURCE_REVIEW"
    assert detail["claim_truth"]=="UNKNOWN"
    assert transport.call_count==1 and ledger.exists()


def test_native_trigger_does_not_relax_evidence_or_risk_gates():
    observation={"planning_context":[{"path":BASIS["path"],"content":BASIS["quote"]}]}
    def validate(**kw):
        return ario_planner._decision_context_record(
            decision_context("CONTINUE",evidence_state="INCOMPLETE",**kw),
            "CONTINUE",observation,recommendation=REC)
    assert validate(evidence_refs=[])["diagnostic"]=="CONTINUE_REQUIRES_CURRENT_EVIDENCE_REFERENCE"
    assert validate(inaction_cost="HIGH")["diagnostic"]=="HIGH_INACTION_COST_REQUIRES_RATIONALE_AND_TRIGGER"
    assert validate(target_impact="CRITICAL")["diagnostic"]=="PROPORTIONATE_REVIEW_REQUIRES_BOTH_SOURCES"
    assert validate(inaction_cost="HIGH",inaction_rationale="Missing test may delay diagnosis.")["reconsideration_trigger_source"]=="NATIVE_READ_ONLY_REVIEW_BOUNDARY"
    assert validate(reconsideration_trigger="After reading both files.")["reconsideration_trigger_source"]=="MODEL_REPORTED"
    stopped=ario_planner._decision_context_record(decision_context("STOP",evidence_state="UNKNOWN"),"STOP",observation)
    assert stopped["status"]=="UNRESOLVED"
    assert stopped["native_action_scope"]=="NOT_AUTHORIZED"


def test_stop_remains_available_even_when_uncertainty_record_is_missing(tmp_path,monkeypatch,capsys):
    ledger=prepare(tmp_path)
    stopped=payload("ORDINARY","STOP",None)
    del stopped["deliberation"]["decision_context"]
    transport,_=reply(monkeypatch,stopped)
    assert invoke(tmp_path,ledger,"--execute")==1
    result=json.loads(capsys.readouterr().out)
    assert result["status"]=="STOPPED_BY_AGENT_OUTPUT"
    assert not result["execution_started"] and not ledger.exists()
    assert transport.call_count==1

def test_conflicting_historical_opinion_ids_are_explicitly_compared_not_collapsed():
    first,second="a"*64,"b"*64
    view={"opinions":[{"id":first},{"id":second}]}
    reported=decision_context("STOP",evidence_state="CONFLICTING",
        competing_opinion_ids=[first,second],
        conflict_summary="Two retained arguments make incompatible claims.",
        reconsideration_trigger="Reassess when independent current evidence is available.")
    result=ario_planner._decision_context_record(reported,"STOP",{"planning_context":[]},view)
    assert result["status"]=="VALIDATED_REPORTED"
    assert result["provisional"] is True
    assert result["competing_opinion_ids"]==[first,second]
    incomplete={**reported,"competing_opinion_ids":[first]}
    rejected=ario_planner._decision_context_record(incomplete,"STOP",{"planning_context":[]},view)
    assert rejected["diagnostic"]=="CONFLICT_NOT_COMPARATIVELY_GROUNDED"


def test_high_risk_target_without_two_source_review_pauses(tmp_path,monkeypatch,capsys):
    ledger=prepare(tmp_path)
    risky=decision_context("CONTINUE",target_reversibility="IRREVERSIBLE",
        target_impact="HIGH",reconsideration_trigger="Reassess after the missing test source is inspected.")
    transport,_=reply(monkeypatch,payload("ORDINARY",basis=None,decision=risky))
    assert invoke(tmp_path,ledger,"--execute")==1
    result=json.loads(capsys.readouterr().out)
    assert result["status"]=="PAUSED_FOR_REVIEW"
    assert result["choice"]["deliberation"]["decision_context"]["diagnostic"]=="PROPORTIONATE_REVIEW_REQUIRES_BOTH_SOURCES"
    assert not ledger.exists() and transport.call_count==1



def test_short_critique_references_resolve_to_original_ids_without_weakening_validation():
    first,second="a"*64,"b"*64
    view={"opinions":[{"id":first},{"id":second}],"candidates":[{"id":"c"*64}]}
    aliases=ario_planner._critique_aliases(view)
    assert aliases=={"C1":first,"C2":second}
    reported=decision_context("STOP",evidence_state="CONFLICTING",
        competing_opinion_ids=["C1","C2"],conflict_summary="Two arguments differ.",
        reconsideration_trigger="Reassess with new evidence.")
    obs={"planning_context":[]}
    valid=ario_planner._decision_context_record(reported,"STOP",obs,view)
    assert valid["status"]=="VALIDATED_REPORTED"
    assert valid["competing_opinion_ids"]==[first,second]
    for ids in (["C1","C3"],["C1",first],["C1","c"*64],["C1",None]):
        bad=ario_planner._decision_context_record({**reported,"competing_opinion_ids":ids},"STOP",obs,view)
        assert bad["diagnostic"]=="DECISION_CONTEXT_OPINION_REFS_INVALID"
    schema=ario_planner._deliberation_output_schema(obs,None,critique_aliases=aliases)
    for shape in schema["anyOf"]:
        branches=shape["properties"]["deliberation"]["properties"]["decision_context"]["anyOf"]
        ordinary=branches[0]["properties"]
        assert ordinary["competing_opinion_ids"]["maxItems"]==0
        assert ordinary["conflict_summary"]=={"type":"null"}
        for branch in branches[1:]:
            assert branch["properties"]["competing_opinion_ids"]["items"]["enum"]==["C1","C2"]
    resolved=ario_planner._resolve_critique_assessment([{"id":"C1"},{"id":first},{"id":"C9"}],aliases)
    assert resolved==[{"id":first},{"id":first},{"id":"C9"}]
    no_refs=ario_planner._deliberation_output_schema(obs,None)
    branches=no_refs["anyOf"][0]["properties"]["deliberation"]["properties"]["decision_context"]["anyOf"]
    assert len(branches)==2
    assert branches[0]["properties"]["competing_opinion_ids"]["maxItems"]==0
    assert branches[1]["properties"]["evidence_refs"]["minItems"]==2



def test_conflict_schema_rejects_observed_local_model_inconsistency():
    view={"opinions":[{"id":"a"*64},{"id":"b"*64}]}
    obs={"planning_context":[{"path":BASIS["path"],"content":BASIS["quote"]}]}
    aliases=ario_planner._critique_aliases(view)
    branches=ario_planner._deliberation_output_schema(obs,None,critique_aliases=aliases)["anyOf"][0]["properties"]["deliberation"]["properties"]["decision_context"]["anyOf"]
    ordinary,current,retained=[b["properties"] for b in branches]
    assert "CONFLICTING" not in ordinary["evidence_state"]["enum"]
    assert ordinary["competing_opinion_ids"]["maxItems"]==0
    assert ordinary["conflict_summary"]=={"type":"null"}
    assert ordinary["evidence_refs"]["minItems"]==1
    assert current["evidence_state"]["enum"]==retained["evidence_state"]["enum"]==["CONFLICTING"]
    assert current["evidence_refs"]["minItems"]==2
    assert retained["competing_opinion_ids"]["minItems"]==2
    assert current["conflict_summary"]["type"]==retained["conflict_summary"]["type"]=="string"
    bad=decision_context("CONTINUE",competing_opinion_ids=["C1","C2"],
        conflict_summary="Compared two reports.")
    assert ario_planner._decision_context_record(bad,"CONTINUE",obs,view)["diagnostic"]=="CONFLICT_FIELDS_WITHOUT_CONFLICTING_EVIDENCE"
    good=decision_context("CONTINUE",evidence_state="INCOMPLETE",
        reconsideration_trigger="Inspect the regression test.")
    assert ario_planner._decision_context_record(good,"CONTINUE",obs,view)["status"]=="VALIDATED_REPORTED"



def test_compact_model_real_read_only_workflow(tmp_path,monkeypatch,capsys):
    ledger=prepare(tmp_path)
    compact={"choice":"P1","question":"Which regression check covers the bounded source fixture?",
             "reason":"The actual source fixture provides a concrete regression review.",
             "evidence":["S01"]}
    transport,digest=reply(monkeypatch,compact,extra={"done":True,"done_reason":"stop"})
    assert invoke(tmp_path,ledger,"--model",ario_planner.COMPACT_REVIEW_MODEL,"--execute")==0
    result=json.loads(capsys.readouterr().out)
    choice=result["choice"]
    assert result["status"]=="COMPLETED" and result["execution_result"]["status"]=="COMPLETED"
    assert ledger.exists() and transport.call_count==1
    assert choice["response_sha256"]==digest
    assert choice["compact_model_response"]==compact
    dc=choice["deliberation"]["decision_context"]
    assert dc["provisional"] and dc["inaction_cost"]=="UNKNOWN"
    assert dc["target_risk_status"]=="NOT_REPORTED_COMPACT_PROFILE"
    assert dc["reconsideration_trigger_source"]=="NATIVE_READ_ONLY_REVIEW_BOUNDARY"
    assert dc["evidence_refs"][0]["quote"]==BASIS["quote"]
    sent=json.loads(transport.call_args.args[0].data)
    assert "decision_context" not in json.dumps(sent["format"])
    assert "planning_context" in json.loads(sent["messages"][1]["content"])
    assert "workspace_observation" not in json.loads(sent["messages"][1]["content"])


@pytest.mark.parametrize("choice,refs,reason,expected",[
    ("STOP",[],None,"STOPPED_BY_AGENT_OUTPUT"),
    ("P9",["S01"],"A sufficiently long reason for review.","INVALID_COMPACT_REVIEW_PAIR"),
    ("P1",["S99"],"A sufficiently long reason for review.","INVALID_COMPACT_EVIDENCE_REFS"),
    ("P1",[],"A sufficiently long reason for review.","INVALID_COMPACT_EVIDENCE_REFS"),
    ("P1",["S01","S01"],"A sufficiently long reason for review.","INVALID_COMPACT_EVIDENCE_REFS"),
])
def test_compact_stop_and_invalid_refs_never_execute(tmp_path,monkeypatch,capsys,choice,refs,reason,expected):
    ledger=prepare(tmp_path)
    response={"choice":choice,"question":None if choice=="STOP" else "Which regression check covers this fixture?",
              "reason":reason,"evidence":refs}
    transport,_=reply(monkeypatch,response)
    assert invoke(tmp_path,ledger,"--model",ario_planner.COMPACT_REVIEW_MODEL,"--execute")==1
    result=json.loads(capsys.readouterr().out)
    assert expected in (result["status"],result["choice"]["reason"])
    assert not ledger.exists() and transport.call_count==1



def test_compact_cross_pair_evidence_does_not_authorize(tmp_path,monkeypatch,capsys):
    ledger=prepare(tmp_path)
    for name in ("ario_workflow.py","tests/test_workflow_runtime.py"):
        (tmp_path/"implementation"/name).write_text("# distinct workflow fixture\n",encoding="utf-8")
    obs=ario_planner.build_observation(tmp_path)
    pairs,catalog=ario_planner._compact_review_context(obs,"review the planner")
    other=next(i for i,row in catalog.items() if row["path"] in pairs["P2"])
    response={"choice":"P1","question":"Which regression check covers the bounded source fixture?",
              "reason":"The actual source fixture provides a concrete regression review.","evidence":[other]}
    transport,_=reply(monkeypatch,response)
    assert invoke(tmp_path,ledger,"--model",ario_planner.COMPACT_REVIEW_MODEL,"--execute")==1
    result=json.loads(capsys.readouterr().out)
    assert result["choice"]["reason"]=="COMPACT_EVIDENCE_OUTSIDE_SELECTED_PAIR"
    assert not ledger.exists() and transport.call_count==1
