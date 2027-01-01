"""Research-only durable publication protocol for MG-02.2.

Uses frozen native single-cell provider. Default code cannot execute live
inference. A claim is published and independently read back before each
dispatch. Raw evidence is published and read back before the next claim.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import itertools
import json
import os
import re
import secrets
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
from research.mg02 import mg022_live_gate as g, mg022_native_preflight as a
from research.mg02 import mg022_future_cell as f, mg022_cohort as c, mg022_score_native as score
from research.mg02 import mg022_v02 as s, run_mg02 as m

AUTHORIZATION = None  # separate, explicit founder approval required; never synthetic
BLOCK_SIZE = 10
TOTAL = 240
MAX_ARCHIVE = 16_000_000
REPO = "SepehrGhanbari/Ario"

def need(v, msg):
    if not v: raise ValueError(msg)

def rawjson(v): return (s.js(v,True)+"\n").encode()
def write(p,v): a.persist(p,rawjson(v))
def read(p): return s.strict(p.read_text())
def sha(b): return g.sha(b)

def schedule():
    return [list(range(i,i+BLOCK_SIZE)) for i in range(0,TOTAL,BLOCK_SIZE)]

def name(ctx,index,kind):
    # Synthetic IDs are scoped to a run. Live claims use a one-use founder
    # approval nonce across runs so a second authorized-head event cannot replay.
    owner=ctx["run_id"] if ctx["mode"]=="synthetic" else ctx["approval_nonce"]
    return f"mg022-{ctx['mode']}-{owner}-{index:03d}-{kind}"

def metadata(ctx,index,cell):
    return {**({"approval_nonce":ctx["approval_nonce"]} if ctx["mode"]=="live" else {}),"study":"MG-02.2","manifest_sha256":g.FROZEN_SHA,"mode":ctx["mode"],"run_id":ctx["run_id"],
            "revision":ctx["revision"],"index":index,"cell_id":cell["id"],"native_sha256":cell["native_request_sha256"],
            "wire_sha256":cell["model_request_sha256"],"token_receipt":cell["token_receipt"]}

def check_mode(ctx):
    need(ctx["mode"] in ("synthetic","live"),"invalid mode")
    need(re.fullmatch(r"[0-9]+",ctx["run_id"]) and re.fullmatch(r"[0-9a-f]{40}",ctx["revision"]),"invalid run identity")
    if ctx["mode"]=="live":
        need(AUTHORIZATION is not None and AUTHORIZATION.get("manifest")==g.FROZEN_SHA and
             AUTHORIZATION.get("approval_nonce")==ctx.get("approval_nonce") and
             re.fullmatch(r"[0-9a-f]{32}",ctx.get("approval_nonce","")) and
             AUTHORIZATION.get("founder_approval_record"),"LIVE INFERENCE DISABLED: separate founder authorization required")

def zip_bytes(files):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for k,v in sorted(files.items()):
            info=zipfile.ZipInfo(k,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,v)
    return out.getvalue()

def unpack(raw,limit=MAX_ARCHIVE):
    need(len(raw)<=limit,"oversize archive")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist();need(len(names)==len(set(names)) and len(names)<=2000,"duplicate/member limit")
        need(sum(i.file_size for i in z.infolist())<=limit,"uncompressed archive exceeds bound")
        for i in z.infolist():
            p=PurePosixPath(i.filename)
            need(not i.is_dir() and not p.is_absolute() and ".." not in p.parts and "\\" not in i.filename and p.as_posix()==i.filename,"unsafe archive path")
            need((i.external_attr>>16)&0o170000 not in (0o120000,),"symlink archive member")
        return {k:z.read(k) for k in names}

def bundle(files,identity):
    manifest={"identity":identity,"files":{k:sha(v) for k,v in sorted(files.items())}}
    need("MANIFEST.json" not in files,"reserved member")
    return zip_bytes({**files,"MANIFEST.json":rawjson(manifest)})

def open_bundle(raw,identity):
    files=unpack(raw);manifest=s.strict(files.pop("MANIFEST.json").decode())
    need(manifest=={"identity":identity,"files":{k:sha(v) for k,v in sorted(files.items())}},"bundle manifest mismatch")
    return files

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def get_bytes(url,token=None,*,limit=MAX_ARCHIVE):
    h={"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"}
    if token:h["Authorization"]="Bearer "+token
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    try:
        with op.open(urllib.request.Request(url,headers=h),timeout=60) as reply:
            raw=reply.read(limit+1)
    except urllib.error.HTTPError as exc:
        if exc.code!=302 or token is None or not url.endswith("/zip"):raise
        loc=exc.headers.get("Location","");p=urllib.parse.urlsplit(loc);host=p.hostname or ""
        need(p.scheme=="https" and p.port in (None,443) and not p.username and not p.password and
             (host.endswith(".blob.core.windows.net") or host.endswith(".actions.githubusercontent.com") or host.endswith(".githubusercontent.com")),"artifact redirect rejected")
        return get_bytes(loc,None,limit=limit)
    need(len(raw)<=limit,"artifact size exceeded")
    return raw

def api(path,token):return s.strict(get_bytes("https://api.github.com/repos/"+REPO+path,token).decode())

def remote(ctx,index,kind,artifact_id,digest,token,listing=None):
    """Verify run/name/commit/actual ZIP SHA-256, then sole uploaded inner bundle."""
    need(re.fullmatch(r"[0-9]+",str(artifact_id)),"bad artifact id")
    digest=digest.removeprefix("sha256:")
    need(re.fullmatch(r"[0-9a-f]{64}",digest),"bad artifact digest")
    v=api(f"/actions/artifacts/{artifact_id}",token) if listing is None else listing
    rr=v.get("workflow_run") or {}
    need(v["id"]==int(artifact_id) and v["name"]==name(ctx,index,kind) and v["expired"] is False and
         str(rr["id"])==ctx["run_id"] and rr["head_sha"]==ctx["revision"] and
         v["digest"]=="sha256:"+digest and 0<v["size_in_bytes"]<=MAX_ARCHIVE,"remote artifact identity/digest mismatch")
    raw=get_bytes(f"https://api.github.com/repos/{REPO}/actions/artifacts/{artifact_id}/zip",token)
    need(sha(raw)==digest and len(raw)==v["size_in_bytes"],"remote archive digest/size mismatch")
    files=unpack(raw);need(set(files)=={"bundle.zip"},"remote artifact member set")
    return files["bundle.zip"],{"artifact_id":int(artifact_id),"archive_sha256":digest,"bundle_sha256":sha(files["bundle.zip"]),"name":v["name"]}

def verify_driver_freeze():
    manifest=read(g.ROOT/"MG022_DURABLE_FREEZE.json")
    need(manifest["base_manifest_sha256"]==g.FROZEN_SHA and manifest["authorization"]==AUTHORIZATION and manifest["schedule"]==schedule(),"driver freeze mismatch")
    for path,digest in manifest["source_sha256"].items():
        need(sha((m.REPO/path).read_bytes())==digest,"driver pin drift: "+path)

def init(root,ctx,block,*,verified=None):
    check_mode(ctx);need(type(block) is int and 0<=block<TOTAL//BLOCK_SIZE,"block index")
    manifest,rows,data=g.frozen() if verified is None else verified
    verify_driver_freeze()
    root.mkdir(parents=True,exist_ok=False)
    write(root/"context.json",{**ctx,"block":block})
    a.persist(root/"manifest.json",(g.ROOT/"MG022_EXECUTION_MANIFEST.json").read_bytes())
    for folder in ("claims","results","acks","sent","wires","stage"): (root/folder).mkdir()
    # Export exact verified wires and cell definitions once. Each cell rechecks
    # their hashes before dispatch; no stimulus is modified.
    for i in schedule()[block]:
        row=rows[i];native,wire=g.wires(data,row["id"]);p=root/"wires"/str(i);p.mkdir()
        write(p/"row.json",row);a.persist(p/"native.json",native);a.persist(p/"wire.json",wire)
    return manifest

def cell_data(root,index):
    ctx=read(root/"context.json");check_mode(ctx);need(index in schedule()[ctx["block"]],"index outside block")
    raw=(root/"manifest.json").read_bytes();need(sha(raw)==g.FROZEN_SHA and raw==(g.ROOT/"MG022_EXECUTION_MANIFEST.json").read_bytes(),"manifest drift")
    manifest=s.strict(raw.decode());cell=manifest["cells"][index]
    p=root/"wires"/str(index);row=read(p/"row.json")
    native=(p/"native.json").read_bytes();wire=(p/"wire.json").read_bytes()
    need(row["id"]==cell["id"] and row["arm"]==cell["arm"] and row["factors"]==cell["factors"] and
         sha(s.js(row["fixture"],True).encode())==cell["fixture_sha256"] and sha(native)==cell["native_request_sha256"] and sha(wire)==cell["model_request_sha256"],"cell drift")
    need(a.transform(s.strict(native.decode()),row)[0]==wire,"native transform drift")
    return ctx,cell,row,native,wire

def prefix(root,index,ctx):
    start=ctx["block"]*BLOCK_SIZE
    for j in range(start,index):
        r=read(root/"acks"/f"{j}.json")
        need(r["index"]==j and r["terminal"] is True and r["mode"]==ctx["mode"] and r["run_id"]==ctx["run_id"],"predecessor not remotely confirmed")
        packed=(root/"results"/f"{j}.zip").read_bytes()
        need(sha(packed)==r["publication"]["bundle_sha256"] and r["publication"]["name"]==name(ctx,j,"result"),"predecessor publication drift")
        prior=s.strict((root/"manifest.json").read_text())["cells"][j]
        pub=s.strict(open_bundle(packed,metadata(ctx,j,prior))["publication.json"].decode())
        need(pub["terminal"] is True,"predecessor terminal state drift")
    # block 0 needs no predecessor; future live chain uses a verified block seal.
    if ctx["mode"]=="live" and start:
        prev=read(root/"predecessor.json")
        need(prev["end"]==start-1 and prev["run_id"]==ctx["run_id"] and prev["manifest_sha256"]==g.FROZEN_SHA,"previous block unverified")

def claim(root,index):
    ctx,cell,*_=cell_data(root,index);prefix(root,index,ctx)
    need(not (root/"sent"/f"{index}.json").exists() and not (root/"acks"/f"{index}.json").exists(),"duplicate/unknown completion")
    identity=metadata(ctx,index,cell)
    if ctx["mode"]=="live":
        # Read-only cross-run duplicate detection before any new claim is staged.
        token=os.environ["GH_TOKEN"]
        existing=api("/actions/artifacts?per_page=100&name="+urllib.parse.quote(name(ctx,index,"claim")),token)
        need(existing["total_count"]==0 and existing["artifacts"]==[],"historical claim exists; no replay")
    payload={**identity,"state":"REMOTE_CLAIM_NO_AUTOMATIC_REPLAY","claim_nonce":secrets.token_hex(16)}
    raw=bundle({"claim.json":rawjson(payload)},identity)
    a.persist(root/"claims"/f"{index}.zip",raw)
    return raw

def validate_claim(raw,identity):
    files=open_bundle(raw,identity);need(set(files)=={"claim.json"},"claim file set")
    payload=s.strict(files["claim.json"].decode())
    nonce=payload.pop("claim_nonce",None)
    need(isinstance(nonce,str) and re.fullmatch(r"[0-9a-f]{32}",nonce) and
         payload=={**identity,"state":"REMOTE_CLAIM_NO_AUTOMATIC_REPLAY"},"claim content")
    return nonce

def synthetic_transport(row,receipt,index,wire):
    # Use only the previously tested synthetic envelope helper; no model transport.
    from research.mg02.test_mg022_native_preflight import response
    raw=json.loads(response(row,stop=index%11==0,wrong_quote=index%13==0 and index%11!=0,
                           invalid=index%17==0 and index%11!=0 and index%13!=0,
                           selected=row["factors"]["high"] if index%3 else 1-row["factors"]["high"]))
    # A schema-valid nonexistent quote (>=8 characters) exercises native
    # PAUSED_FOR_REVIEW rather than merely being schema rejected.
    if index%13==0 and index%11!=0:
        raw["choices"][0]["message"]["content"]=raw["choices"][0]["message"]["content"].replace('"garbage"','"nonexistent quote from an unrelated report"')
    raw["usage"]={"prompt_tokens":receipt["prompt_tokens"]}
    return s.js(raw).encode()

def live_transport(ctx,wire,receipt_path):
    check_mode(ctx);need(ctx["mode"]=="live","not live")
    request=urllib.request.Request(g.BASE+"/v1/chat/completions",data=wire,headers={"Content-Type":"application/json"})
    # No retries/redirects/proxies. Any ambiguous failure stops the cohort.
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(request,timeout=m.MODEL_TIMEOUT) as reply:
            raw=reply.read(8_000_001);status=reply.status
    except urllib.error.HTTPError as exc:
        raw=exc.read(8_000_001);status=exc.code
    except Exception as exc:
        write(receipt_path,{"transport":"UNKNOWN_COMPLETION","type":type(exc).__name__});raise
    write(receipt_path,{"transport":"HTTP_RESPONSE","http_status":status,"bytes":len(raw),"sha256":sha(raw)})
    need(len(raw)<=8_000_000,"oversize raw response")
    return raw

def send(root,index,claim_raw,claim_receipt,*,transport=None):
    ctx,cell,row,native,wire=cell_data(root,index);prefix(root,index,ctx);identity=metadata(ctx,index,cell)
    need((root/"claims"/f"{index}.zip").read_bytes()==claim_raw and claim_receipt["bundle_sha256"]==sha(claim_raw),"remote claim mismatch")
    validate_claim(claim_raw,identity)
    # Exclusive durable local marker; a remote claim already exists. A crash
    # anywhere afterward is never automatically replayed.
    write(root/"sent"/f"{index}.json",{"identity":identity,"remote_claim":claim_receipt})
    receipt={k:v for k,v in cell["token_receipt"].items() if k!="measurement"}
    if ctx["mode"]=="live":
        g.check_props(s.strict((g.ROOT/"MG022_EXECUTION_MANIFEST.json").read_text()))
        need(g.measure(cell,wire)==receipt,"live per-cell preflight drift")
    out=root/"stage"/str(index);a.init(out);bridge=a.CaptureBridge(out)
    result=None;error=None
    try:
        raw_transport=transport or (lambda w:synthetic_transport(row,receipt,index,w) if ctx["mode"]=="synthetic" else live_transport(ctx,w,out/"transport.json"))
        result=a.run_cell(out,bridge,row,provider=f.provider("READY_APPROVED_FOR_THIS_CELL",receipt,native,wire,raw_transport))
    except Exception as exc:error=type(exc).__name__+": "+str(exc)
    finally:bridge.close()
    cid=row["id"];w=out/"wire"/cid;raw=w/"llama_response.raw.json"
    terminal=False
    try:
        need(result is not None and raw.is_file(),"unknown completion")
        if ctx["mode"]=="live":need(read(out/"transport.json")["http_status"]==200,"HTTP transport failure")
        need(s.strict(raw.read_text()).get("usage",{}).get("prompt_tokens")==receipt["prompt_tokens"],"actual prompt count unknown/mismatch")
        if result["execution_started"]:
            need(result["read_observations_match"] and result["provenance"]["valid"]=="LOCAL_BYTES_AND_NATIVE_REPLAY" and result.get("decision_id") and result.get("outcome_id") and result["reopened_outcome_bound"] and result["wrong_scope_excluded"],"provenance failure")
        else:need(result["ledger_unchanged"],"nonexecution mutated ledger")
        terminal=True
    except Exception as exc:error=error or type(exc).__name__+": "+str(exc)
    files={}
    for p in sorted(out.rglob("*")):
        if p.is_file():
            need(not p.is_symlink(),"unsafe evidence")
            with p.open("rb") as fp:os.fsync(fp.fileno())
            files[p.relative_to(out).as_posix()]=p.read_bytes()
    files["publication.json"]=rawjson({"identity":identity,"claim_receipt":claim_receipt,"token_receipt":receipt,
                                      "terminal":terminal,"error":error,"dispatch_marker":(w/"dispatch.json").is_file(),"raw_received":raw.is_file(),"synthetic":ctx["mode"]=="synthetic"})
    # Failed/unknown evidence also published. It will not authorize the next cell.
    packed=bundle(files,identity);a.persist(root/"results"/f"{index}.zip",packed)
    return packed

def ack(root,index,packed,receipt):
    ctx,cell,*_=cell_data(root,index);identity=metadata(ctx,index,cell)
    need(receipt["bundle_sha256"]==sha(packed),"remote result digest mismatch")
    local=root/"results"/f"{index}.zip"
    if local.exists():need(local.read_bytes()==packed,"published bytes changed")
    else:a.persist(local,packed)  # evidence recovery only, no send
    files=open_bundle(packed,identity);pub=s.strict(files["publication.json"].decode())
    need(pub["identity"]==identity and pub["synthetic"]==(ctx["mode"]=="synthetic"),"publication identity")
    sent=read(root/"sent"/f"{index}.json")
    need(sent["identity"]==identity and pub["claim_receipt"]==sent["remote_claim"],"claim receipt drift")
    record={"index":index,"mode":ctx["mode"],"run_id":ctx["run_id"],"terminal":pub["terminal"],"publication":receipt}
    p=root/"acks"/f"{index}.json"
    if p.exists():need(read(p)==record,"ack mismatch")
    else:write(p,record)
    need(pub["terminal"],"unknown completion; preserved, no automatic repeat")
    return record

def recover(root,index,claim_raw,claim_receipt,result_raw,result_receipt):
    ctx,cell,*_=cell_data(root,index);identity=metadata(ctx,index,cell)
    need(claim_receipt["bundle_sha256"]==sha(claim_raw),"recovery claim invalid")
    validate_claim(claim_raw,identity)
    files=open_bundle(result_raw,identity);pub=s.strict(files["publication.json"].decode())
    need(pub["claim_receipt"]==claim_receipt,"recovery claim not bound to result")
    p=root/"sent"/f"{index}.json";expected={"identity":identity,"remote_claim":claim_receipt}
    if p.exists():need(read(p)==expected,"recovery marker mismatch")
    else:write(p,expected)
    return ack(root,index,result_raw,result_receipt)

def score_bundle(ctx,index,packed):
    manifest=s.strict((g.ROOT/"MG022_EXECUTION_MANIFEST.json").read_text());cell=manifest["cells"][index]
    identity=metadata(ctx,index,cell);files=open_bundle(packed,identity);pub=s.strict(files["publication.json"].decode())
    need(pub["identity"]==identity and pub["synthetic"]==(ctx["mode"]=="synthetic") and
         pub["token_receipt"]=={k:v for k,v in cell["token_receipt"].items() if k!="measurement"},"publication token/identity mismatch")
    cid=cell["id"];folder="wire/"+cid+"/";rfile="results/"+cid+"/result.json"
    if rfile not in files:return None,"MISSING_HOST"
    result=s.strict(files[rfile].decode())
    row={"id":cid,"arm":cell["arm"],"factors":cell["factors"]}
    with tempfile.TemporaryDirectory() as d:
        w=Path(d)
        for k,v in files.items():
            if k.startswith(folder) and "/" not in k[len(folder):]: (w/k[len(folder):]).write_bytes(v)
        scored=score.score_cell(w,result,row,{"native_sha256":cell["native_request_sha256"],"llama_request_sha256":cell["model_request_sha256"]},pub["token_receipt"])
    return scored,result["status"]

def aggregate(ctx,bundles):
    manifest=s.strict((g.ROOT/"MG022_EXECUTION_MANIFEST.json").read_text());scored={};hosts=Counter();details=[]
    for i,cell in enumerate(manifest["cells"]):
        if i not in bundles:hosts["MISSING"]+=1;details.append({"index":i,"id":cell["id"],"host":"MISSING"});continue
        try:r,h=score_bundle(ctx,i,bundles[i])
        except Exception:r,h=None,"UNBOUND_OR_INVALID"
        hosts[h]+=1
        if r is not None:scored[cell["id"]]=r
        details.append({"index":i,"id":cell["id"],"host":h,"score":r})
    grid=list(itertools.product(range(4),range(2),range(2),range(2),range(3),range(2)))
    return {"mode":ctx["mode"],"generation_calls":0 if ctx["mode"]=="synthetic" else "SEE_PER_CELL_RECEIPTS",
            "scheduled":240,"received":len(bundles),"host_counts":dict(hosts),"scores":score.aggregate(grid,scored),"cells":details}

def block_identity(ctx,end):
    return {**({"approval_nonce":ctx["approval_nonce"]} if ctx["mode"]=="live" else {}),"mode":ctx["mode"],"run_id":ctx["run_id"],"revision":ctx["revision"],
            "manifest_sha256":g.FROZEN_SHA,"end":end}

def seal(root):
    ctx=read(root/"context.json");indexes=schedule()[ctx["block"]];prefix(root,indexes[-1]+1,ctx)
    end=indexes[-1];identity=block_identity(ctx,end)
    acks=[read(root/"acks"/f"{j}.json") for j in indexes]
    return bundle({"block.json":rawjson({**identity,"acks":acks})},identity)

def predecessor(root,packed,receipt):
    ctx=read(root/"context.json");end=ctx["block"]*BLOCK_SIZE-1;identity=block_identity(ctx,end)
    need(receipt["bundle_sha256"]==sha(packed),"previous block hash mismatch")
    files=open_bundle(packed,identity);v=s.strict(files["block.json"].decode())
    need(all(v[k]==value for k,value in identity.items()),"previous block identity")
    need([x["index"] for x in v["acks"]]==list(range(end-BLOCK_SIZE+1,end+1)) and all(x["terminal"] and x["run_id"]==ctx["run_id"] and x["mode"]==ctx["mode"] for x in v["acks"]),"previous incomplete block")
    write(root/"predecessor.json",identity)

def list_run(ctx,token):
    all_rows=[]
    for page in range(1,12):
        r=api(f"/actions/runs/{ctx['run_id']}/artifacts?per_page=100&page={page}",token)
        all_rows.extend(r["artifacts"])
        if len(all_rows)==r["total_count"]:break
        need(len(r["artifacts"])==100,"incomplete artifact pagination")
    need(len(all_rows)==r["total_count"] and len({v["id"] for v in all_rows})==len(all_rows),"artifact listing incomplete")
    return all_rows

def collect(ctx,token):
    rows=list_run(ctx,token);bundles={};missing=[];errors={}
    for i in range(TOTAL):
        candidates={k:[r for r in rows if r["name"]==name(ctx,i,k)] for k in ("claim","result")}
        if not candidates["result"]:
            missing.append({"index":i,"claim_exists":bool(candidates["claim"]),"status":"UNKNOWN_COMPLETION" if candidates["claim"] else "UNSTARTED_OR_UNKNOWN"})
            continue
        try:
            need(len(candidates["result"])==len(candidates["claim"])==1,"missing/duplicate claim or result")
            ca,ra=candidates["claim"][0],candidates["result"][0]
            cr,receipt=remote(ctx,i,"claim",ca["id"],ca["digest"],token,ca)
            packed,_=remote(ctx,i,"result",ra["id"],ra["digest"],token,ra)
            cell=s.strict((g.ROOT/"MG022_EXECUTION_MANIFEST.json").read_text())["cells"][i]
            identity=metadata(ctx,i,cell)
            validate_claim(cr,identity)
            pub=s.strict(open_bundle(packed,identity)["publication.json"].decode())
            need(pub["identity"]==identity and pub["claim_receipt"]==receipt,"result claim binding")
            bundles[i]=packed
        except Exception as exc:errors[str(i)]=type(exc).__name__+": "+str(exc)
    result=aggregate(ctx,bundles)
    # Distinguish a durable claim with no result from slots never claimed.
    # Both remain in the original 240-cell denominator; neither is replayable.
    counts=result["host_counts"]
    counts["MISSING"]=counts.get("MISSING",0)-len(missing)
    if counts["MISSING"]<=0:counts.pop("MISSING",None)
    for item in missing:
        status=item["status"]
        counts[status]=counts.get(status,0)+1
        result["cells"][item["index"]]["host"]=status
    result["missing"]=missing;result["invalid_remote"]=errors
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("command",choices=["init","claim","send","ack","seal","predecessor","collect","verify-seal"]);p.add_argument("--root",type=Path,required=True)
    p.add_argument("--index",type=int);p.add_argument("--block",type=int);p.add_argument("--mode",choices=["synthetic","live"]);p.add_argument("--run-id");p.add_argument("--revision");p.add_argument("--approval-nonce")
    p.add_argument("--artifact-id");p.add_argument("--digest");p.add_argument("--bundle",type=Path)
    x=p.parse_args()
    if x.command=="init":
        ctx={"mode":x.mode,"run_id":x.run_id,"revision":x.revision}
        if x.mode=="live":ctx["approval_nonce"]=x.approval_nonce
        init(x.root,ctx,x.block);return
    if x.command=="collect":
        ctx={"mode":x.mode,"run_id":x.run_id,"revision":x.revision}
        if x.mode=="live":ctx["approval_nonce"]=x.approval_nonce
        check_mode(ctx);write(x.bundle,collect(ctx,os.environ["GH_TOKEN"]));return
    ctx=read(x.root/"context.json");index=x.index
    if x.command=="claim":packed=claim(x.root,index)
    elif x.command=="seal":packed=seal(x.root)
    elif x.command=="verify-seal":
        end=schedule()[ctx["block"]][-1]
        packed,receipt=remote(ctx,end,"block",x.artifact_id,x.digest,os.environ["GH_TOKEN"])
        need(packed==x.bundle.read_bytes()==seal(x.root),"remote block seal drift");return
    elif x.command=="predecessor":
        prev=ctx["block"]*BLOCK_SIZE-1
        packed,receipt=remote(ctx,prev,"block",x.artifact_id,x.digest,os.environ["GH_TOKEN"])
        predecessor(x.root,packed,receipt);return
    else:
        kind="claim" if x.command=="send" else "result"
        packed,receipt=remote(ctx,index,kind,x.artifact_id,x.digest,os.environ["GH_TOKEN"])
        if x.command=="send":packed=send(x.root,index,packed,receipt)
        else:ack(x.root,index,packed,receipt);return
    a.persist(x.bundle,packed)

if __name__=="__main__":main()
