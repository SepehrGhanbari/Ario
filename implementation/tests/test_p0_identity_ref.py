import copy,json
import pytest
import ario_planner as pl
from research import ario_mci_cycle as cycle
from test_scoped_critique_audit import bound
from test_critique_handoff import record
from test_planner_result_revision import responses
from test_p0_compact_review import _alternate_compact

def test_request_local_identity_and_response_gate(bound,monkeypatch):
    exp,key,diff,ledger,_=bound;rid=record(exp,key,diff);root,folder=exp.root,exp.directory;before=ledger.read_bytes();exp.close()
    try:
        args=dict(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=folder,p0_critique_record=rid,p0_compact_review=True)
        t=responses(monkeypatch,{'choice':'STOP','question':None,'reason':None,'evidence':[]})
        result=cycle.run_step(**args)
        wire=json.loads(json.loads(t.call_args.args[0].data)['messages'][1]['content'])
        target=wire['p0_retained_critique_audit']['experience_ref'];full=pl._p0_expand_shared(wire)
        assert target==wire['p0_native_review']['feedback_discrepancies'][0]['experience_ref']
        assert result['choice']['p0_model_identity_binding']['status']=='NOT_REPORTED'
        bound_result=pl._p0_resolve_audit_ref(target,wire,full)
        assert bound_result['outcome_id']==key and bound_result['record_sha256']==rid
        assert bound_result['decision_id']==full['p0_retained_critique_audit']['decision_id']
        assert bound_result['authority']=='NONE' and bound_result['model_use']=='UNKNOWN'
        for wrong in ('E99',True,None,full['p0_retained_critique_audit']['outcome_id']):
            with pytest.raises(ValueError):pl._p0_resolve_audit_ref(wrong,wire,full)
        changed=copy.deepcopy(wire);changed['p0_retained_critique_audit']['authority']='EXECUTE'
        with pytest.raises(ValueError):pl._p0_resolve_audit_ref(target,changed,full)
        data=_alternate_compact(root);data['p0_experience_ref']='E99'
        t=responses(monkeypatch,data);result=cycle.run_step(**args)
        assert result['choice']['reason']=='P0_MODEL_IDENTITY_REFERENCE_MISMATCH'
        assert not result['execution_started'] and ledger.read_bytes()==before and t.call_count==1
        t=responses(monkeypatch,{'choice':'STOP','question':None,'reason':None,'evidence':[],'p0_experience_ref':target})
        result=cycle.run_step(**args)
        assert result['choice']['p0_model_identity_binding']==bound_result
        assert ledger.read_bytes()==before and not result['execution_started']
    finally:exp.lock.mkdir()
