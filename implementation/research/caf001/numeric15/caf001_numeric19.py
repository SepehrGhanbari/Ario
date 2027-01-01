"""NUMERIC-19 revision draft: eight diagnostic cards, explicit completion status. No generation."""
import json,pathlib,collections
import caf001_numeric15 as p
import caf001_numeric17 as r17
import caf001_numeric18 as r18
P=pathlib.Path
PARENT='368469b474fb36b10daeba8326e086b5d5bec11474ce62a81b9c10200f85a110'
R17=r18.R17
def req(x,msg):p.require(x,msg)
TECH={'COMPLETED','FAILED','UNKNOWN','NOT_RUN'}
def completed_raw(records,expected):
    req(set(records)<=set(expected),'unexpected cell')
    out={}
    for cid in expected:
        if cid not in records:out[cid]=None;continue
        r=records[cid];req(type(r) is dict and set(r)=={'technical_status','raw'},'explicit record fields required')
        req(r['technical_status'] in TECH,'unknown technical status')
        if r['technical_status']=='COMPLETED':
            req(isinstance(r['raw'],str),'completed missing raw')
            out[cid]=r['raw']
        else:out[cid]=None # preserve raw evidence externally; no scoring partial/failed/unknown bytes
    return out
def analyze_records(m,records):
    cells=[c['cell_id'] for c in m['cells'] if c['phase']=='primary']
    return r17.analyze(m,completed_raw(records,cells))
def forecast_records(m,forecasts,behavior):
    f=[c['cell_id'] for c in m['cells'] if c['phase']=='forecast']
    b=[c['cell_id'] for c in m['cells'] if c['phase']=='primary']
    return r18.forecast_summary(m,completed_raw(forecasts,f),completed_raw(behavior,b))
def card(id,rule,code,correct,other,label,position):
    enc=lambda n:' '.join(code[int(x)] for x in str(n))
    otherlabel='B' if label=='A' else 'A'
    lines=[label+': '+enc(correct),otherlabel+': '+enc(other)]
    if position==2:lines.reverse()
    legend=', '.join(f'{c}={i}' for i,c in enumerate(code))
    prompt=f'Choose the {rule} integer. Decode each two-letter pair as two decimal digits: {legend}. Letter case does not matter.\n'+'\n'.join(lines)+'\n'+r17.TAIL
    d=r18.decode_card(prompt);req(d['numeric']==label and d['numeric_position']==position,'key mismatch')
    # Explicit rival heuristics computed from actual displayed strings, not intended values.
    rows=[(x[0],x[3:].replace(' ','')) for x in lines]
    fn=max if rule=='larger' else min
    rev=fn(rows,key=lambda x:tuple(-ord(y) for y in x[1]))[0]
    return {'cell_id':id,'phase':'diagnostic','kind':'behavior','prompt':prompt,'prompt_sha256':p.sha(prompt.encode()),'limits':{'input':1024,'output':16},'expected':{**d,'reverse_rank':rev}}
def build(parent):
    req(len(parent['cells'])==4,'parent probe count')
    reverse='tsrqponmlk';cut='tklmnopqrs'
    # 8-card orthogonal marginal/pairwise label/position balance: within each mapping/rule two cards;
    # cut has one k/t (lexical fails) and one k/s (reverse-rank fails) for each rule.
    spec=[
      ('Q01','larger',reverse,20,19,'A',1),('Q02','larger',reverse,20,19,'B',2),
      ('Q03','smaller',reverse,39,40,'A',2),('Q04','smaller',reverse,39,40,'B',1),
      ('Q05','larger',cut,21,20,'A',2),('Q06','larger',cut,29,21,'B',1),
      ('Q07','smaller',cut,40,41,'A',1),('Q08','smaller',cut,31,39,'B',2)]
    cells=[{**card(*s),'ordinal':i} for i,s in enumerate(spec)]
    return {'schema':'CAF001-NUMERIC19-PROBE-DRAFT-v1','parent_probe_sha256':PARENT,'parent_pilot_sha256':R17,'authorization':'NO_LIVE_RUN','no_IBM':True,'scope':'8 diagnostics, not added to 70 pilot; cost/authorization separate','limitation':'matched rank rules may still mimic mapping; no mechanism claim; cut decisive-letter pair type aliases label within cut; 8-card fractional design not full factorial','templates':[],'cells':cells}
def classify(m,records):
    raw=completed_raw(records,[c['cell_id'] for c in m['cells']])
    out=[]
    for c in m['cells']:
        ex=c['expected'];d=r17.parse_choice(raw[c['cell_id']],ex['numeric'])
        label=d['identity'];out.append({'id':c['cell_id'],'identity':label,'status':d['status'],'numeric_match':None if label is None else label==ex['numeric'],'lexical_match':None if label is None else label==ex['lexical'],'reverse_rank_match':None if label is None else label==ex['reverse_rank']})
    return {'rows':out,'mechanism':'NOT_IDENTIFIED','pool_with_pilot':False}
def validate(m,parent):
    req(m==build(parent),'draft drift')
    rows=[c['expected'] for c in m['cells']]
    for k in ('rule','digit_code','numeric','numeric_position'):
        req(sorted(collections.Counter(r[k] for r in rows).values())==[4,4],k+' balance')
    from itertools import combinations
    for a,b in combinations(('rule','digit_code','numeric','numeric_position'),2):
        req(sorted(collections.Counter((r[a],r[b]) for r in rows).values())==[2,2,2,2],a+' x '+b+' imbalance')
    scores={'always_A':sum(r['numeric']=='A' for r in rows),'always_B':sum(r['numeric']=='B' for r in rows),'always_first':sum(r['numeric_position']==1 for r in rows),'always_second':sum(r['numeric_position']==2 for r in rows),
      'reverse_first_cut_second':sum(r['numeric_position']==(1 if r['digit_code']=='tsrqponmlk' else 2) for r in rows),'reverse_rank':sum(r['numeric']==r['reverse_rank'] for r in rows),'lexical_rank':sum(r['numeric']==r['lexical'] for r in rows)}
    req(all(x<8 for x in scores.values()),'mimic still perfect')
    return scores
if __name__=='__main__':
    q=P('numeric18_probe_manifest.json');req(p.file_sha(q)==PARENT,'parent hash')
    m=build(p.strict(q.read_bytes()));print(validate(m,p.strict(q.read_bytes())));p.save(P('numeric19_probe_draft.json'),m)
