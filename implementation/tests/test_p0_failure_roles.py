import copy,json
import pytest
import ario_planner as pl
from research import ario_mci_cycle as cycle
from test_scoped_critique_audit import bound
from test_critique_handoff import record
from test_planner_result_revision import responses
from test_p0_compact_review import _alternate_compact

def test_projection_roles_and_raw_failure_gate(bound,monkeypatch):
    exp,key,diff,ledger,_=bound;rid=record(exp,key,diff);root,folder=exp.root,exp.directory;before=ledger.read_bytes();exp.close()
    try:
        args=dict(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=folder,p0_critique_record=rid,p0_compact_review=True)
        stop={'choice':'STOP','question':None,'reason':None,'evidence':[]}
        t=responses(monkeypatch,stop);r=cycle.run_step(**args)
        wire=json.loads(json.loads(t.call_args.args[0].data)['messages'][1]['content']);full=pl._p0_expand_shared(wire)
        target=wire['p0_retained_critique_audit']['experience_ref']
        d=next(x for x in wire['p0_native_review']['feedback_discrepancies'] if x['experience_ref']==target)
        for role in ('native_projection','historical_report'):
            assert 'read_failure_kind' in d[role] and 'failure_kind' not in d[role]
            assert all('step_status' in x and 'status' not in x for x in d[role]['observations'])
        assert pl._p0_pack_shared(full)==wire
        assert r['choice']['p0_model_failure_binding']['status']=='NOT_REPORTED'
        correct={'p0_native_kind':d['native_projection']['read_failure_kind'],'p0_historical_kind':d['historical_report']['read_failure_kind']}
        assert pl._p0_validate_failure_report(correct,target,wire,full)['status']=='MATCHED_RECORDED_CATEGORIES'
        bad=copy.deepcopy(wire);bad['p0_native_review']['feedback_discrepancies'][0]['native_projection']['failure_kind']='FAILED'
        with pytest.raises(ValueError):pl._p0_expand_shared(bad)
        cases=[{'p0_native_kind':'FAILED','p0_historical_kind':'FAILED','p0_experience_ref':target},
               {**correct,'p0_native_kind':correct['p0_historical_kind'],'p0_historical_kind':correct['p0_native_kind'],'p0_experience_ref':target},
               {'p0_native_kind':correct['p0_native_kind'],'p0_experience_ref':target},correct]
        for fields in cases:
            data={**_alternate_compact(root),**fields};t=responses(monkeypatch,data);r=cycle.run_step(**args)
            assert r['choice']['reason']=='P0_MODEL_FAILURE_CATEGORY_MISMATCH'
            assert r['choice']['compact_model_response']==data
            assert not r['execution_started'] and ledger.read_bytes()==before and t.call_count==1
        data={**stop,**correct,'p0_experience_ref':target};t=responses(monkeypatch,data);r=cycle.run_step(**args)
        assert r['choice']['p0_model_failure_binding']['status']=='MATCHED_RECORDED_CATEGORIES'
        assert r['choice']['compact_model_response']==data and not r['execution_started'] and ledger.read_bytes()==before
    finally:exp.lock.mkdir()
