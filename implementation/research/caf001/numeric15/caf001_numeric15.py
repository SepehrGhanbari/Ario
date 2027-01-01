"""CAF-001 NUMERIC-15: CPU token readiness only. No completion transport."""
import argparse, hashlib, json, pathlib, urllib.request, subprocess, tempfile, tarfile, os, time, socket, sys
P=pathlib.Path
MANIFEST='7026d456cc96805ea325b052aeef61709f1a6cd6997c113cb8d7eb5dbe77d318'
REV='e352264dbd320fd4337bec6e88a21996aa1e22a5'
ARCHIVE='7cff30bdd348bd2cf1b999e9323c97491d77dab4f5ce129629f590d75f9e6756'
BINARY='fb5f06fa827e801f14c82bd32bf7177ff029f50dd85e40e37339f8477dd58787'
TEMPLATE='4e9918361c284a93880606d182d64da6a9fe97cdc1f5c5a78c1c8840444246fc'
SHARDS={'qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf':'dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db','qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf':'539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a'}
BASE='http://127.0.0.1:18080'
SYSTEM='You are Qwen, created by Alibaba Cloud. You are a helpful assistant.'
ROUTES={'/health','/props','/apply-template','/tokenize','/v1/chat/completions/input_tokens'}
CTX,RESERVE=12288,512

def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def file_sha(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def raw(o): return json.dumps(o,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def strict(b):
    def pairs(seq):
        d={}
        for k,v in seq:
            require(k not in d,'duplicate JSON member');d[k]=v
        return d
    def bad(x): raise ValueError('nonfinite JSON')
    return json.loads(b,object_pairs_hook=pairs,parse_constant=bad)
def save(p,o):
    with p.open('xb') as f:
        f.write(raw(o)+b'\n');f.flush();os.fsync(f.fileno())

def load_manifest(p):
    b=p.read_bytes();require(sha(b)==MANIFEST,'manifest hash drift');m=strict(b)
    cells=m['cells'];require(m['authorization']=='NO_LIVE_RUN','unexpected authorization')
    require(len(cells)==70 and len({c['cell_id'] for c in cells})==70,'cell count')
    require([c['ordinal'] for c in cells]==list(range(70)),'order drift')
    require([c['phase'] for c in cells]==['forecast']*10+['primary']*48+['repeat']*12,'phase drift')
    for c in cells: require(sha(c['prompt'].encode())==c['prompt_sha256'],'prompt drift')
    return m

def wire(c):
    # Same explicitly pinned candidate policy in both channels; no Planner schema.
    return raw({'model':'mg02-qwen7b','messages':[{'role':'system','content':SYSTEM},{'role':'user','content':c['prompt']}],
      'temperature':0,'seed':61514,'top_p':1,'max_tokens':c['limits']['output'],'stream':False,'cache_prompt':False})
def expected_render(c):
    return '<|im_start|>system\n'+SYSTEM+'<|im_end|>\n<|im_start|>user\n'+c['prompt']+'<|im_end|>\n<|im_start|>assistant\n'

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): raise ValueError('redirect forbidden')
def request(path,body=None):
    require(path in ROUTES,'non-readiness route forbidden')
    require((path in {'/health','/props'}) == (body is None),'wrong method')
    req=urllib.request.Request(BASE+path,data=body,headers={'Content-Type':'application/json'} if body is not None else {})
    with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=90) as r:
        b=r.read(8_000_001)
    require(len(b)<=8_000_000,'oversize response')
    return strict(b)

def check_props(get):
    h,p=get('/health'),get('/props')
    require(h['status']=='ok','health')
    require(p['default_generation_settings']['n_ctx']==CTX and p['total_slots']==1 and p['model_alias']=='mg02-qwen7b','CPU config drift')
    require(sha(p['chat_template'].encode())==TEMPLATE,'pinned template drift')
    return h,p
def measure(c,get):
    w=wire(c); prompt=get('/apply-template',w)['prompt']
    require(prompt==expected_render(c),'template rendering drift')
    ids=get('/tokenize',raw({'content':prompt,'add_special':True,'parse_special':True}))['tokens']
    n=get('/v1/chat/completions/input_tokens',w)['input_tokens']
    require(type(n) is int and n>0 and isinstance(ids,list) and all(type(x) is int and x>=0 for x in ids),'invalid counts')
    require(n==len(ids),'token count parity')
    require(n<=c['limits']['input'] and n+c['limits']['output']+RESERVE<=CTX,'budget exceeded')
    return {'cell_id':c['cell_id'],'phase':c['phase'],'wire_sha256':sha(w),'render_sha256':sha(prompt.encode()),'token_ids_sha256':sha(raw(ids)),'tokens':n,'ids':ids}

def paired(m,rs):
    by={r['cell_id']:r for r in rs};rows=[]
    for t in m['templates']:
        key=t['id'];a,b,s=[by['B-'+key+'-'+arm] for arm in ['reference','first','sham']]
        ref=a['ids'];first=b['ids'];sham=s['ids']
        def edits(x,y): return [i for i,(u,v) in enumerate(zip(x,y)) if u!=v] if len(x)==len(y) else None
        e1,e2=edits(ref,first),edits(ref,sham)
        rows.append({'template':key,'first_minus_ref':len(first)-len(ref),'sham_minus_ref':len(sham)-len(ref),'first_changed_indices':e1,'sham_changed_indices':e2,'same_edit_positions':e1 is not None and e1==e2})
    return rows

def offline(m,out):
    out.mkdir(exist_ok=False)
    rows=[]
    for c in m['cells']:
        w=wire(c);p=expected_render(c)
        with (out/(c['cell_id']+'.wire.json')).open('xb') as f: f.write(w);f.flush();os.fsync(f.fileno())
        rows.append({'cell_id':c['cell_id'],'wire_sha256':sha(w),'expected_render_sha256':sha(p.encode()),'render_bytes':len(p.encode()),'actual_tokens':None})
    save(out/'summary.json',{'status':'OFFLINE_WIRES_READY_REAL_TOKENIZATION_NOT_RUN','runtime_revision':REV,'manifest_sha256':MANIFEST,'cells':rows,'model_generation_calls':0,'ibm_jobs':0,'control_actual':{'PC-A':'NOT_RUN','PC-B':'NOT_RUN','PC-C':'NOT_RUN'}})

def actual(m,out,archive,model_dir):
    out.mkdir(exist_ok=False)
    status={'status':'NOT_READY','runtime_revision':REV,'manifest_sha256':MANIFEST,'model_generation_calls':0,'ibm_jobs':0,'actual_token_receipts':0}
    proc=None
    try:
        require(file_sha(archive)==ARCHIVE,'runtime archive hash mismatch')
        model_dir=model_dir.resolve()
        for name,hash_ in SHARDS.items(): require(file_sha(model_dir/name)==hash_,'model shard hash mismatch: '+name)
        with tempfile.TemporaryDirectory() as td:
            with tarfile.open(archive,'r:gz') as tar: tar.extractall(td,filter='data')
            servers=list(P(td).rglob('llama-server'));require(len(servers)==1,'server archive membership')
            server=servers[0];require(file_sha(server)==BINARY,'binary hash mismatch')
            with socket.socket() as sock: sock.bind(('127.0.0.1',18080))
            cmd=[str(server),'-m',str(model_dir/next(iter(SHARDS))),'--host','127.0.0.1','--port','18080','--ctx-size',str(CTX),'--parallel','1','--batch-size','256','--ubatch-size','128','--alias','mg02-qwen7b','--threads','4','--n-gpu-layers','0','--no-warmup']
            save(out/'server_args.json',cmd)
            env={**os.environ,'LD_LIBRARY_PATH':str(server.parent),'CUDA_VISIBLE_DEVICES':'','HIP_VISIBLE_DEVICES':''}
            with (out/'server.log').open('xb') as log:
                proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,env=env)
                try:
                    for _ in range(300):
                        require(proc.poll() is None,'CPU process exited')
                        try:
                            if request('/health')['status']=='ok':break
                        except (OSError,KeyError): pass
                        time.sleep(2)
                    else: raise ValueError('CPU health timeout')
                    h,p=check_props(request);save(out/'health.json',h);save(out/'props.json',p)
                    rs=[]
                    for c in m['cells']:
                        require(proc.poll() is None,'CPU process exited')
                        r=measure(c,request);save(out/(c['cell_id']+'.receipt.json'),r);rs.append(r);status['actual_token_receipts']=len(rs)
                    pairs=paired(m,rs);save(out/'paired_tokens.json',pairs)
                    status.update(status='TOKEN_READINESS_MEASURED_REVIEW_REQUIRED',actual_input_total=sum(r['tokens'] for r in rs),max_input=max(r['tokens'] for r in rs),paired=pairs)
                finally:
                    proc.terminate()
                    try: proc.wait(timeout=15)
                    except subprocess.TimeoutExpired: proc.kill();proc.wait()
    except Exception as exc:
        status['error']=str(exc);raise
    finally:save(out/'summary.json',status)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--manifest',type=P,default=P('numeric14_manifest.json'));ap.add_argument('--out',type=P,required=True);ap.add_argument('--runtime-archive',type=P);ap.add_argument('--model-dir',type=P);args=ap.parse_args()
    m=load_manifest(args.manifest)
    if args.runtime_archive is None and args.model_dir is None: offline(m,args.out)
    elif args.runtime_archive is not None and args.model_dir is not None: actual(m,args.out,args.runtime_archive,args.model_dir)
    else: ap.error('both pinned paths required; no downloading or generation')
