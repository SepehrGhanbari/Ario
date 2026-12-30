import copy, hashlib, json
from pathlib import Path
import pytest
from core.planner_experience import Experience, canonical, digest
from research import ario_mci_cycle as cycle
from research import ario_p0_native_review_slice as p
from test_planner_deliberation import payload
from test_planner_result_revision import prepare_both, responses, changed_source_once

ROOT=Path(__file__).resolve().parents[1]
PILOT=ROOT/'mutual-critique-pilot-v2'
def sha(b):return hashlib.sha256(b).hexdigest()
def dumps(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'))
def expected_response(diff, prior):
    native=p._critique_projection(diff['native_projection'])
    history=p._critique_projection(diff['historical_report'])
    final={**native,'test_execution':'UNKNOWN','repair_verified':'UNKNOWN'}
    return {'final':final,'historical_assessment':{k:'KEEP' if v==final[k] else 'REVISE' for k,v in history.items()},
            'prior_assessment':{k:'KEEP' if v==final[k] else 'REVISE' for k,v in prior.items()}}

@pytest.fixture
def bound(tmp_path,monkeypatch):
    ledger=prepare_both(tmp_path);directory=tmp_path/'experience';goal='Review the planner'
    changed_source_once(monkeypatch,tmp_path)
    responses(monkeypatch,payload('ORDINARY',basis=None))
    first=cycle.run_step(goal=goal,workspace=tmp_path,ledger=ledger,experience_dir=directory)
    assert first['status']=='STOPPED'
    f=directory/(first['outcome']+'.experience.json')
    row=json.loads(f.read_bytes());fb=row['payload']['feedback']
    altered=copy.deepcopy(row['payload']);old=altered['feedback']
    old['observations'][-1]['path']=next(x for x in old['excluded_paths'] if x!=fb['observations'][-1]['path'])
    old['observations'][-1]['start_line']=99;old['failure_kind']='READ_FAILED'
    key=digest(canonical(altered));f.unlink()
    f=directory/(key+'.experience.json');f.write_bytes(canonical({'payload':altered,'sha256':key})+b'\n')
    exp=Experience(directory,tmp_path,ledger,goal)
    try:
        diff=p.validate_review(p.build_review(exp),exp.context)['feedback_discrepancies'][0]
        yield exp,key,diff,ledger,f
    finally:exp.close()

def test_scoped_unknown_and_no_authority(bound):
    exp,key,diff,ledger,f=bound; before=(ledger.read_bytes(),f.read_bytes())
    prior={**p._critique_projection(diff['native_projection']),'test_execution':'UNKNOWN','repair_verified':'UNKNOWN'}
    raw=dumps(expected_response(diff,prior))
    r=p.audit_mutual_critique(exp,key,dumps(prior),raw,prior_origin='ACTUAL_FIRST_RESPONSE')
    a=r['record']
    assert a['status']=='SCOPED_COMPARISON_MATCH'
    assert a['field_audit']['test_execution']['final_status']=='MATCHED_SCOPED_UNKNOWN'
    assert a['field_audit']['test_execution']['prior_expected_verdict']=='KEEP'
    assert a['prior_origin_verified']=='UNKNOWN' and a['memory_admission']=='NOT_AUTHORIZED'
    assert a['claim_truth']=='UNKNOWN' and a['execution_authority']=='NONE'
    assert r['sha256']==digest(canonical(a))
    assert (ledger.read_bytes(),f.read_bytes())==before

def test_wrong_verdict_and_unsupported_event(bound):
    exp,key,diff,ledger,f=bound
    prior={**p._critique_projection(diff['native_projection']),'test_execution':'PASS','repair_verified':'UNKNOWN'}
    prior['path']=p._critique_projection(diff['historical_report'])['path']
    ans=expected_response(diff,prior);ans['prior_assessment']['path']='KEEP'
    ans['final']['test_execution']='PASS';ans['prior_assessment']['test_execution']='UNRESOLVED'
    a=p.audit_mutual_critique(exp,key,dumps(prior),dumps(ans),prior_origin='SYNTHETIC_COUNTERFACTUAL_NOT_MODEL_OUTPUT')['record']
    assert a['status']=='SCOPED_COMPARISON_NOT_MATCHED'
    assert a['field_audit']['test_execution']['final_status']=='UNSUPPORTED_EVENT_ASSERTION'
    assert a['field_audit']['path']['final_status']=='MATCHED_RECORDED_VALUE'
    assert not a['field_audit']['path']['prior_verdict_matches_final_change']
    assert a['memory_admission']=='NOT_AUTHORIZED'

def test_wrong_outcome_stale_and_duplicate(bound,monkeypatch):
    exp,key,diff,ledger,f=bound
    prior={**p._critique_projection(diff['native_projection']),'test_execution':'UNKNOWN','repair_verified':'UNKNOWN'}
    raw=dumps(expected_response(diff,prior));origin='ACTUAL_FIRST_RESPONSE'
    with pytest.raises(ValueError):p.audit_mutual_critique(exp,'0'*64,dumps(prior),raw,prior_origin=origin)
    with pytest.raises(ValueError):p.audit_mutual_critique(exp,key,dumps(prior),raw[:-1]+',"final":{}}',prior_origin=origin)
    with pytest.raises(ValueError):p.audit_mutual_critique(exp,key,dumps(prior),raw,prior_origin='unverified')
    monkeypatch.setattr(exp,'_ledger_bytes',lambda:exp.raw_ledger+b'changed')
    with pytest.raises(ValueError):p.audit_mutual_critique(exp,key,dumps(prior),raw,prior_origin=origin)

@pytest.mark.parametrize('case_id,expected_final,expected_prior,expected_history',[('actual',7,5,2),('synthetic',6,3,2)])
def test_frozen_raw_replay(case_id,expected_final,expected_prior,expected_history):
    raw=(PILOT/'frozen-spec.json').read_bytes()
    assert sha(raw)=='38cab320a444e3979933a398e6693626158e86ada6df7fef96e37bc7304e20f2'
    s=json.loads(raw);case=next(c for c in s['cases'] if c['id']==case_id)
    q=json.loads((PILOT/'results'/f'{case_id}.request.json').read_bytes())
    v=json.loads((PILOT/'results'/f'{case_id}.response.json').read_bytes())
    score=json.loads((PILOT/'results'/f'{case_id}.score.json').read_bytes())
    assert q['messages']==case['messages'] and q['format']==s['format'] and q['options']==s['options']
    assert sha(dumps(q).encode('ascii'))==score['request_sha256']
    inp=json.loads(q['messages'][1]['content']); prior=inp['previous_answer_exact']
    assert sha(prior.encode())==inp['previous_answer_sha256']
    assert v['done'] and v['done_reason']=='stop' and v['model']==s['model']
    # Replay only: already captured /4 packet, not independent rebinding of native ledger.
    out=p._audit_bound_critique(inp['feedback_discrepancy'],prior,v['message']['content'],prior_origin=inp['previous_answer_origin'])
    a=out['record'];rows=a['field_audit']
    assert a['status']=='SCOPED_COMPARISON_NOT_MATCHED'
    assert sum(x['final_status'].startswith('MATCHED_') for x in rows.values())==expected_final
    assert sum(x['prior_verdict_matches_evidence'] for x in rows.values())==expected_prior
    assert sum(x.get('historical_verdict_matches_evidence',False) for x in rows.values())==expected_history
    assert a['memory_admission']=='NOT_AUTHORIZED'
    if case_id=='synthetic':
        assert rows['test_execution']['final_status']=='UNSUPPORTED_EVENT_ASSERTION'
        assert not rows['path']['prior_verdict_matches_final_change']
    else:
        assert rows['repair_verified']['final_status']=='MATCHED_SCOPED_UNKNOWN'
        assert not rows['repair_verified']['prior_verdict_matches_evidence']
