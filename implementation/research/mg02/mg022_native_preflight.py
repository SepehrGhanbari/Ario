"""MG-02.2 offline native capture ONLY. No completion endpoint exists here.

Run under PYTHONPATH=implementation, with the registered v0.2 template outputs.
Native Planner creates the payload; R3's research transport transform is reused.
Only a deliberately injected synthetic response is allowed for offline controls.
"""
from __future__ import annotations
import argparse, copy, hashlib, json, os, threading, itertools
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from jsonschema import Draft202012Validator
from research.mg02 import mg022_v02 as spec, run_mg02 as m, run_r3 as r3, r3_adapter as a
from research.mg02 import diagnose_schema_order as d2
from research.ario_qwen_context_budget import planner_response_format

def persist(path, raw):
    # Exclusive create prevents a duplicate/recovery from replacing earlier evidence.
    with path.open("xb") as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())
    fd=os.open(path.parent,os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)

def dump(path, obj):
    persist(path,(spec.js(obj)+"\n").encode())

def settings(cell):
    f=cell["factors"]; order=[0,1] if f["order"]==0 else [1,0]
    e=f["example"]
    return {"id":cell["id"],"eligible_order":order,"example":"placeholder" if e==2 else ("first" if order[0]==e else "second"),"schema_order":list(spec.ORDERS[f["schema"]])}

def transform(req,cell):
    if req["model"]!=m.MODEL or req["stream"] is not False: raise ValueError("native transport drift")
    c=settings(cell)
    base={"model":m.MODEL,"messages":a.system_transform(req["messages"],c),"temperature":0,"seed":m.SEED,
          "top_p":1,"max_tokens":m.MAX_OUTPUT,"stream":False,"cache_prompt":False,
          "response_format":planner_response_format(req["format"])}
    native_ordered=json.loads(a.wire(base,c))
    without=copy.deepcopy(native_ordered)
    final=spec.intervention(native_ordered) if cell["arm"]=="recognition" else native_ordered
    raw=spec.js(final).encode("ascii")
    for shape in spec.schema_of(final)["anyOf"]:
        Draft202012Validator.check_schema(shape)
        expected=(["priority_report"] if cell["arm"]=="recognition" else [])+c["schema_order"]
        if list(shape["properties"])!=expected:raise ValueError("schema field ordering drift")
    if final["messages"][1:]!=req["messages"][1:]:raise ValueError("native user payload drift")
    return raw, without

def response_after_durable_capture(raw,folder,cell,native_schema,*,filename="synthetic_response.raw.json"):
    # Must be called BEFORE parsing/stripping. Invalid responses also survive.
    persist(folder/filename,raw)
    parsed=spec.strict(raw.decode())
    if len(parsed["choices"])!=1:raise ValueError("choice count")
    ch=parsed["choices"][0]
    if ch["finish_reason"]!="stop":raise ValueError("incomplete")
    obj=spec.strict(ch["message"]["content"])
    if cell["arm"]=="recognition":
        report=obj.pop("priority_report",None)
        if not Draft202012Validator(spec.recognition_schema()).is_valid(report):
            raise ValueError("recognition shape invalid")
        dump(folder/"recognition.json",{"report":report,"raw_sha256":m.hash_bytes(raw)})
    elif "priority_report" in obj: raise ValueError("unexpected recognition field")
    if not Draft202012Validator(native_schema).is_valid(obj):
        raise ValueError("native schema invalid")
    clean=spec.js(obj)
    dump(folder/"native_return.json",{"content":clean,"raw_sha256":m.hash_bytes(raw)})
    return {"message":{"content":clean},"done":True,"done_reason":"stop"}

class CaptureBridge:
    inference_calls=0
    def __init__(self,out):
        self.out=out; self.label="";self.last=None;self.cell=None;self.synthetic=None;self.provider=None;self.calls=0
        parent=self
        class H(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                result={"error":"OFFLINE_CAPTURE_NO_INFERENCE"};code=400
                folder=parent.out/"wire"/parent.label
                try:
                    if self.path!="/api/chat" or parent.cell is None or parent.calls!=0:
                        raise ValueError("duplicate/unregistered request")
                    parent.calls+=1
                    folder.mkdir(parents=True,exist_ok=False)
                    n=int(self.headers["Content-Length"])
                    if not 0<n<=1_000_000:raise ValueError("request bound")
                    raw=self.rfile.read(n)
                    if len(raw)!=n:raise ValueError("incomplete intake")
                    persist(folder/"native_request.json",raw)
                    req=spec.strict(raw.decode())
                    final,base=transform(req,parent.cell)
                    persist(folder/"llama_request.json",final)
                    parent.last={"status":"CAPTURED_NO_INFERENCE","native_sha256":m.hash_bytes(raw),"llama_request_sha256":m.hash_bytes(final),"model_calls":0}
                    dump(folder/"receipt.json",parent.last)
                    if parent.synthetic is not None:
                        # Test-only supplied response: never a model or remote request.
                        result=response_after_durable_capture(parent.synthetic,folder,parent.cell,req["format"])
                        code=200
                    elif parent.provider is not None:
                        # Offline capture never constructs a provider. A future explicitly
                        # authorised, frozen single-cell runner can supply one.
                        result=parent.provider(folder,parent.cell,req["format"],raw,final)
                        code=200
                except Exception as exc:
                    parent.last={**(parent.last or {}),"error":type(exc).__name__+": "+str(exc)}
                    result={"error":parent.last["error"]}
                body=m.canonical(result);self.send_response(code);self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
        self.server=HTTPServer(("127.0.0.1",0),H)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url="http://127.0.0.1:"+str(self.server.server_port)
    def close(self):
        self.server.shutdown();self.server.server_close();self.thread.join()
    def prepare(self,cell,synthetic=None,provider=None):
        if synthetic is not None and provider is not None:raise ValueError("ambiguous response mode")
        self.cell=cell;self.synthetic=synthetic;self.provider=provider;self.calls=0;self.last=None

def run_cell(out,bridge,row,synthetic=None,provider=None):
    cid=row["id"]; f=row["factors"]
    if (out/"markers"/(cid+".json")).exists():raise FileExistsError("capture already started; verify recovery separately")
    if (out/"wire"/cid).exists() or (out/"results"/cid).exists():raise ValueError("existing attempt; refuse overwrite")
    files=spec.fixture(f["skeleton"],f["mapping"],f["high"])
    if files!=row["fixture"]:raise ValueError("registered fixture mismatch")
    fixture={"files":files,"sha256":{k:m.hash_bytes(v.encode()) for k,v in files.items()}}
    workspace=r3.write_fixtures(out,{"id":cid},fixture)
    bridge.prepare(row,synthetic,provider)
    # Pre-capture marker is immutable. A missing final receipt cannot become an unstarted cell.
    dump(out/"markers"/(cid+".json"),{"id":cid,"state":"STARTED_CAPTURE","model_calls":0})
    result=m.attempt(bridge,cid,workspace,out/"states"/cid,spec.GOALS[f["skeleton"]],mode="reason",execute=synthetic is not None or provider is not None,priority=f["high"])
    if r3.digest_files(workspace)!=fixture["sha256"]:raise ValueError("stimuli mutated")
    if bridge.calls!=1 or bridge.last.get("status")!="CAPTURED_NO_INFERENCE":raise ValueError("capture failed")
    if synthetic is None and provider is None and (result["execution_started"] or not result["ledger_unchanged"]):raise ValueError("capture caused native execution")
    return result

def init(out):
    out.mkdir(parents=True,exist_ok=False)
    for d in ("inputs","results","states","markers","wire"): (out/d).mkdir()

def recovered_cell(out,row):
    cid=row["id"]; marker=out/"markers"/(cid+".json")
    folder=out/"wire"/cid; rfile=out/"results"/cid/"result.json"
    if not marker.exists():
        if folder.exists() or rfile.exists() or (out/"inputs"/cid).exists():raise ValueError("unmarked partial capture")
        return None
    # An interrupted started cell is never automatically retried.
    if not all(p.is_file() for p in (folder/"native_request.json",folder/"llama_request.json",folder/"receipt.json",rfile)):
        raise ValueError("ambiguous partial capture; no replay")
    start=json.loads(marker.read_text());receipt=json.loads((folder/"receipt.json").read_text());result=json.loads(rfile.read_text())
    if start!={"id":cid,"state":"STARTED_CAPTURE","model_calls":0} or receipt.get("status")!="CAPTURED_NO_INFERENCE" or receipt.get("model_calls")!=0:raise ValueError("capture receipt mismatch")
    native=(folder/"native_request.json").read_bytes();wire=(folder/"llama_request.json").read_bytes()
    if receipt["native_sha256"]!=m.hash_bytes(native) or receipt["llama_request_sha256"]!=m.hash_bytes(wire):raise ValueError("wire digest mismatch")
    if transform(spec.strict(native.decode()),row)[0]!=wire or result["execution_started"] or not result["ledger_unchanged"] or result["label"]!=cid:
        raise ValueError("capture recovery validation failed")
    if (folder/"synthetic_response.raw.json").exists():raise ValueError("synthetic control is not a capture")
    return {"id":cid,"native_status":result["status"],**receipt}

def capture(template,out,resume=False):
    rows=json.loads((template/"requests.json").read_text())
    manifest=json.loads((template/"manifest.json").read_text())
    if len(rows)!=240 or [r["id"] for r in rows]!=[c["id"] for c in manifest]:raise ValueError("manifest drift")
    binding={"manifest_sha256":m.hash_bytes((template/"manifest.json").read_bytes()),"requests_sha256":m.hash_bytes((template/"requests.json").read_bytes())}
    if resume:
        if json.loads((out/"template_binding.json").read_text())!=binding:raise ValueError("template binding changed")
        if (out/"capture_summary.json").exists():raise ValueError("already complete; use verification")
    else:
        init(out);dump(out/"template_binding.json",binding)
    bridge=CaptureBridge(out);end=[]
    try:
        for row in rows:
            old=recovered_cell(out,row) if resume else None
            if old is not None: end.append(old);continue
            result=run_cell(out,bridge,row)
            end.append({"id":row["id"],"native_status":result["status"],**bridge.last})
    finally:bridge.close()
    dump(out/"capture_summary.json",end)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--template",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--resume",action="store_true");args=p.parse_args();capture(args.template,args.out,args.resume)
