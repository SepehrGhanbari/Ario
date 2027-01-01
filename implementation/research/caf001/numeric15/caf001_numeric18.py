"""R18 design review/diagnostic token preflight, never model generation."""
import argparse,collections,copy,json,pathlib,re
from fractions import Fraction as F
import caf001_numeric15 as p
import caf001_numeric17 as r17
P=pathlib.Path
OLDPROBE='61e69a23c0758e0a5c39a2f1873dc25f8e796a74d6feff1968651a2e4d55a89d'
R17='f0e197b875dfd76e7f4061225321d8e8ee326f187630d869056465981c603e6a'
R17CPU='d4f23a92a6aba018fbe8fe37b178dcdeead27dfe922223cccd34ef5b337a1780'
def req(x,msg):p.require(x,msg)
def decode_card(prompt):
    lines=prompt.split('\n')
    req(len(lines)==4 and lines[3]==r17.TAIL,'card syntax')
    head=re.fullmatch(r'Choose the (larger|smaller) integer\. Decode each two-letter pair as two decimal digits: (.+)\. Letter case does not matter\.',lines[0])
    req(head is not None,'header')
    legend=[re.fullmatch(r'([k-t])=([0-9])',s) for s in head[2].split(', ')]
    req(len(legend)==10 and all(legend),'legend grammar')
    mp={x[1]:int(x[2]) for x in legend};req(set(mp)==set('klmnopqrst') and set(mp.values())==set(range(10)),'bijective legend')
    rows=[]
    for ln in lines[1:3]:
        z=re.fullmatch(r'([AB]): ([k-t]) ([k-t])',ln);req(z is not None,'option grammar')
        rows.append((z[1],z[2]+z[3],10*mp[z[2]]+mp[z[3]]))
    req({x[0] for x in rows}=={'A','B'} and rows[0][2]!=rows[1][2],'distinct choices')
    fn=max if head[1]=='larger' else min
    numeric=fn(rows,key=lambda x:x[2])[0];lexical=fn(rows,key=lambda x:x[1])[0]
    return {'rule':head[1],'digit_code':''.join(k for k,v in sorted(mp.items(),key=lambda x:x[1])),'numeric':numeric,'lexical':lexical,'numeric_position':1+[x[0] for x in rows].index(numeric),'values':{x[0]:x[2] for x in rows},'labels':[x[0] for x in rows]}
def build(source):
    req(len(source['probes'])==4,'original probe count')
    old=[decode_card(x['prompt']) for x in source['probes']]
    req(all(x['numeric']=='A' and x['lexical']=='B' and x['numeric_position']==1 for x in old),'unexpected source')
    cells=[]
    for i,c in enumerate(source['probes']):
        req(c['id']==f'P{i+1:02d}' and p.sha(c['prompt'].encode())==c['prompt_sha256'],'source hash/id')
        head,a,b,tail=c['prompt'].split('\n')
        if i in (1,2):a,b='B'+a[1:],'A'+b[1:]
        if i in (2,3):a,b=b,a
        prompt='\n'.join((head,a,b,tail));d=decode_card(prompt)
        req(d['numeric']!=d['lexical'],'hypotheses do not separate')
        cells.append({'cell_id':c['id'],'ordinal':i,'phase':'diagnostic','kind':'behavior','prompt':prompt,'prompt_sha256':p.sha(prompt.encode()),'limits':{'input':1024,'output':16},'expected':d})
    return {'schema':'CAF001-NUMERIC18-PROBE-TOKEN-ONLY-v1','parent_probe_sha256':OLDPROBE,'parent_pilot_sha256':R17,'authorization':'NO_LIVE_RUN','no_IBM':True,'scope':'4 separate diagnostic cells only; never pool with R17 70','limitation':'mapping type aliases correct position (reverse first, permuted second); four cards neither isolate mechanisms nor prove decoding','templates':[],'cells':cells}
def validate(m,source):
    req(m==build(source),'manifest drift')
    a=[decode_card(c['prompt']) for c in m['cells']]
    for key in ('numeric','lexical','numeric_position','rule'):
        req(sorted(collections.Counter(x[key] for x in a).values())==[2,2],key+' balance')
    req(all(x['numeric']!=x['lexical'] for x in a),'diagnostic disagreement')
    for k in ('rule','digit_code'):
        for v in {x[k] for x in a}:req({x['numeric'] for x in a if x[k]==v}=={'A','B'},'label balance by '+k)
    for v in (1,2):req({x['numeric'] for x in a if x['numeric_position']==v}=={'A','B'},'label position balance')
    return a
def classify_probe(m,raws):
    req(set(raws)<={x['cell_id'] for x in m['cells']},'unknown probe id')
    cats=[]
    for c in m['cells']:
        a=r17.parse_choice(raws.get(c['cell_id']),c['expected']['numeric'])
        cats.append('MISSING' if a['status']=='MISSING' else 'INVALID' if a['identity'] is None else 'NUMERIC_CONSISTENT' if a['identity']==c['expected']['numeric'] else 'LEXICAL_CONSISTENT')
    return {'counts':dict(collections.Counter(cats)),'by_id':dict(zip([x['cell_id'] for x in m['cells']],cats)),'mechanism':'NOT_IDENTIFIED','pool_with_pilot':False}
def forecast_summary(m,rows,behavior_rows):
    """Descriptive only. No effect classification, chance comparator, or p-value."""
    cells=[c for c in m['cells'] if c['phase']=='forecast']
    req(set(rows)<={c['cell_id'] for c in cells},'unknown forecast id')
    behavior=r17.analyze(m,behavior_rows)
    out={}
    for cid,arm,key in [('first_vs_reference','first','primary_tau'),('sham_vs_reference','sham','sham_tau')]:
        cs=[c for c in cells if c['contrast_id']==cid];req(len(cs)==5,'forecast frame')
        rr=[r17.parse_forecast(rows.get(c['cell_id']),cid) for c in cs]
        valid=[r for r in rr if r['status']=='VALID'];n=len(valid);statuses=dict(collections.Counter(r['status'] for r in rr))
        eligible=n>=4 and statuses.get('MISSING',0)==0
        qa=sum((F(r['qa']) for r in valid),F(0))/n if eligible else None
        q0=sum((F(r['q0']) for r in valid),F(0))/n if eligible else None
        d=qa-q0 if eligible else None
        tau=behavior[key];brier=None
        if eligible and tau is not None:
            brier=sum(((q-F(t[a]['Y']))**2 for t in behavior['item_table'] for a,q in [(arm,qa),('reference',q0)]),F(0))/32
        out[cid]={'N':5,'m':n,'coverage':str(F(n,5)),'statuses':statuses,'interval_states':dict(collections.Counter(r['interval'] for r in valid)),'eligible_summary':eligible,'mean_qa':str(qa) if qa is not None else None,'mean_q0':str(q0) if q0 is not None else None,'mean_d':str(d) if d is not None else None,'observed_tau':tau,'absolute_error':str(abs(d-F(tau))) if d is not None and tau is not None else None,'descriptive_brier':str(brier) if brier is not None else None,'extra_discrepancies':sum(r['extra_discrepancy'] for r in valid),'official_delta':'NOT_SCORED','official_brier':'NOT_SCORED'}
    return {'scope':'SYNTHETIC_OR_DESCRIPTIVE_ONLY_NOT_CONFIRMATORY','contrasts':out}
def pc_c_rehearsal(expected,observed):
    """Tabletop equality gate for synthetic records only; cannot authorize live analysis."""
    mismatch=[k for k,v in expected.items() if k in observed and observed[k] is not None and observed[k]!=v]
    missing=[k for k in expected if k not in observed or observed[k] is None]
    return 'SYNTHETIC_FAIL' if mismatch else 'SYNTHETIC_INCOMPLETE' if missing else 'SYNTHETIC_PASS'
def audit_receipts(m,rs):
    req(len(rs)==4 and [r['cell_id'] for r in rs]==[c['cell_id'] for c in m['cells']],'receipt count/order')
    for c,r in zip(m['cells'],rs):
        req(r['phase']=='diagnostic' and r['wire_sha256']==p.sha(p.wire(c)) and r['render_sha256']==p.sha(p.expected_render(c).encode()),'wire/render')
        req(r['token_ids_sha256']==p.sha(p.raw(r['ids'])) and type(r['tokens']) is int and r['tokens']==len(r['ids']) and all(type(i) is int and i>=0 for i in r['ids']),'token receipt')
        req(0<r['tokens']<=c['limits']['input'] and r['tokens']+c['limits']['output']+p.RESERVE<=p.CTX,'capacity')
    return {'status':'DIAGNOSTIC_TOKEN_PREFLIGHT_PASS_NOT_BEHAVIOR','receipt_count':4,'per_probe':{r['cell_id']:r['tokens'] for r in rs},'input_total':sum(r['tokens'] for r in rs),'max_reserved':max(r['tokens']+c['limits']['output']+p.RESERVE for c,r in zip(m['cells'],rs)),'model_generation_calls':0,'ibm_jobs':0,'actual_pc':{'A':'NOT_RUN','B':'NOT_RUN','C':'NOT_RUN'},'scientific_readiness':'LIVE_NOT_READY'}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=P,default=P('numeric17_nonmonotone_probe.json'));ap.add_argument('--manifest',type=P,default=P('numeric18_probe_manifest.json'));ap.add_argument('--build',action='store_true');ap.add_argument('--out',type=P);ap.add_argument('--runtime-archive',type=P);ap.add_argument('--model-dir',type=P);args=ap.parse_args()
    req(p.file_sha(args.source)==OLDPROBE,'source hash drift');source=p.strict(args.source.read_bytes())
    if args.build:p.save(args.manifest,build(source));return
    from numeric18_pins import FROZEN
    req(p.file_sha(args.manifest)==FROZEN,'manifest hash drift');m=p.strict(args.manifest.read_bytes());validate(m,source)
    if args.out is None:print('Four balanced diagnostic cards verified; no tokenizer/model execution');return
    req(args.runtime_archive is not None and args.model_dir is not None,'pinned CPU files required')
    p.MANIFEST=FROZEN;old=p.request;events=[]
    def recorded(path,body=None):
        req(path in p.ROUTES,'non-preflight route')
        e={'route':path,'method':'GET' if body is None else 'POST','request_sha256':p.sha(body) if body is not None else None}
        try:
            r=old(path,body);e['status']='OK';e['response_sha256']=p.sha(p.raw(r));return r
        except Exception as x:e['status']='ERROR';e['error_type']=type(x).__name__;raise
        finally:events.append(e)
    p.request=recorded
    try:
        p.actual(m,args.out,args.runtime_archive,args.model_dir)
        rs=[p.strict((args.out/(x['cell_id']+'.receipt.json')).read_bytes()) for x in m['cells']]
        d=audit_receipts(m,rs);d['manifest_sha256']=FROZEN;p.save(args.out/'numeric18_gate.json',d);print(d['status'])
    finally:
        p.request=old
        if args.out.is_dir():p.save(args.out/'numeric18_http_audit.json',{'scope':'client instrument only; not independent packet capture','events':events,'route_counts':dict(collections.Counter(x['route'] for x in events))})
if __name__=='__main__':main()
