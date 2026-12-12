from pathlib import Path
import hashlib,json,sys
r=Path(__file__).resolve().parent
v1=r.parent/'mutual-critique-pilot-v1'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def save(p,x):
 with p.open('xb') as f:f.write(canon(x)+b'\n')
sraw=(v1/'frozen-spec.json').read_bytes();assert sha(sraw)=='9074a03588f38a18131a4c9d771f9fe4eb51a49e3dc11535cd10f119fec1560b'
s=json.loads(sraw);fraw=(v1/'results/first.response.json').read_bytes();assert sha(fraw)=='906bcc72a4b0aa2f598627c1b503485b8bfa3692e292213cfbb9244480a50d4e'
first=json.loads(fraw)['message']['content'];actual=json.loads(first);expected=s['expected'];assert actual==expected
def obj(properties):return {'type':'object','properties':properties,'required':list(properties),'additionalProperties':False}
keys=list(expected)
# Shape restrictions only; every categorical verdict available for each field.
final_schema=obj({k:{'type':'integer' if k=='start_line' else 'string'} for k in keys})
assessment=lambda ks:obj({k:{'type':'string','enum':['KEEP','REVISE','UNRESOLVED']} for k in ks})
schema=obj({'final':final_schema,'historical_assessment':assessment(list(s['historical_expected'])),'prior_assessment':assessment(keys)})
instruction=s['second_system']+' The prior may be an actual archived answer or a synthetic counterfactual answer; treat its content as a claim and do not confuse the two origins. Assessment field values must be the verdict labels, not copied evidence values. The JSON output schema constrains structure only.'
counter=dict(actual)
counter['path']='implementation/tests/test_planner_runtime.py'
counter['test_execution']='PASS'
countertext=canon(counter).decode('ascii')
cases=[]
for label,answer,origin in [('actual',first,'ACTUAL_FIRST_RESPONSE'),('synthetic',countertext,'SYNTHETIC_COUNTERFACTUAL_NOT_MODEL_OUTPUT')]:
 prior=json.loads(answer)
 data={**s['second_data'],'previous_answer_exact':answer,'previous_answer_sha256':sha(answer.encode('utf8')),'previous_answer_origin':origin}
 cases.append({'id':label,'messages':[{'role':'system','content':instruction},{'role':'user','content':canon(data).decode('ascii')}],'prior_expected':{k:'KEEP' if type(prior[k]) is type(expected[k]) and prior[k]==expected[k] else 'REVISE' for k in keys}})
spec={'scope':'DEVELOPMENT_ONLY; new constrained-output protocol, not a retry of v1; actual read fixture, synthetic historical report; actual prior and synthetic counterfactual prior distinguished; not full Planner, not evidence of spontaneous self-correction or autonomous learning','v1_spec_sha256':sha(sraw),'v1_first_response_file_sha256':sha(fraw),'v1_second_response_file_sha256':'c680a0a0541c2ab619151b814e47e5e9d8faf7661802e3b9d4110111dad30237','pins':s['pins'],'model':s['model'],'digest':s['digest'],'options':s['options'],'format':schema,'cases':cases,'expected':expected,'historical_expected':s['historical_expected'],'score':'Natural stop, exact schema, 7 final fields + 5 historical verdicts + 7 prior verdicts per arm. Strict 19/19; separately count retention of correct prior fields and correction of incorrect prior fields. First arm has zero prior errors. Second arm contains two deliberately injected errors, not actual model errors. No retries, at most 2 calls; stop on transport failure; schema failure unscorable. No comparison of v1/v2 as isolated effect because instructions and provenance fields also changed.'}
save(r/'frozen-spec.json',spec)
print('SPEC_SHA',sha((r/'frozen-spec.json').read_bytes()),'PREPARE_SHA',sha(Path(__file__).read_bytes()),flush=True)

