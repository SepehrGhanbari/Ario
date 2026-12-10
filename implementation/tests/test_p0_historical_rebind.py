import json,copy
import pytest
from core.planner_experience import Experience
from research import ario_p0_native_review_slice as p
from research import ario_mci_cycle as cycle
from test_scoped_critique_audit import bound
from test_critique_handoff import record
from test_planner_result_revision import responses, ALT
from test_planner_deliberation import payload

def test_historical_rebind_after_two_new_outcomes(bound,monkeypatch):
    exp,key,diff,ledger,_=bound
    rid=record(exp,key,diff); original=exp.rebind_p0_critique(rid)
    root,folder=exp.root,exp.directory; old=ledger.read_bytes();exp.close()
    try:
        data=payload('ORDINARY',basis=None);data['recommendation']=ALT
        t=responses(monkeypatch,data,data)
        args=dict(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=folder)
        results=[cycle.run_step(**args) for _ in range(2)]
        assert all(x['status']=='COMPLETED' for x in results)
        assert ledger.read_bytes().startswith(old) and t.call_count==2
        before=ledger.read_bytes()
        e=Experience(folder,root,ledger,'Review the planner')
        try:
            normal=copy.deepcopy(e.context);gate=e.gate_preview()
            default=p.validate_review(p.build_review(e),normal)
            assert key not in [x['outcome_id'] for x in default['advice']]
            assert e.rebind_p0_critique(rid)==original and e.context==normal
            e.select_nominated_p0_context(original)
            assert e.context[0]==normal[0] and len(e.context)<=4
            nominated=p.validate_review(p.build_review(e),e.context)
            assert [x['outcome_id'] for x in nominated['advice']][1]==key
            assert p.critique_handoff_view(nominated,original)['receipt_sha256']==original['receipt']['sha256']
            assert [x['blocking_count'] for x in e.gate_preview()]==[x['blocking_count'] for x in gate]
        finally:e.close()
        t=responses(monkeypatch,payload('ORDINARY','STOP',None))
        result=cycle.run_step(**args,p0_critique_record=rid)
        wire=json.loads(json.loads(t.call_args.args[0].data)['messages'][1]['content'])
        assert wire['p0_retained_critique_audit']['record_sha256']==rid and t.call_count==1
        assert wire['p0_retained_critique_audit']['authority']=='NONE'
        assert not result['execution_started'] and ledger.read_bytes()==before
        e=Experience(folder,root,ledger,'Review the planner')
        try:assert e.context==normal and e.rebind_p0_critique(rid)==original
        finally:e.close()
    finally:exp.lock.mkdir()

def test_historical_source_tamper_rejected(bound):
    exp,key,diff,ledger,f=bound;rid=record(exp,key,diff)
    raw=f.read_bytes();f.write_bytes(raw+b'x')
    try:
        with pytest.raises((OSError,ValueError)):exp.rebind_p0_critique(rid)
    finally:f.write_bytes(raw)
