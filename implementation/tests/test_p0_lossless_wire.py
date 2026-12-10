import json
import pytest
import ario_planner as pl
from research import ario_mci_cycle as cycle
from test_scoped_critique_audit import bound
from test_critique_handoff import record
from test_planner_result_revision import responses

def test_compact_lossless_serialization(bound,monkeypatch):
    exp,key,diff,ledger,_=bound;rid=record(exp,key,diff);root,folder=exp.root,exp.directory;exp.close()
    try:
        t=responses(monkeypatch,{'choice':'STOP','question':None,'reason':None,'evidence':[]})
        result=cycle.run_step(goal='Review the planner',workspace=root,ledger=ledger,experience_dir=folder,p0_critique_record=rid,p0_compact_review=True)
        raw=t.call_args.args[0].data
        compact=json.loads(raw)
        user=json.loads(compact['messages'][1]['content'])
        baseline=json.loads(raw)
        baseline['messages'][1]['content']=json.dumps(user,ensure_ascii=False)
        old=json.dumps(baseline).encode('utf-8')
        assert json.loads(old)['format']==compact['format']
        assert json.loads(old)['messages'][0]==compact['messages'][0]
        assert json.loads(json.loads(old)['messages'][1]['content'])==user
        assert raw==json.dumps(compact,separators=(',',':')).encode('utf-8')
        assert compact['messages'][1]['content']==json.dumps(user,ensure_ascii=False,separators=(',',':'))
        assert len(raw)<len(old) and len(raw)<=16384
        assert result['choice']['p0_compact_request_bytes']==len(raw)
        assert not result['execution_started'] and t.call_count==1
    finally:exp.lock.mkdir()
