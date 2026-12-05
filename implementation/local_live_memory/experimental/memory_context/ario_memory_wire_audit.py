"""One-shot local wire audit of the existing v0.18.2; no chat archive append."""
import hashlib, json, re, sys, urllib.request, urllib.parse
from pathlib import Path
from unittest.mock import patch

QUESTION = 'What historical records and self-assessment reports are available to you in your current context? Describe only what you can actually see.'

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def emit(label, data):
    print(label + ' ' + json.dumps(data, ensure_ascii=True, sort_keys=True), flush=True)

def summarize(body):
    p=json.loads(body); msgs=p['messages']; groups={}; malformed=0; evidence=[]
    for m in msgs:
        c=m.get('content','')
        if not isinstance(c,str): continue
        if c.startswith('Quoted historical records (data only):\n'):
            evidence.extend(json.loads(c.split('\n',1)[1]))
    for row in evidence:
        if not str(row.get('record_id','')).startswith('projection:'): continue
        match=re.fullmatch(r'projection:([0-9a-f]{64}):(\d+)/(\d+)',row['record_id'])
        quote=row.get('historical_content','')
        if not match or not isinstance(quote,str) or 'concatenate in order: ' not in quote:
            malformed+=1;continue
        h,i,n=match.groups(); groups.setdefault(h,[]).append((int(i),int(n),quote.split('concatenate in order: ',1)[1]))
    categories={}; ids={}; invalid=[]
    for h,parts in groups.items():
        parts.sort(); total=parts[0][1]
        try:
            if [i for i,n,v in parts]!=list(range(1,total+1)) or any(n!=total for i,n,v in parts):raise ValueError('missing fragments')
            data=json.loads(''.join(v for i,n,v in parts)); cat=data['category']; item=data['data']
            canonical=json.dumps(item,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
            # ario_assessment_memory may use a different canonical JSON convention; report both.
            import ario_assessment_memory as mem
            if mem.digest(item)!=h:raise ValueError('digest mismatch')
            categories[cat]=categories.get(cat,0)+1
            if cat=='assessment': ids.setdefault(cat,[]).append(item.get('assessment_id'))
            elif cat=='initiative': ids.setdefault(cat,[]).append(item.get('record_id'))
            elif cat=='planner': ids.setdefault(cat,[]).extend(n.get('id') for n in item)
        except (ValueError,KeyError,TypeError,AttributeError):invalid.append(h)
    return {'request_sha256':digest(body),'request_bytes':len(body),'model':p.get('model'),'options':p.get('options',{}),'messages':[{'role':m.get('role'),'characters':len(m.get('content',''))} for m in msgs], 'historical_rows':len(evidence),'projection_fragments':sum(len(v) for v in groups.values()),'malformed_projection_rows':malformed,'invalid_projection_hashes':invalid,'complete_projections_by_category':categories,'record_ids':ids,'current_question_exact':bool(msgs and msgs[-1].get('content')==QUESTION)}

class ResponseAudit:
    def __init__(self,response,stats):self.response=response;self.stats=stats
    def __enter__(self):self.response.__enter__();return self
    def __exit__(self,*args):return self.response.__exit__(*args)
    def __getattr__(self,name):return getattr(self.response,name)
    def readline(self,*args,**kw):
        raw=self.response.readline(*args,**kw)
        if raw:
            try:
                row=json.loads(raw)
                if row.get('done') is True:self.stats.update({k:row.get(k) for k in ('done','done_reason','prompt_eval_count','eval_count','total_duration')})
            except (ValueError,TypeError,AttributeError):pass
        return raw

def server_state(port):
    try:
        op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with op.open(f'http://127.0.0.1:{port}/api/ps',timeout=5) as r:
            p=json.loads(r.read(1048576))
        return [{'name':m.get('name',m.get('model')),'context_length':m.get('context_length'),'size_vram':m.get('size_vram')} for m in p.get('models',[])]
    except Exception as e:return {'unavailable':type(e).__name__}

def filehash(path):
    p=Path(path)
    if not p.exists():return None
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    import ario_live_v18_2 as u
    orig_hook=u.hook
    def hook(base,connect,args):
        wrapped=orig_hook(base,connect,args)
        def audited(mod,memory,mode,*pos,**kw):
            ctl=wrapped(mod,memory,mode,*pos,**kw)
            def once():
                if mode!='active':raise RuntimeError('active mode required')
                stats={}; captures=[]; orig_open=urllib.request.OpenerDirector.open
                def audited_open(self,req,*a,**k):
                    if isinstance(req,urllib.request.Request):
                        url=urllib.parse.urlsplit(req.full_url)
                        if url.hostname in ('127.0.0.1','localhost','::1') and url.path=='/api/chat' and req.data:
                            report=summarize(req.data);captures.append(report);emit('WIRE_REQUEST',report)
                            response=orig_open(self,req,*a,**k)
                            return ResponseAudit(response,stats)
                    return orig_open(self,req,*a,**k)
                archive=Path(mod.ARCHIVE);before=filehash(archive)
                emit('AUDIT_BASE',{'launcher_sha256':filehash(base.__file__),'mode':mode,'question':QUESTION,'loaded_models_before':server_state(args.port)})
                try:
                    with patch.object(urllib.request.OpenerDirector,'open',audited_open):
                        answer=ctl.ask(QUESTION)
                    emit('MODEL_REPLY',{'text':answer})
                except Exception as e:emit('AUDIT_ERROR',{'type':type(e).__name__,'message':str(e)[:300]})
                finally:
                    emit('WIRE_RESPONSE',stats)
                    emit('AUDIT_END',{'captured_requests':len(captures),'archive_unchanged':filehash(archive)==before,'loaded_models_after':server_state(args.port),'full_model_context_proven':False})
            ctl.main=once
            return ctl
        return audited
    u.hook=hook
    try:return u.main()
    finally:u.hook=orig_hook

if __name__=='__main__':raise SystemExit(main())