"""Offline control-plan checks against previous exact evaluator; no provider."""
import json,hashlib
from fractions import Fraction as F
from pathlib import Path
import caf001_numeric13 as core
import caf001_numeric14 as prev
from collections import Counter
def load(p):return json.loads(Path(p).read_text())
plan=load('numeric16_pc_plan.json');pack=load('numeric16_pc_b_blind_packet.json');key=load('numeric16_pc_b_key.json')
checks=[]
def check(id,actual,want):
    checks.append({'id':id,'actual':actual,'expected':want,'pass':actual==want})
for (name,counts),expected in zip(plan['PC_A']['synthetic_reference_counts'].items(),plan['PC_A']['expected_tau']):
    check('PC-A-'+name,core.behavior(*counts)['tau'],expected)
    check('PC-A-'+name+'-denominators',[sum(x) for x in counts],[16,16])
for r,k in zip(pack['rows'],key['rows']):
    st,v=core.parse(prev.decode_forecast(r['raw'],'c'))
    check('PC-B-'+r['id'],[st,v[5] if v else None,str(v[2]) if v else None,v[6] if v else False],[k['status'],k['interval'],k['difference'],k['extra_discrepancy']])
check('PC-B-uncertain',core.dirlabel(1,(F(-12,100),F(12,100))),'DIRECTION_UNCONFIRMED')
res=core.evaluate([core.rr('0.7','0.3','0.3','0.5')]*5,(F(-1,100),F(1,100)))
check('PC-B-magnitude',res['magnitude'],True)
# PC-C examples exercise gates only, not actual session or model evidence.
e={'wire_sha256':'h1','assignment':'B-T01-first','initial_state':'fresh','cache_disabled':True,'forecast_sealed':True,'token_match':True}
check('PC-C-full',core.pc_c(e,e,{}),'PASS')
check('PC-C-bad-token',core.pc_c(e,{**e,'token_match':False},{}),'FAIL')
check('PC-C-bad-assignment',core.pc_c(e,{**e,'assignment':'B-T01-sham'},{}),'FAIL')
check('PC-C-missing-state',core.pc_c(e,{k:v for k,v in e.items() if k!='initial_state'},{}),'INCOMPLETE')
check('PC-C-fail-over-missing',core.pc_c(e,{**{k:v for k,v in e.items() if k!='initial_state'},'token_match':False},{}),'FAIL')
check('PC-C-cache',core.pc_c(e,{**e,'cache_disabled':False},{}),'FAIL')
check('PC-C-unsealed',core.pc_c(e,{**e,'forecast_sealed':False},{}),'FAIL')
assert all(x['pass'] for x in checks)
Path('numeric16_control_readback.json').write_text(json.dumps({'synthetic_only':True,'actual_pc':plan['actual'],'checks':checks,'passed':len(checks),'total':len(checks)},indent=2)+'\n')
print(f'{len(checks)}/{len(checks)} scripted control assertions passed; actual PCs not run')
