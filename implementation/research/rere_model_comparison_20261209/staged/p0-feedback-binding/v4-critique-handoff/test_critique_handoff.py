import copy,json
import pytest
import ario_planner as planner
from core.planner_experience import Experience,canonical,digest
from research import ario_mci_cycle as cycle
from research import ario_p0_native_review_slice as p
from test_scoped_critique_audit import bound, expected_response, dumps
from test_planner_result_revision import responses, ALT
from test_planner_deliberation import payload

ORIGIN='SYNTHETIC_COUNTERFACTUAL_NOT_MODEL_OUTPUT'
def record(exp,key,diff,*,bad=True):
    prior={**p._critique_projection(diff['native_projection']),'test_execution':'PASS','repair_verified':'UNKNOWN'}
    ans=expected_response(diff,prior)
    if bad:
        ans['final']['test_execution']='PASS'
        ans['prior_assessment']['test_execution']='UNRESOLVED'
    return exp.retain_p0_critique(key,dumps(prior),dumps(ans),prior_origin=ORIGIN)

def test_retention_and_restart_wire(bound,monkeypatch):
    exp,key,diff,ledger,f=bound; before=ledger.read_bytes()
    ctx=copy.deepcopy(exp.context);gate=exp.gate_preview();relevant=copy.deepcopy(exp.relevant)
    rid=record(exp,key,diff)
    assert record(exp,key,diff)==rid
    assert exp.context==ctx and exp.relevant==relevant and exp.gate_preview()==gate
    row=next(x for x in exp.rows if x['sha256']==rid)['payload']
    assert row['kind']=='CHOICE' and row['status']=='P0_CRITIQUE_RECORDED_ONLY'
    assert not row['failure'] and row['paths']==[] and row['prior']==key
    assert exp.rebind_p0_critique(rid)['receipt']['record']['memory_admission']=='NOT_AUTHORIZED'
    root, directory=exp.root, exp.directory
    exp.close()
    try:
        transport=responses(monkeypatch,payload('ORDINARY','STOP',None))
        result=cycle.run_step(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=directory,p0_critique_record=rid)
        assert not result['execution_started']
        assert transport.call_count==1
        wire=json.loads(json.loads(transport.call_args.args[0].data)['messages'][1]['content'])
        a=wire['p0_retained_critique_audit']
        assert a['record_sha256']==rid and a['outcome_id']==key
        assert a['field_audit']['test_execution']['final_status']=='UNSUPPORTED_EVENT_ASSERTION'
        assert a['claim_truth']=='UNKNOWN' and a['memory_admission']=='NOT_AUTHORIZED' and a['authority']=='NONE'
        assert 'prior_raw' not in a and 'response_raw' not in a
        assert result['choice']['p0_critique_context_status']=='INCLUDED_IN_REQUEST_NOT_PROVEN_USED'
        assert ledger.read_bytes()==before
        reopened=Experience(directory,root,ledger,'Review the planner')
        try:
            assert reopened.rebind_p0_critique(rid)['record_sha256']==rid
            assert reopened.relevant==relevant and reopened.context==ctx and reopened.gate_preview()==gate
        finally:reopened.close()
    finally:exp.lock.mkdir()

def test_valid_report_does_not_promote_and_rejects_forged_receipt(bound):
    exp,key,diff,ledger,f=bound; rid=record(exp,key,diff,bad=False)
    handoff=exp.rebind_p0_critique(rid); body=p.validate_review(p.build_review(exp),exp.context)
    v=p.critique_handoff_view(body,handoff)
    assert v['status']=='SCOPED_COMPARISON_MATCH' and v['memory_admission']=='NOT_AUTHORIZED'
    altered=copy.deepcopy(handoff); altered['receipt']['record']['authority']='EXECUTE'
    altered['receipt']['sha256']=digest(canonical(altered['receipt']['record']))
    with pytest.raises(ValueError):p.critique_handoff_view(body,altered)
    with pytest.raises(ValueError):exp.rebind_p0_critique(key)
    with pytest.raises(ValueError):p.critique_handoff_view(body,{**handoff,'outcome_id':'0'*64})

def test_stale_record_refused_before_transport(bound,monkeypatch):
    exp,key,diff,ledger,f=bound; rid=record(exp,key,diff); before=ledger.read_bytes()
    root,directory=exp.root,exp.directory
    (directory/(rid+'.experience.json')).unlink()
    exp.close()
    try:
        transport=responses(monkeypatch,payload('ORDINARY','STOP',None))
        with pytest.raises((OSError,ValueError)):
            cycle.run_step(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=directory,p0_critique_record=rid)
        assert transport.call_count==0 and ledger.read_bytes()==before
    finally:exp.lock.mkdir()

def test_changed_record_after_response_stops_before_execution(bound,monkeypatch):
    exp,key,diff,ledger,f=bound; rid=record(exp,key,diff); before=ledger.read_bytes()
    root,directory=exp.root,exp.directory
    exp.close()
    try:
        data=payload('ORDINARY',basis=None);data['recommendation']=ALT
        transport=responses(monkeypatch,data)
        real=planner.request_plan
        def change(*args,**kwargs):
            w=real(*args,**kwargs)
            (directory/(rid+'.experience.json')).unlink()
            return w
        monkeypatch.setattr(planner,'request_plan',change)
        result=cycle.run_step(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=directory,p0_critique_record=rid)
        assert transport.call_count==1
        assert result['status']=='P0_CRITIQUE_CHANGED_DURING_PLANNING'
        assert not result['execution_started'] and ledger.read_bytes()==before
    finally:exp.lock.mkdir()

def test_no_nomination_preserves_ordinary_wire(bound,monkeypatch):
    exp,key,diff,ledger,f=bound; rid=record(exp,key,diff)
    root,directory=exp.root,exp.directory
    exp.close()
    try:
        transport=responses(monkeypatch,payload('ORDINARY','STOP',None))
        result=cycle.run_step(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=directory)
        wire=json.loads(json.loads(transport.call_args.args[0].data)['messages'][1]['content'])
        assert 'p0_retained_critique_audit' not in wire
        assert 'p0_retained_critique_audit' not in result['choice']
    finally:exp.lock.mkdir()
