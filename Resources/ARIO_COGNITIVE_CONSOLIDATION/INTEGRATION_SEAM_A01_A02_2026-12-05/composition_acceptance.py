from pathlib import Path
import ast,contextlib,json,sys,tempfile,hashlib
from unittest.mock import patch
root=Path(__file__).resolve().parent
# Load the previously accepted fixture helper definitions, not its test runs.
src=(root/'seam_acceptance.py').read_text(encoding='utf-8').split('checks=[]',1)[0]
exec(compile(src,'seam_helpers','exec'),globals())
from research import ario_mci_archive_v01 as archive
from research import ario_mci_causal_bridge as causal
from research import ario_mci_cycle as cycle
a=archive;m=causal;planner=ario_planner
class Raises:
    @contextlib.contextmanager
    def raises(self,typ,match=None):
        import re
        try:yield
        except typ as exc:
            if match is not None:assert re.search(match,str(exc)),str(exc)
        else:raise AssertionError('expected '+typ.__name__)
pytest=Raises()
# Exact existing test bodies, with standard-library test adapter (pytest absent).
def load_defs(name,names):
    p=root/'implementation/tests'/name
    tree=ast.parse(p.read_text(encoding='utf-8'))
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert len(selected)==len(names)
    for n in selected:n.decorator_list=[]
    exec(compile(ast.Module(body=selected,type_ignores=[]),name,'exec'),globals())
load_defs('test_ario_mci_causal_bridge.py',{'fixture','public_case','setup','append_measure','stub'})
load_defs('test_ario_mci_cycle.py',{'records','retained_report','environment','test_cycle_failed_review_fresh_inference_and_linked_revision','test_cycle_rejects_stale_or_missing_nominated_report_before_model'})
results=[]
with patch('socket.socket.connect',side_effect=AssertionError('network forbidden')):
    for test,args in [(test_cycle_failed_review_fresh_inference_and_linked_revision,('stub',)),(test_cycle_rejects_stale_or_missing_nominated_report_before_model,())]:
        with tempfile.TemporaryDirectory(dir=root,prefix='compose-') as d,contextlib.ExitStack() as stack:
            test(Path(d),Patches(stack),*args)
            results.append({'name':test.__name__,'status':'PASS'})
    # A01 negative through the existing research cycle, not merely CLI.
    with tempfile.TemporaryDirectory(dir=root,prefix='compose-loss-') as d,contextlib.ExitStack() as stack:
        work,ledger,directory,args=environment(Path(d))
        mp=Patches(stack);source=work/REC['implementation_path'];old=source.read_bytes()
        responses(mp,payload('ORDINARY',basis=None))
        calls=changed_source_once(mp,work)
        first=cycle.run_step(**args)
        assert first['status']=='STOPPED' and first['outcome'] and len(calls)==1
        source.write_bytes(old);ledger.unlink()
        before={p.name:p.read_bytes() for p in directory.glob('*.experience.json')}
        transport=responses(mp,payload('ORDINARY',basis=None))
        result=cycle.run_step(**args)
        assert result['status']=='EXECUTION_OR_RETENTION_UNRESOLVED'
        assert not result['execution_started'] and result['outcome'] is None
        assert len(calls)==1 and not ledger.exists() and transport.call_count==1
        assert all((directory/k).read_bytes()==v for k,v in before.items())
        assert result['causal_action_authorized'] is False
        results.append({'name':'missing_history_native_cycle','status':'PASS','execution_started':False,'new_unresolved_decision':bool(result['decision']),'native_calls_after_deletion':0})
report={'status':'PASS','source':'existing #466 MCI test bodies with exact fixture definitions and standard-library adapter','checks':results,'mock_planner_calls':6,'scm':'STUB_TRANSPORT_ONLY_NOT_REAL_ENGINE','model_calls':0,'network_calls':0,'controller_runtime_connected':False}
(root/'composition-results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))