"""Token-only remeasurement of the exact R17 draft, not generation readiness."""
import argparse, collections, pathlib
import caf001_numeric17 as draft
import caf001_numeric16 as prev
import caf001_numeric15 as p
P=pathlib.Path
FROZEN='f0e197b875dfd76e7f4061225321d8e8ee326f187630d869056465981c603e6a'
PARENT=prev.FROZEN
def verify_manifest(parent,manifest):
    p.require(p.file_sha(parent)==PARENT,'parent hash drift')
    p.require(p.file_sha(manifest)==FROZEN,'draft hash drift')
    old=p.strict(parent.read_bytes());m=p.strict(manifest.read_bytes())
    p.require(m==draft.build(old),'draft not exact builder result')
    p.require(m['authorization']=='NO_LIVE_RUN' and m['no_IBM'] is True,'authorization drift')
    p.require(len(m['cells'])==70 and len({c['cell_id'] for c in m['cells']})==70,'cell count')
    p.require([c['ordinal'] for c in m['cells']]==list(range(70)),'ordinal')
    p.require([c['cell_id'] for c in m['cells']]==[c['cell_id'] for c in old['cells']],'schedule drift')
    p.require(m['runtime_pins']['system_text']==p.SYSTEM and m['runtime_pins']['binary_sha256']==p.BINARY and m['runtime_pins']['template_sha256']==p.TEMPLATE and m['runtime_pins']['model_shards_sha256']==p.SHARDS,'runtime pins drift')
    for t in m['templates']:
        a,b,s=[t['cards'][arm]['prompt'].encode('ascii') for arm in prev.ARMS]
        p.require(prev.diffs(a,b)==prev.diffs(a,s) and len(prev.diffs(a,b))==6,'byte edit gate')
    return m
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--parent',type=P,default=P('numeric16_manifest.json'));ap.add_argument('--manifest',type=P,default=P('numeric17_manifest_draft.json'));ap.add_argument('--out',type=P);ap.add_argument('--runtime-archive',type=P);ap.add_argument('--model-dir',type=P);args=ap.parse_args()
    m=verify_manifest(args.parent,args.manifest)
    if args.out is None:
        print('Exact R17 draft, 70 cells and 16 byte-matched triples verified; tokenization not run');return
    p.require(args.runtime_archive is not None and args.model_dir is not None,'pinned CPU artifacts required')
    # Record every call through the existing allowlisted client (not a packet capture).
    old_request=p.request;events=[]
    def audited(path,body=None):
        p.require(path in p.ROUTES,'non-preflight route')
        ev={'method':'GET' if body is None else 'POST','route':path,'request_sha256':p.sha(body) if body is not None else None}
        try:
            r=old_request(path,body);ev['status']='OK';ev['response_sha256']=p.sha(p.raw(r));return r
        except Exception as e:
            ev['status']='ERROR';ev['error_type']=type(e).__name__;raise
        finally:events.append(ev)
    p.MANIFEST=FROZEN;p.request=audited
    try:
        p.actual(m,args.out,args.runtime_archive,args.model_dir)
        rs=[p.strict((args.out/(c['cell_id']+'.receipt.json')).read_bytes()) for c in m['cells']]
        result=prev.audit_tokens(m,rs)
        # No phase change: actual PC requirements and counterexample probes remain unexecuted.
        result.update(manifest_sha256=FROZEN,parent_manifest_sha256=PARENT,scope='70 registered draft cells only; 4 separate probes NOT_RUN',scientific_readiness='LIVE_NOT_READY',authorization='NO_LIVE_RUN')
        p.save(args.out/'numeric17_gate.json',result)
        print(result['status'],result['matched_templates'],'/16')
    finally:
        p.request=old_request
        if args.out.is_dir():p.save(args.out/'numeric17_http_audit.json',{'scope':'instrumented client only, not independent packet capture','events':events,'route_counts':dict(collections.Counter(x['route'] for x in events))})
if __name__=='__main__':main()
