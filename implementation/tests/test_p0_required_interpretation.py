import json
import pytest
import ario_planner as pl
from research import ario_mci_cycle as cycle
from test_scoped_critique_audit import bound
from test_critique_handoff import record
from test_planner_result_revision import responses
from test_p0_compact_review import _alternate_compact,_with_interpretation

def test_explicit_p0_requires_interpretation_and_keeps_stop(bound,monkeypatch):
    exp,key,diff,ledger,_=bound;rid=record(exp,key,diff);root,folder=exp.root,exp.directory;before=ledger.read_bytes();exp.close()
    try:
        args=dict(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=folder,p0_critique_record=rid,p0_compact_review=True)
        previous={'choice': 'P1', 'evidence': ['S01', 'S02'], 'question': 'Which missing regression checks the bounded planner fixture?', 'reason': 'The bounded planner fixture is present in both source and test excerpts, and the review focuses on identifying any missing regression checks.'}
        t=responses(monkeypatch,previous);r=cycle.run_step(**args)
        assert r['choice']['reason']=='P0_INTERPRETATION_REQUIRED_FOR_CONTINUE'
        assert r['choice']['compact_model_response']==previous
        assert r['choice']['p0_interpretation_gate']=='REQUIRED_REPORT_MISSING'
        assert not r['execution_started'] and ledger.read_bytes()==before and t.call_count==1
        wire=json.loads(t.call_args.args[0].data);fields={'p0_experience_ref','p0_native_kind','p0_historical_kind'}
        for shape in wire['format']['anyOf']:
            required=set(shape['required'])
            if shape['properties']['choice']['enum']==['STOP']:assert not (fields & required)
            else:assert fields<=required
        raw=_alternate_compact(root)
        correct=_with_interpretation(root,folder,ledger,rid,raw)
        only_ref={**raw,'p0_experience_ref':correct['p0_experience_ref']}
        t=responses(monkeypatch,only_ref);r=cycle.run_step(**args)
        assert r['choice']['reason']=='P0_INTERPRETATION_REQUIRED_FOR_CONTINUE' and not r['execution_started']
        assert ledger.read_bytes()==before
        stop={'choice':'STOP','question':None,'reason':'I disagree that historical evidence warrants another review.','evidence':[]}
        t=responses(monkeypatch,stop);r=cycle.run_step(**args)
        assert r['choice']['p0_interpretation_gate']=='STOP_ALLOWED' and r['choice']['compact_model_response']==stop
        assert r['choice']['p0_model_identity_binding']['status']=='NOT_REPORTED' and not r['execution_started']
        assert ledger.read_bytes()==before
        t=responses(monkeypatch,correct);r=cycle.run_step(**args)
        assert r['status']=='COMPLETED' and r['execution_started'] and t.call_count==1
        assert r['choice']['p0_interpretation_gate']=='MATCHED_REPORTED_FIELDS_NOT_CAUSAL_USE'
        assert r['choice']['compact_model_response']==correct
        assert r['choice']['p0_model_failure_binding']['model_use']=='UNKNOWN'
        assert ledger.read_bytes().startswith(before) and ledger.read_bytes()!=before
    finally:exp.lock.mkdir()

def test_non_p0_compact_ordinary_unchanged(bound,monkeypatch):
    exp,key,diff,ledger,_=bound;root,folder=exp.root,exp.directory;exp.close()
    try:
        data=_alternate_compact(root);t=responses(monkeypatch,data)
        r=cycle.run_step(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=folder,model=pl.COMPACT_REVIEW_MODEL)
        assert r['status']=='COMPLETED' and r['execution_started'] and t.call_count==1
        assert 'p0_interpretation_gate' not in r['choice']
        for shape in json.loads(t.call_args.args[0].data)['format']['anyOf']:
            assert 'p0_experience_ref' not in shape['properties']
    finally:exp.lock.mkdir()
