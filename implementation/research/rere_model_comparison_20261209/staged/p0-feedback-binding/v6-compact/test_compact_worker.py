import json
import pytest
from test_scoped_critique_audit import bound
from test_critique_handoff import record
from test_p0_compact_review import _alternate_compact
from test_operational_p0_worker import controller,args
from test_planner_result_revision import responses

def test_worker_compact_selector(bound,monkeypatch,capsys):
 exp,key,diff,ledger,_=bound;rid=record(exp,key,diff);argv=args(exp);before=ledger.read_bytes();c=controller();exp.close()
 try:
  t=responses(monkeypatch,{'choice':'STOP','question':None,'reason':None,'evidence':[]})
  assert c.mci_worker(argv+['--p0-compact-review','--p0-critique-record',rid])==1
  result=json.loads(capsys.readouterr().out.strip().splitlines()[-1])
  wire=json.loads(t.call_args.args[0].data)
  payload=json.loads(wire['messages'][1]['content'])
  assert result['choice']['p0_compact_review_scope']=='EXPLICIT_ORDINARY_READ_ONLY_ONLY'
  assert payload['p0_retained_critique_audit']['record_sha256']==rid
  assert len(t.call_args.args[0].data)<=16384 and not result['execution_started'] and ledger.read_bytes()==before
  for invalid in (['--p0-compact-review'],['--p0-compact-review','--p0-critique-record',rid,'--retained-unresolved-review','{}']):
   with pytest.raises(SystemExit):c.mci_worker(argv+invalid)
  assert t.call_count==1
 finally:exp.lock.mkdir()
