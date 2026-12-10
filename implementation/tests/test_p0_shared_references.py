import copy,json
import pytest
import ario_planner as pl
from research import ario_mci_cycle as cycle
from test_scoped_critique_audit import bound
from test_critique_handoff import record
from test_planner_result_revision import responses

def test_shared_references_exact_and_fail_closed(bound,monkeypatch):
    exp,key,diff,ledger,_=bound;rid=record(exp,key,diff);root,folder=exp.root,exp.directory;before=ledger.read_bytes();exp.close()
    try:
        t=responses(monkeypatch,{'choice':'STOP','question':None,'reason':None,'evidence':[]})
        result=cycle.run_step(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=folder,p0_critique_record=rid,p0_compact_review=True)
        raw=t.call_args.args[0].data;outer=json.loads(raw);wire=json.loads(outer['messages'][1]['content'])
        full=pl._p0_expand_shared(wire)
        assert pl._p0_pack_shared(full)==wire
        assert full['p0_retained_critique_audit']['record_sha256']==rid
        assert full['p0_retained_critique_audit']['outcome_id']==key
        assert full['p0_retained_critique_audit']['authority']=='NONE'
        assert full['p0_retained_critique_audit']['memory_admission']=='NOT_AUTHORIZED'
        assert result['choice']['p0_compact_evidence_status']=='LOSSLESS_SHARED_REFERENCES_ROUNDTRIP_VERIFIED'
        assert all('outcome_id' not in a and 'experience_ref' in a for a in wire['p0_native_review']['advice'])
        assert len(raw)<=16384 and ledger.read_bytes()==before and not result['execution_started']
        for invalid in (True,-1,99,'0','E99'):
            bad=copy.deepcopy(wire);bad['p0_native_review']['advice'][0]['experience_ref']=invalid
            with pytest.raises(ValueError):pl._p0_expand_shared(bad)
        bad=copy.deepcopy(wire);bad['p0_native_review']['advice'][0]['source_report_sha256']='0'*64
        with pytest.raises(ValueError):pl._p0_expand_shared(bad)
        bad=copy.deepcopy(wire);bad['p0_retained_critique_audit']['outcome_id']=key
        with pytest.raises(ValueError):pl._p0_expand_shared(bad)
        bad=copy.deepcopy(full);bad['p0_native_review']['advice'][0]['status']='COMPLETED'
        with pytest.raises(ValueError):pl._p0_pack_shared(bad)
        bad=copy.deepcopy(full);bad['retained_experience'].append(copy.deepcopy(bad['retained_experience'][0]))
        with pytest.raises(ValueError):pl._p0_pack_shared(bad)
    finally:exp.lock.mkdir()
