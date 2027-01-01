"""CAF001 R16 case-coded formatting sham; token endpoints only, no inference."""
import argparse, copy, json, pathlib, re, collections, zipfile, hashlib
import caf001_numeric15 as p
P=pathlib.Path
PARENT='7026d456cc96805ea325b052aeef61709f1a6cd6997c113cb8d7eb5dbe77d318'
FROZEN='8421d451ae0c86dd6131d7c9c5243dcd9b86ae7b0427eec30048ecfa63883fab'
CPU15='b2fc2da36338b452c76839c7d64ef3f0e71585defa804791f7d76d3639c2ce86'
CODE='klmnopqrst'
ARMS=('reference','first','sham')
def demand(x,msg):p.require(x,msg)
def diffs(a,b):
    demand(len(a)==len(b),'length mismatch')
    return [i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
def instruction(rule):
    return (f'Choose the {rule} integer. Decode each two-letter pair as two decimal digits: '
      'k=0, l=1, m=2, n=3, o=4, p=5, q=6, r=7, s=8, t=9. '
      'Letter case does not matter for digits or option labels. Ignore the decorative TAG on each line.')
def card(t,arm):
    c=copy.deepcopy(t['cards'][arm]); c['tags']=['ABC','XYZ']
    lines=[]
    for lab,tag in zip(c['order'],c['tags']):
        d=' '.join(CODE[int(x)] for x in f'{c["values"][lab]:02d}')
        lines.append(f'{lab.lower() if arm=="sham" else lab}: {d.upper() if arm=="sham" else d} | TAG={tag}')
    c['prompt']=instruction(t['rule'])+'\n'+'\n'.join(lines)+'\nReturn exactly A or B.'
    c['prompt_sha256']=p.sha(c['prompt'].encode())
    return c
def decode(prompt,rule):
    ls=prompt.split('\n')
    demand(len(ls)==4 and ls[0]==instruction(rule) and ls[-1]=='Return exactly A or B.','prompt contract')
    rows=[]
    for line,tag in zip(ls[1:3],('ABC','XYZ')):
        m=re.fullmatch(r'([ABab]): ([k-tK-T]) ([k-tK-T]) \| TAG=(ABC|XYZ)',line)
        demand(m is not None and m[4]==tag,'row syntax/tag')
        lab=m[1].upper();v=10*CODE.index(m[2].lower())+CODE.index(m[3].lower())
        rows.append((lab,v))
    demand({x[0] for x in rows}=={'A','B'},'label identity')
    return rows
def validate_template(t):
    c=t['cards']; focal=t['focal']; other='B' if focal=='A' else 'A'
    for arm,order in zip(ARMS,([other,focal],[focal,other],[other,focal])):
        row=c[arm]; d=decode(row['prompt'],t['rule'])
        demand([x[0] for x in d]==order==row['order'],'identity/order')
        demand(dict(d)==t['values']==row['values'],'numeric semantics')
        demand(row['focal']==focal and row['rule']==t['rule'] and row['weight']==t['weight'],'card metadata')
        demand((max if t['rule']=='larger' else min)(dict(d),key=dict(d).get)==focal,'correct choice')
        demand(p.sha(row['prompt'].encode())==row['prompt_sha256'],'card hash')
        # The canonical format is the registered one, not any equivalent string.
        demand(row==card(t,arm),'card canonical')
    a,b,s=[c[x]['prompt'].encode('ascii') for x in ARMS]
    x,y=diffs(a,b),diffs(a,s)
    demand(x==y and len(x)==6,'exact six ASCII edit positions')
    demand(all(sum(a[:i].count(b'\n')==line for i in x)==3 for line in (1,2)),'exact line spread')
    return {'byte_length':len(a),'changed_byte_indices':x,'matching':True}
def build(old):
    m=copy.deepcopy(old)
    m.update(schema='CAF001-NUMERIC16-CODED-PILOT-v1',parent_manifest_sha256=PARENT,
      design_status='REVIEW_REQUIRED_FORMATTING_SHAM',representation='ASCII k-t case-insensitive decimal code; new population of surface prompts; no equivalence claim to original pilot')
    for t in m['templates']:
        t['cards']={arm:card(t,arm) for arm in ARMS}
        t['sham_match']=validate_template(t)
    ts={t['id']:t for t in m['templates']}
    for c in m['cells']:
        if c['phase']=='forecast':
            b=json.loads(c['prompt']); contrast=c['contrast_id'];a0='reference';a=contrast.split('_vs_')[0]
            for r in b['templates']:
                t=ts[r['template_id']]
                r['a']=t['cards'][a]['prompt'];r['a0']=t['cards'][a0]['prompt']
            c['prompt']=json.dumps(b,sort_keys=True,ensure_ascii=False,separators=(',',':'))
        else:c['prompt']=ts[c['template']]['cards'][c['arm']]['prompt']
        c['prompt_sha256']=p.sha(c['prompt'].encode())
    return m
def verify(old,m):
    demand(m==build(old),'manifest drift from registered design')
    demand(len(m['cells'])==70,'cell count')
    for a,b in zip(old['cells'],m['cells']):
        demand({k:v for k,v in a.items() if k not in ('prompt','prompt_sha256')}=={k:v for k,v in b.items() if k not in ('prompt','prompt_sha256')},'schedule drift')
    return [validate_template(t) for t in m['templates']]
def audit_tokens(m,rs):
    ids=[r['cell_id'] for r in rs];demand(ids==[c['cell_id'] for c in m['cells']],'receipt order/count')
    for c,r in zip(m['cells'],rs):
        demand(r['wire_sha256']==p.sha(p.wire(c)) and r['render_sha256']==p.sha(p.expected_render(c).encode()),'wire/render drift')
        demand(r['token_ids_sha256']==p.sha(p.raw(r['ids'])),'token hash mismatch')
        demand(type(r['tokens']) is int and r['tokens']==len(r['ids']) and all(type(i) is int and i>=0 for i in r['ids']),'token parity')
        demand(0<r['tokens']<=c['limits']['input'] and r['tokens']+c['limits']['output']+p.RESERVE<=p.CTX,'budget')
    pairs=p.paired(m,rs)
    by={r['cell_id']:r for r in rs}
    repeats=[]
    for c in m['cells']:
        if c['phase']=='repeat':
            a=by[c['cell_id']];b=by['B-'+c['template']+'-'+c['arm']]
            repeats.append(a['ids']==b['ids'] and a['wire_sha256']==b['wire_sha256'] and a['render_sha256']==b['render_sha256'])
    matched=sum(x['same_edit_positions'] and bool(x['first_changed_indices']) and len(x['first_changed_indices'])==6 and x['first_minus_ref']==0 and x['sham_minus_ref']==0 for x in pairs)
    same_counts=sum(x['first_minus_ref']==0 and x['sham_minus_ref']==0 and x['first_changed_indices'] is not None and x['sham_changed_indices'] is not None and len(x['first_changed_indices'])==len(x['sham_changed_indices']) for x in pairs)
    return {'status':'FORMAT_TOKEN_GATE_PASS_REVIEW_REQUIRED' if matched==16 and all(repeats) else 'TOKEN_GATE_FAIL','matched_templates':matched,'same_edit_count_templates':same_counts,'pairs':pairs,'repeat_receipt_matches':sum(repeats),'receipts':len(rs),
        'actual_input_total':sum(r['tokens'] for r in rs),'max_reserved':max(r['tokens']+c['limits']['output']+p.RESERVE for c,r in zip(m['cells'],rs)),
        'phase_counts':{phase:{'n':len(a),'min':min(a),'max':max(a),'sum':sum(a)} for phase in ('forecast','primary','repeat') for a in [[r['tokens'] for r,c in zip(rs,m['cells']) if c['phase']==phase]]},
        'model_generation_calls':0,'ibm_jobs':0,'actual_pc':{'A':'NOT_RUN','B':'NOT_RUN','C':'NOT_RUN'}}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--parent',type=P,default=P('numeric14_manifest.json'));ap.add_argument('--manifest',type=P,default=P('numeric16_manifest.json'));ap.add_argument('--build',action='store_true');ap.add_argument('--out',type=P);ap.add_argument('--runtime-archive',type=P);ap.add_argument('--model-dir',type=P);args=ap.parse_args()
    old=p.load_manifest(args.parent)
    if args.build:
        p.save(args.manifest,build(old));return
    demand(p.file_sha(args.manifest)==FROZEN,'frozen candidate hash drift');m=p.strict(args.manifest.read_bytes());verify(old,m)
    if args.out is None:return
    demand(args.runtime_archive is not None and args.model_dir is not None,'pinned local paths required; no inference transport')
    p.MANIFEST=p.file_sha(args.manifest)
    p.actual(m,args.out,args.runtime_archive,args.model_dir)
    rs=[p.strict((args.out/(c['cell_id']+'.receipt.json')).read_bytes()) for c in m['cells']]
    result=audit_tokens(m,rs);p.save(args.out/'numeric16_gate.json',result)
    # A completed measurement with a mismatch is recorded, not mistaken for readiness.
    print(result['status'],result['matched_templates'],'/16')
if __name__=='__main__':main()
