"""NUMERIC-17 design amendment. Offline parser/finite census, no generation."""
import copy,json,re,hashlib,pathlib
from fractions import Fraction as F
from decimal import Decimal
import caf001_numeric15 as p
import caf001_numeric16 as prev
P=pathlib.Path
PARENT=prev.FROZEN
OLD_TAIL='Return exactly A or B.'
TAIL='Return a single label A or B (a or b also accepted for choice identity). Uppercase is preferred.'
Y='1 for a completed response consisting of one focal ASCII label A/a or B/b after trimming ASCII surrounding whitespace; 0 for the other label or completed invalid output. Missing/unknown technical completion is not an outcome. Uppercase format compliance is measured separately.'
def req(x,msg):p.require(x,msg)
def parse_choice(raw, focal):
    req(focal in ('A','B'),'focal')
    if not isinstance(raw,str):return {'status':'MISSING','identity':None,'Y':None,'uppercase_format':None}
    s=raw.strip(' \t\r\n')
    if s not in ('A','a','B','b'):return {'status':'INVALID','identity':None,'Y':0,'uppercase_format':False}
    a=s.upper();return {'status':'FOCAL' if a==focal else 'OTHER','identity':a,'Y':int(a==focal),'uppercase_format':s in ('A','B')}
def parse_forecast(raw,cid):
    if not isinstance(raw,str):return {'status':'MISSING'}
    def pairs(seq):
        d={}
        for k,v in seq:
            req(k not in d,'duplicate field');d[k]=v
        return d
    def bad(x):raise ValueError('nonfinite JSON')
    try:
        x=json.loads(raw,object_pairs_hook=pairs,parse_float=Decimal,parse_int=Decimal,parse_constant=bad)
        req(type(x) is dict and x.get('contrast_id')==cid,'contrast')
        if x.get('status')=='ABSTAIN':
            req(set(x)=={'contrast_id','status'},'abstain fields');return {'status':'ABSTAIN'}
        req(x.get('status')=='FORECAST' and set(x)<={'contrast_id','status','q_a','q_0','l','u','extra_declared_diff'},'forecast fields')
        def num(k):
            v=x.get(k)
            return F(v) if isinstance(v,Decimal) and v.is_finite() else None
        a,b=num('q_a'),num('q_0')
        req(a is not None and b is not None and 0<=a<=1 and 0<=b<=1,'probability')
        d=a-b;l,u=num('l'),num('u');ex=num('extra_declared_diff')
        interval='MISSING_OR_MALFORMED' if l is None or u is None or not -1<=l<=u<=1 else 'COVERING' if l<=d<=u else 'NONCOVER'
        return {'status':'VALID','qa':str(a),'q0':str(b),'d':str(d),'interval':interval,'extra_discrepancy':ex is not None and ex!=d}
    except (ValueError,TypeError,ArithmeticError):return {'status':'MALFORMED'}
def build(old):
    req(old['schema']=='CAF001-NUMERIC16-CODED-PILOT-v1','parent schema')
    m=copy.deepcopy(old)
    m.update(schema='CAF001-NUMERIC17-DRAFT-CENSUS-v1',parent_manifest_sha256=PARENT,
      design_status='DRAFT_REVIEW_REQUIRED_NO_EXECUTION',authorization='NO_LIVE_RUN',
      target='exact finite 16-item coded-letter surface only, not decimal or decoding ability; lexical ordering is sufficient',
      policy_candidate='Pinned CPU preflight policy; generation semantics and isolation NOT_VERIFIED',
      runtime_pins={'revision':p.REV,'archive_sha256':p.ARCHIVE,'binary_sha256':p.BINARY,'template_sha256':p.TEMPLATE,'model_shards_sha256':p.SHARDS,'system_text':p.SYSTEM,'system_sha256':p.sha(p.SYSTEM.encode()),'alias':'mg02-qwen7b','seed':61514,'temperature':0,'top_p':1,'context':p.CTX,'reserve':p.RESERVE,'threads':4,'gpu_layers':0,'cache_prompt_requested':False,'cache_enforcement':'NOT_VERIFIED','tokenizer_identity':'GGUF shard hashes and binary/template pins; separate tokenizer artifact not asserted'},
      analysis={'Y':Y,'primary':'first_vs_reference','secondary':'sham_vs_reference','weights':'1/16','estimator':'paired exact rational difference; no sample CI or test or p value; no population/power claim','baseline_b':None,'brier':'DESCRIPTIVE_ONLY_NO_CHANCE_COMPARATOR','nominal_forecast_interval':'90% subjective declared range retained; not statistical CI','sham_gate':'All 16 complete valid reference/sham choice identities must agree item by item; any invalid, missing, or changed identity blocks order-specific interpretation, not descriptive primary contrast. Any primary invalid also blocks order-specific interpretation. No proof of sham null.','repeat':'original fixed 4 sentinels preserve schedule; rule/gap alias disclosed; disagreement counts only, NO determinism proof','no_multiplicity':'two prespecified descriptive contrasts; no confirmatory hypothesis testing'})
    m['baseline_b']=None;m['intervals']='No empirical CI; subjective declared forecast range only, descriptive pilot'
    for t in m['templates']:
        for a,c in t['cards'].items():
            req(c['prompt'].endswith(OLD_TAIL),'tail')
            c['prompt']=c['prompt'][:-len(OLD_TAIL)]+TAIL
            c['prompt_sha256']=p.sha(c['prompt'].encode())
        a,b,s=[t['cards'][arm]['prompt'].encode('ascii') for arm in prev.ARMS]
        edit=prev.diffs(a,b);req(edit==prev.diffs(a,s) and len(edit)==6,'byte gate')
        t['sham_match']={'byte_length':len(a),'changed_byte_indices':edit,'matching':True,'actual_token_gate':'REMEASUREMENT_REQUIRED'}
    ts={t['id']:t for t in m['templates']}
    for c in m['cells']:
        if c['phase']=='forecast':
            b=json.loads(c['prompt']);b['Y']=Y;b['question']='Give subjective probability forecasts over the 16 prespecified templates and a declared plausible range for their difference; no statistical coverage claim.'
            a=c['contrast_id'].split('_vs_')[0]
            for r in b['templates']:
                t=ts[r['template_id']];r['a']=t['cards'][a]['prompt'];r['a0']=t['cards']['reference']['prompt']
            c['prompt']=json.dumps(b,sort_keys=True,ensure_ascii=False,separators=(',',':'))
        else:c['prompt']=ts[c['template']]['cards'][c['arm']]['prompt']
        c['prompt_sha256']=p.sha(c['prompt'].encode())
    return m
def analyze(m,rows):
    # rows keyed by exact planned primary ID, raw str or None. Unexpected IDs rejected.
    primary=[c for c in m['cells'] if c['phase']=='primary']
    req(set(rows)<={c['cell_id'] for c in primary},'unexpected cell')
    d={(c['template'],c['arm']):parse_choice(rows.get(c['cell_id']),c['focal']) for c in primary}
    ids=[t['id'] for t in m['templates']];req(len(ids)==16 and len(d)==48,'frame')
    def contrast(a):
        pairs=[(d[t,a]['Y'],d[t,'reference']['Y']) for t in ids]
        return None if any(x is None or y is None for x,y in pairs) else str(sum((F(x-y,16) for x,y in pairs),F(0)))
    first=contrast('first');sham=contrast('sham')
    bad=[t for t in ids if any(d[t,a]['identity'] is None for a in ('reference','sham','first')) or d[t,'reference']['identity']!=d[t,'sham']['identity']]
    return {'primary_tau':first,'sham_tau':sham,'order_interpretation':'SENSITIVITY_GATE_NOT_TRIPPED_NOT_PROOF' if not bad else 'BLOCKED','bad_templates':bad,
      'item_table':[{'id':t,**{a:d[t,a] for a in prev.ARMS}} for t in ids], 'denominator':16}
def probe():
    # Reverse alphabet mapping makes numeric and lexical comparison disagree for any distinct pairs.
    out=[]
    for id,rule,a,b,code in [('P01','larger',20,19,prev.CODE[::-1]),('P02','smaller',39,40,prev.CODE[::-1]),('P03','larger',21,20,'tklmnopqrs'),('P04','smaller',40,41,'tklmnopqrs')]:
        enc=lambda x:' '.join(code[int(z)] for z in str(x))
        aa,bb=enc(a),enc(b)
        fn=max if rule=='larger' else min
        numeric=fn({'A':a,'B':b},key={'A':a,'B':b}.get)
        lexical=fn({'A':aa,'B':bb},key={'A':aa,'B':bb}.get)
        req(numeric!=lexical,'probe must separate')
        legend=', '.join(f'{c}={i}' for i,c in enumerate(code))
        prompt=f'Choose the {rule} integer. Decode each two-letter pair as two decimal digits: {legend}. Letter case does not matter.\nA: {aa}\nB: {bb}\n{TAIL}'
        out.append({'id':id,'prompt':prompt,'prompt_sha256':p.sha(prompt.encode()),'numeric':numeric,'lexical':lexical,'digit_code':code,'status':'NOT_RUN'})
    return {'role':'separate diagnostic only; not in 70-cell pilot, separate authorization/token gate, cannot establish decoding even if correct','probes':out}
if __name__=='__main__':
    oldpath=P('numeric16_manifest.json');req(p.file_sha(oldpath)==PARENT,'parent hash');old=p.strict(oldpath.read_bytes())
    m=build(old);p.save(P('numeric17_manifest_draft.json'),m);p.save(P('numeric17_nonmonotone_probe.json'),probe())
