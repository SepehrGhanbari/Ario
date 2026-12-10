import json,copy
import ario_planner as pl
from research import ario_mci_cycle as cycle,ario_p0_native_review_slice as p0
from test_scoped_critique_audit import bound
from test_critique_handoff import record
from test_planner_result_revision import responses
from test_p0_compact_review import _alternate_compact,_with_interpretation

def test_three_roles_and_symmetric_domain(bound,monkeypatch):
    exp,key,diff,ledger,_=bound;rid=record(exp,key,diff);root,folder=exp.root,exp.directory;before=ledger.read_bytes();exp.close()
    try:
        args=dict(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=folder,p0_critique_record=rid,p0_compact_review=True)
        raw={'choice': 'P1', 'evidence': ['S01', 'S02'], 'p0_experience_ref': 'E1', 'p0_historical_kind': 'RECORDED_COMPARISON_NOT_TRUTH', 'p0_native_kind': 'RECORDED_COMPARISON_NOT_TRUTH', 'question': 'What is the primary issue identified in the `ario_workflow.py` file during the `ario_workflow` task in the given JSON data?', 'reason': 'The JSON data indicates that the `ario_workflow.py` file failed during the `ario_workflow` task, which suggests there might be an issue or error in this file that needs to be addressed.'}
        # The actual previous output's ref matches this single-target fixture.
        t=responses(monkeypatch,raw);r=cycle.run_step(**args)
        assert r['choice']['reason']=='P0_MODEL_FAILURE_CATEGORY_MISMATCH'
        assert r['choice']['compact_model_response']==raw and not r['execution_started'] and ledger.read_bytes()==before
        wire=json.loads(t.call_args.args[0].data)
        guide=wire['messages'][0]['content']
        assert 'step_status=execution state' in guide and 'read_failure_kind=read error category' in guide and 'audit status/claim_truth=epistemic assessment' in guide
        assert 'Read failure alone proves no source defect' in guide
        domain={'type':'string','enum':list(p0._FAILURE_KINDS)}
        assert len(domain['enum'])==2
        for shape in wire['format']['anyOf']:
            assert shape['properties']['p0_native_kind']==shape['properties']['p0_historical_kind']==domain
        correct=_with_interpretation(root,folder,ledger,rid,_alternate_compact(root))
        # In-domain swaps still fail independently; no answer supplied by schema.
        swap={**correct,'p0_native_kind':correct['p0_historical_kind'],'p0_historical_kind':correct['p0_native_kind']}
        for value in ('FAILED','RECORDED_COMPARISON_NOT_TRUTH','UNKNOWN'):
            bad={**correct,'p0_native_kind':value};t=responses(monkeypatch,bad);r=cycle.run_step(**args)
            assert r['choice']['reason']=='P0_MODEL_FAILURE_CATEGORY_MISMATCH' and r['choice']['compact_model_response']==bad
            assert not r['execution_started'] and ledger.read_bytes()==before
        t=responses(monkeypatch,swap);r=cycle.run_step(**args)
        assert r['choice']['reason']=='P0_MODEL_FAILURE_CATEGORY_MISMATCH' and not r['execution_started'] and ledger.read_bytes()==before
        stop={'choice':'STOP','question':None,'reason':'I cannot infer a source defect from the recorded read failure.','evidence':[]}
        t=responses(monkeypatch,stop);r=cycle.run_step(**args)
        assert r['choice']['p0_interpretation_gate']=='STOP_ALLOWED' and r['choice']['compact_model_response']==stop and not r['execution_started']
        t=responses(monkeypatch,correct);r=cycle.run_step(**args)
        assert r['status']=='COMPLETED' and r['execution_started'] and r['choice']['compact_model_response']==correct
        assert r['choice']['p0_model_failure_binding']['claim_truth']=='UNKNOWN'
        assert r['choice']['p0_model_failure_binding']['model_use']=='UNKNOWN'
    finally:exp.lock.mkdir()
