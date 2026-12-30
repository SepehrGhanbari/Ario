import importlib.util,json,sys
from pathlib import Path
import pytest
from test_scoped_critique_audit import bound, expected_response, dumps
from test_planner_result_revision import responses
from test_planner_deliberation import payload
from core.planner_experience import Experience
from core.memory_consolidation import ConsolidationEngine
from core.source_monitoring import SourceMonitoringGuard
from research import ario_p0_native_review_slice as p
from research import ario_mci_cycle as cycle
from local_live_memory.ario_live_v09_1 import PlannerMemory
HERE=Path(__file__).resolve().parent
def controller():
    spec=importlib.util.spec_from_file_location('p0_operational_controller',HERE/'ario_live_candidate_recall_v5.py')
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    return mod
def args(exp):
    return ['--workspace',str(exp.root),'--ledger',str(exp.ledger),'--experience-dir',str(exp.directory),
            '--goal','Review the planner','--model','ario-7b-gpu22:latest','--ollama-url','http://127.0.0.1:11434']
def test_worker_report_only_then_exact_nomination(bound,monkeypatch,capsys,tmp_path):
    exp,key,diff,ledger,f=bound; argv=args(exp); before=ledger.read_bytes()
    prior={**p._critique_projection(diff['native_projection']),'test_execution':'PASS','repair_verified':'UNKNOWN'}
    answer=expected_response(diff,prior)
    answer['final']['test_execution']='PASS';answer['prior_assessment']['test_execution']='UNRESOLVED'
    path=tmp_path/'report.json';path.write_text(json.dumps({'outcome_id':key,'prior_raw':dumps(prior),'response_raw':dumps(answer),'prior_origin':'SYNTHETIC_COUNTERFACTUAL_NOT_MODEL_OUTPUT'}),encoding='utf-8')
    c=controller()
    exp.close()
    try:
        transport=responses(monkeypatch,payload('ORDINARY','STOP',None))
        assert c.mci_worker(argv+['--p0-critique-report',str(path)])==0
        first=json.loads(capsys.readouterr().out.strip().splitlines()[-1])
        assert first['status']=='P0_CRITIQUE_RECORDED_ONLY' and first['execution_started'] is False
        assert first['memory_admission']=='NOT_AUTHORIZED' and transport.call_count==0
        rid=first['record_sha256']
        assert c.mci_worker(argv+['--p0-critique-report',str(path)])==0
        assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])['record_sha256']==rid
        reader=PlannerMemory(exp.directory,ledger,ConsolidationEngine,SourceMonitoringGuard)
        reader.refresh()
        rec=reader.records[rid];s=rec['planner_experience']
        assert rec['status']=='RECORDED' and s['kind']=='CHOICE'
        assert s['native_ledger_binding']=='NO_EXECUTION_CLAIM' and s['execution_observed'] is False
        assert 'prior_raw' not in json.dumps(rec) and 'response_raw' not in json.dumps(rec)
        assert c.mci_worker(argv+['--p0-critique-record',rid])==1
        result=json.loads(capsys.readouterr().out.strip().splitlines()[-1])
        assert result['execution_started'] is False and transport.call_count==1
        wire=json.loads(json.loads(transport.call_args.args[0].data)['messages'][1]['content'])
        a=wire['p0_retained_critique_audit']
        assert a['record_sha256']==rid and a['receipt_sha256']==first['receipt_sha256']
        assert a['field_audit']['test_execution']['final_status']=='UNSUPPORTED_EVENT_ASSERTION'
        assert a['authority']=='NONE' and a['memory_admission']=='NOT_AUTHORIZED'
        assert ledger.read_bytes()==before
    finally:exp.lock.mkdir()
def test_worker_invalid_nomination_no_inference(bound,monkeypatch,capsys):
    exp,key,diff,ledger,f=bound;argv=args(exp);before=ledger.read_bytes();c=controller()
    exp.close()
    try:
        transport=responses(monkeypatch,payload('ORDINARY','STOP',None))
        with pytest.raises(ValueError):c.mci_worker(argv+['--p0-critique-record','not-a-hash'])
        with pytest.raises((OSError,ValueError)):c.mci_worker(argv+['--p0-critique-record','0'*64])
        assert transport.call_count==0 and ledger.read_bytes()==before
    finally:exp.lock.mkdir()
def test_worker_no_nomination_preserves_route(bound,monkeypatch,capsys):
    exp,key,diff,ledger,f=bound;argv=args(exp);c=controller();exp.close()
    try:
        transport=responses(monkeypatch,payload('ORDINARY','STOP',None))
        assert c.mci_worker(argv)==1
        wire=json.loads(json.loads(transport.call_args.args[0].data)['messages'][1]['content'])
        assert 'p0_retained_critique_audit' not in wire and transport.call_count==1
    finally:exp.lock.mkdir()
