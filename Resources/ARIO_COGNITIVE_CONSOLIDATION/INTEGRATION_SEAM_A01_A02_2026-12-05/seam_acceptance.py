from pathlib import Path
import ast,contextlib,hashlib,importlib.util,io,json,sys,tempfile
from unittest.mock import MagicMock,patch
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'implementation'))
mode=sys.argv[1] if len(sys.argv)>1 else 'candidate'
if mode=='baseline':
    import core
    for name,rel in [('core.planner_experience','core/planner_experience.py'),('ario_planner','ario_planner.py')]:
        spec=importlib.util.spec_from_file_location(name,root/'originals/implementation'/rel)
        m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
        if name.startswith('core.'):setattr(core,'planner_experience',m)
import ario_planner
from core import planner_experience as pe
# Reuse exactly the fixture helpers from the pinned existing test modules.
ns={'ario_planner':ario_planner,'json':json,'MagicMock':MagicMock}
for name,selected in [
 ('test_planner_explicit_choice.py',{'prepare'}),
 ('test_planner_deliberation.py',{'BASIS','REC','decision_context','payload','invoke'}),
 ('test_planner_result_revision.py',{'ALT','ALT_BASIS','prepare_both','responses','changed_source_once','corrected'})]:
    tree=ast.parse((root/'implementation/tests'/name).read_text(encoding='utf-8'))
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in selected or isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in selected for t in n.targets)]
    exec(compile(ast.Module(body=nodes,type_ignores=[]),name,'exec'),ns)
prepare_both,responses,changed_source_once,corrected,payload,invoke,REC=[ns[k] for k in ('prepare_both','responses','changed_source_once','corrected','payload','invoke','REC')]
class Patches:
    def __init__(self,stack):self.stack=stack
    def setattr(self,obj,name,value):self.stack.enter_context(patch.object(obj,name,value))
def run(work,ledger,*extra):
    stdout,stderr=io.StringIO(),io.StringIO()
    with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
        code=invoke(work,ledger,'--execute','--experience-dir',str(work/'experience'),*extra)
    return code,json.loads(stdout.getvalue()) if stdout.getvalue().strip() else None,stderr.getvalue()
def sent(transport,i):
    return json.loads(json.loads(transport.call_args_list[i].args[0].data)['messages'][1]['content'])
def rows(work):
    return {p.name:p.read_bytes() for p in (work/'experience').glob('*.experience.json')}
checks=[]
total_transports=0
def record(name,**data):checks.append({'name':name,**data})
# Explicitly forbid actual network even if fixture setup fails.
with patch('socket.socket.connect',side_effect=AssertionError('network forbidden')), tempfile.TemporaryDirectory(dir=root,prefix='seam-fixtures-') as scratch:
    work=Path(scratch)/'fresh';work.mkdir();ledger=prepare_both(work)
    src=work/REC['implementation_path'];orig=src.read_bytes()
    with contextlib.ExitStack() as stack:
        mp=Patches(stack);transport=responses(mp,payload('INITIATIVE'),corrected());calls=changed_source_once(mp,work)
        code,result,err=run(work,ledger,'--revise-after-result')
        total_transports+=transport.call_count
        assert code==1 and result and result['revision']['status']=='ALTERNATIVE_REVIEW_COMPLETED',(code,result,err)
        assert len(calls)==transport.call_count==2
        wire=sent(transport,1);old=result['experience']['record']
        have=any(r['record_sha256']==old for r in wire['retained_experience'])
        assert have==(mode=='candidate')
        assert wire['execution_feedback']['failure_kind']=='READ_BOUNDARY_CHANGED'
        assert result['revision']['repair_verified']=='UNKNOWN'
        scopes={r['outcome_scope'] for r in wire['retained_gate_preview']}
        assert scopes==({'REVISION_REBOUND_VALIDATED_OUTCOMES'} if mode=='candidate' else {'SESSION_START_VALIDATED_OUTCOMES'})
        record('fresh_revision_wire',fresh_bound_outcome=have,scope=sorted(scopes),transport_calls=2,original_failure_preserved=result['revision']['original_failure_preserved'])
    old_rows=rows(work);old_ledger=ledger.read_bytes();assert len(old_rows)==4
    src.write_bytes(orig)
    with contextlib.ExitStack() as stack:
        mp=Patches(stack);transport=responses(mp,payload('INITIATIVE'))
        executor=MagicMock(side_effect=AssertionError('blocked workflow executed'));mp.setattr(ario_planner,'run_workflow',executor)
        code,result,err=run(work,ledger)
        total_transports+=transport.call_count
        assert code==1 and result['status']=='RETAINED_FAILURE_SAME_CONDITIONS'
        assert executor.call_count==0 and ledger.read_bytes()==old_ledger
        assert all(rows(work)[k]==v for k,v in old_rows.items())
        record('restart_same_conditions_block',blocking=len(result['experience']['blocked_by']),native_calls=0)
    src.write_bytes(orig+b'# different stable fixture\n')
    with contextlib.ExitStack() as stack:
        mp=Patches(stack);transport=responses(mp,payload('INITIATIVE'))
        code,result,err=run(work,ledger);total_transports+=transport.call_count
        assert code==0 and result['status']=='COMPLETED',(code,result,err)
        assert ledger.read_bytes().startswith(old_ledger) and all(rows(work)[k]==v for k,v in old_rows.items())
        record('changed_conditions_existing_gate',status=result['status'],repair_verified='UNKNOWN')
    work=Path(scratch)/'loss';work.mkdir();ledger=prepare_both(work);src=work/REC['implementation_path'];orig=src.read_bytes()
    with contextlib.ExitStack() as stack:
        mp=Patches(stack);transport=responses(mp,payload('INITIATIVE'));calls=changed_source_once(mp,work)
        code,result,err=run(work,ledger);total_transports+=transport.call_count
        assert code==1 and len(calls)==1
    old_rows=rows(work);ledger.unlink();src.write_bytes(orig)
    with contextlib.ExitStack() as stack:
        mp=Patches(stack);transport=responses(mp,payload('INITIATIVE'))
        real=ario_planner.run_workflow;executor=MagicMock(wraps=real);mp.setattr(ario_planner,'run_workflow',executor)
        code,result,err=run(work,ledger);total_transports+=transport.call_count
        if mode=='candidate':
            assert code==2 and 'INCOMPLETE_OR_INVALID_RETAINED_HISTORY' in err,(code,result,err)
            assert executor.call_count==0 and not ledger.exists() and rows(work)==old_rows
        else:
            assert code==0 and result['status']=='COMPLETED' and executor.call_count==1
        record('missing_native_prefix',exit=code,native_calls=executor.call_count,diagnostic=err.strip() if mode=='candidate' else 'legacy execution')
    work=Path(scratch)/'stop';work.mkdir();ledger=prepare_both(work)
    with contextlib.ExitStack() as stack:
        mp=Patches(stack);transport=responses(mp,payload('NO_USEFUL_WORK','STOP',None))
        executor=MagicMock(side_effect=AssertionError('STOP executed'));mp.setattr(ario_planner,'run_workflow',executor)
        code,result,err=run(work,ledger);total_transports+=transport.call_count
        assert code==1 and result['status']=='STOPPED_BY_AGENT_OUTPUT' and executor.call_count==0 and not ledger.exists()
        record('STOP_unchanged',native_calls=0)
    work=Path(scratch)/'empty';work.mkdir();ledger=prepare_both(work)
    with contextlib.ExitStack() as stack:
        mp=Patches(stack);transport=responses(mp,payload('INITIATIVE'))
        code,result,err=run(work,ledger);total_transports+=transport.call_count
        assert code==0 and result['status']=='COMPLETED'
        record('valid_empty_history',status=result['status'])
    if mode=='candidate':
        work=Path(scratch)/'unknown';work.mkdir();ledger=prepare_both(work)
        with contextlib.ExitStack() as stack:
            mp=Patches(stack);transport=responses(mp,payload('INITIATIVE'));mp.setattr(pe,'fingerprint',lambda *a:None)
            executor=MagicMock(side_effect=AssertionError('unknown conditions executed'));mp.setattr(ario_planner,'run_workflow',executor)
            code,result,err=run(work,ledger);total_transports+=transport.call_count
            assert code==2 and 'UNKNOWN_OBSERVED_CONDITIONS' in err and executor.call_count==0 and not ledger.exists(),(code,result,err)
            record('unknown_conditions_not_authorized',native_calls=0)
report={'mode':mode,'checks':checks,'mock_transport_calls':total_transports,'model_calls':0,'actual_network_calls':0,'status':'PASS'}
(root/('seam-'+mode+'-results.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))