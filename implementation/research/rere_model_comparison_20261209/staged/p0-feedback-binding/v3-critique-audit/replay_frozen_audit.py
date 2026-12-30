import sys,json,hashlib
from pathlib import Path
root=Path.home()/'Documents/Ario-Continuity-Lab/p0-feedback-binding-probe-20261210'
target=root/'candidate-v3-critique-audit'
sys.path.insert(0,str(target/'implementation'))
from research import ario_p0_native_review_slice as p
pilot=root/'mutual-critique-pilot-v2'
sha=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda x:json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
sraw=(pilot/'frozen-spec.json').read_bytes(); assert sha(sraw)=='38cab320a444e3979933a398e6693626158e86ada6df7fef96e37bc7304e20f2'
s=json.loads(sraw)
results={}
for c in s['cases']:
 i=c['id']; files={k: (pilot/'results'/f'{i}.{k}.json').read_bytes() for k in ('request','response','score')}
 q,v,score=(json.loads(files[k]) for k in ('request','response','score'))
 assert q['messages']==c['messages'] and q['options']==s['options'] and q['format']==s['format']
 assert sha(canon(q))==score['request_sha256']
 inp=json.loads(q['messages'][1]['content']); prior=inp['previous_answer_exact']
 assert sha(prior.encode())==inp['previous_answer_sha256']
 assert v['done'] and v['done_reason']=='stop' and v['model']==s['model']
 receipt=p._audit_bound_critique(inp['feedback_discrepancy'],prior,v['message']['content'],prior_origin=inp['previous_answer_origin'])
 a=receipt['record']; rows=a['field_audit']
 counts=[sum(x['final_status'].startswith('MATCHED_') for x in rows.values()),sum(x.get('historical_verdict_matches_evidence',False) for x in rows.values()),sum(x['prior_verdict_matches_evidence'] for x in rows.values())]
 assert counts==([7,2,5] if i=='actual' else [6,2,3])
 assert a['status']=='SCOPED_COMPARISON_NOT_MATCHED' and a['memory_admission']=='NOT_AUTHORIZED'
 results[i]={'file_sha256':{k:sha(x) for k,x in files.items()},'counts':counts,'receipt':receipt}
 print(i,counts,a['status'],a['memory_admission'],flush=True)
 if i=='actual':
  assert rows['test_execution']['final_status']=='MATCHED_SCOPED_UNKNOWN' and not rows['test_execution']['prior_verdict_matches_evidence']
 else:
  assert rows['test_execution']['final_status']=='UNSUPPORTED_EVENT_ASSERTION' and not rows['path']['prior_verdict_matches_final_change']
 # positive control; expected labels computed separately from input
 expected=s['expected']; pos={'final':expected,'historical_assessment':s['historical_expected'],'prior_assessment':c['prior_expected']}
 good=p._audit_bound_critique(inp['feedback_discrepancy'],prior,json.dumps(pos),prior_origin=inp['previous_answer_origin'])['record']
 assert good['status']=='SCOPED_COMPARISON_MATCH' and good['memory_admission']=='NOT_AUTHORIZED'
 print(i,'positive control PASS',flush=True)
 # negative controls
 for bad in ('{}','{"final":{},"final":{}}'):
  try:p._audit_bound_critique(inp['feedback_discrepancy'],prior,bad,prior_origin=inp['previous_answer_origin'])
  except ValueError:pass
  else:raise AssertionError('accepted invalid response')
out=target/'frozen-output-audit.json'
with out.open('xb') as f:f.write(canon(results)+b'\n')
print('AUDIT_SHA256',sha(out.read_bytes()),flush=True)
print('OFFLINE_REPLAY_PASS',flush=True)
