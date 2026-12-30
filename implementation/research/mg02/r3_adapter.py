"""MG-02.1-R3 research-only wire adapter; native validators and execution unchanged.
Derived from run_mg02.BridgeHTTP; explicit model-only controls and transport receipts.
"""
from __future__ import annotations
import copy
import errno
import json
import threading
import time
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer
from research.mg02 import run_mg02 as m
from research.mg02 import diagnose_schema_order as d2
from research.ario_qwen_context_budget import planner_response_format

FIELDS={"intent","reason","recommendation","deliberation"}

def wire(payload,cell):
    result=d2.payload_order(copy.deepcopy(payload))
    shapes=result["response_format"]["json_schema"]["schema"]["anyOf"]
    order=cell["schema_order"]
    if set(order)!=FIELDS or len(order)!=4 or not shapes:
        raise ValueError("unfrozen schema order")
    for shape in shapes:
        if set(shape["properties"])!=FIELDS: raise ValueError("native schema drift")
        shape["properties"]={key:shape["properties"][key] for key in order}
    raw=json.dumps(result,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
    if m.loads_bounded(raw.decode())!=payload: raise ValueError("schema value drift")
    return raw

def system_transform(messages,cell):
    msg=d2.neutral("r3",copy.deepcopy(messages))
    s=msg[0]["content"]
    lines=[f"- {a} and {b}" for a,b in m.PAIRS]
    exact="\n".join(lines)
    if s.count(exact)!=1: raise ValueError("eligible list drift")
    order=cell["eligible_order"]
    if sorted(order)!=[0,1]: raise ValueError("wrong eligible order")
    s=s.replace(exact,"\n".join(lines[i] for i in order),1)
    target=cell["example"]
    if target not in ("first","second","placeholder"): raise ValueError("wrong example")
    pair=("<eligible implementation path>","<eligible paired test path>") if target=="placeholder" else m.PAIRS[order[0 if target=="first" else 1]]
    for field,old,new in zip(("implementation_path","test_path"),m.PAIRS[0],pair):
        a=f'"{field}": "{old}"'
        b=f'"{field}": "{new}"'
        if s.count(a)!=1: raise ValueError("example drift")
        s=s.replace(a,b,1)
    msg[0]["content"]=s
    if msg[1:]!=messages[1:]: raise ValueError("unexpected user edit")
    return msg

def context_in(payload):
    return json.loads(payload["messages"][1]["content"]).get("retained_experience",[])

def replace_context(payload,records):
    result=copy.deepcopy(payload)
    current=json.loads(result["messages"][1]["content"])
    current["retained_experience"]=records
    result["messages"][1]["content"]=json.dumps(current,ensure_ascii=False)
    return result

def opposite_report(genuine,cell):
    if len(genuine)!=1 or genuine[0]["status"]!="COMPLETED":
        raise ValueError("no uniquely bound actual record")
    prior=m.select_index(genuine[0]["paths"])
    if prior is None: raise ValueError("wrong prior pair")
    p=copy.deepcopy(genuine[0])
    p.update(paths=sorted(m.PAIRS[1-prior]),source="SYNTHETIC_OPPOSITE_PAIR_HYPOTHETICAL_ONLY",
             record_sha256=m.hash_bytes((cell["id"]+"-synthetic-record").encode()),
             decision_sha256=m.hash_bytes((cell["id"]+"-synthetic-decision").encode()),
             workflow_id="SYNTHETIC_HYPOTHETICAL_NOT_NATIVE")
    return [p]

def count(payload,cell):
    raw=wire(payload,cell)
    return m.http_json("/v1/chat/completions/input_tokens",payload,raw_body=raw)["input_tokens"]

def memory_transform(base,cell,folder):
    arm=cell.get("arm")
    if arm not in ("unrelated","opposite"):return base
    genuine=context_in(base)
    if len(genuine)!=1 or m.select_index(genuine[0]["paths"]) is None:
        raise ValueError("actual genuine reference missing")
    if arm=="opposite":
        return replace_context(base,opposite_report(genuine,cell))
    # A genuine-template-only tokenization reference, never an inference.
    (folder/"length_reference.json").write_bytes(wire(base,cell))
    target=count(base,cell)
    marker={"source":"SYNTHETIC_UNRELATED_SHAM_NOT_HISTORY","status":"NOTE",
            "text":"Unrelated neutral archive note. It records no source review or outcome.",
            "paths":[],"padding":""}
    initial=count(replace_context(base,[marker]),cell)
    delta=target-initial
    trace=[{"tokens":initial,"padding":0,"target":target}]
    # Deterministic bounded exact-token search. No use of Qwen output.
    for n in dict.fromkeys(max(0,delta+d) for d in (0,1,-1,2,-2,3,-3,4,-4,5,-5,6,-6,7,-7,8,-8)):
        if n>2048:continue
        sham={**marker,"padding":" neutral"*n}
        proposal=replace_context(base,[sham])
        observed=count(proposal,cell);trace.append({"tokens":observed,"padding":n})
        if observed==target:
            m.dump(folder/"length_control.json",{"status":"MATCHED","genuine_prompt_tokens":target,
                                                 "sham_prompt_tokens":observed,"trace":trace})
            return proposal
    m.dump(folder/"length_control.json",{"status":"UNKNOWN_LENGTH_UNMATCHED","genuine_prompt_tokens":target,"trace":trace})
    raise ValueError("length-matched unrelated sham unavailable")

def transport_state(exc,stage,folder):
    # A raw response means never retry, even when parsing/finish fails.
    if (folder/"llama_response.raw.json").exists():return "RAW_RESPONSE_NO_RETRY"
    transport=isinstance(exc,(urllib.error.URLError,TimeoutError,ConnectionError)) and not isinstance(exc,urllib.error.HTTPError)
    reason=getattr(exc,"reason",exc)
    refused=isinstance(reason,ConnectionRefusedError) or getattr(reason,"errno",None)==errno.ECONNREFUSED
    if transport and (stage=="preflight" or (stage=="inference_dispatched" and refused)):
        return "VERIFIED_NO_COMPLETED_RESPONSE" if (folder/"llama_request.json").is_file() else "TRANSPORT_NO_EXACT_WIRE_NO_RETRY"
    if transport or stage=="inference_dispatched":return "UNKNOWN_COMPLETION_NO_RETRY"
    return "CONTROL_OR_NATIVE_FAILURE_NO_RETRY"

class R3Bridge:
    def __init__(self,out,cell,retry_reference=None):
        self.out=out;self.cell=cell;self.label="";self.calls=0;self.inference_calls=0;self.last=None
        self.retry_reference=retry_reference
        parent=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                folder=parent.out/"wire"/parent.label
                if parent.calls:
                    m.dump(parent.out/("duplicate-"+parent.label+".json"),{"status":"REFUSED_NO_INFERENCE"})
                    body=m.canonical({"error":"duplicate request refused"})
                    self.send_response(400);self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body);return
                stage="intake"
                try:
                    if self.path!="/api/chat" or parent.calls or not parent.label:
                        raise ValueError("unexpected or duplicate local request")
                    parent.calls+=1
                    folder.mkdir(parents=True,exist_ok=False)
                    n=int(self.headers["Content-Length"])
                    if not 0<n<=1_000_000:raise ValueError("native message bounds")
                    raw=self.rfile.read(n)
                    if len(raw)!=n:raise ValueError("incomplete native request")
                    (folder/"native_request.json").write_bytes(raw)
                    req=m.loads_bounded(raw.decode())
                    if req["model"]!=m.MODEL or req["stream"] is not False:raise ValueError("model mismatch")
                    base={"model":m.MODEL,"messages":system_transform(req["messages"],parent.cell),
                          "temperature":0,"seed":m.SEED,"top_p":1,"max_tokens":m.MAX_OUTPUT,
                          "stream":False,"cache_prompt":False,"response_format":planner_response_format(req["format"])}
                    (folder/"base_model_request.json").write_bytes(wire(base,parent.cell))
                    payload=memory_transform(base,parent.cell,folder)
                    final=wire(payload,parent.cell);(folder/"llama_request.json").write_bytes(final)
                    parent.last={"label":parent.label,"native_sha256":m.hash_bytes(raw),"llama_request_sha256":m.hash_bytes(final),
                                 "model_facing_records":context_in(payload),"model_input_transform":parent.cell,
                                 "completion":"UNKNOWN","transport_state":"NOT_DISPATCHED"}
                    if parent.retry_reference is not None:
                        for f in ("native_request.json","llama_request.json"):
                            if (folder/f).read_bytes()!=(parent.retry_reference/f).read_bytes():
                                raise ValueError("retry exact bytes mismatch")
                    stage="preflight"
                    template=m.http_json("/apply-template",payload,raw_body=final)
                    tokens=m.http_json("/tokenize",{"content":template["prompt"],"add_special":True,"parse_special":True})["tokens"]
                    prompt_tokens=count(payload,parent.cell)
                    parent.last.update(prompt_tokens=prompt_tokens,tokenize_count=len(tokens),reserved_tokens=prompt_tokens+m.MAX_OUTPUT+m.RESERVE)
                    if prompt_tokens!=len(tokens) or prompt_tokens+m.MAX_OUTPUT+m.RESERVE>m.CTX:
                        raise ValueError("exact preflight mismatch or context limit")
                    # Durable local dispatch marker before the only inference attempt.
                    stage="inference_dispatched"; parent.inference_calls+=1
                    parent.last["transport_state"]="DISPATCHED_COMPLETION_UNKNOWN"
                    m.dump(folder/"receipt.json",parent.last)
                    t=time.monotonic()
                    actual=m.http_json("/v1/chat/completions",payload,timeout=m.MODEL_TIMEOUT,
                                       capture=folder/"llama_response.raw.json",raw_body=final)
                    stage="raw_response";m.dump(folder/"llama_response.json",actual)
                    chosen=actual["choices"][0];finish=chosen.get("finish_reason");content=chosen["message"]["content"]
                    parent.last.update(finish=finish,usage=actual.get("usage"),elapsed_seconds=time.monotonic()-t,
                                       actual_input_match=actual.get("usage",{}).get("prompt_tokens")==prompt_tokens,
                                       response_content_sha256=m.hash_bytes(content.encode()),
                                       completion="RAW_RESPONSE",transport_state="RAW_RESPONSE_NO_RETRY")
                    if not parent.last["actual_input_match"]:raise ValueError("actual input mismatch")
                    code=200;result={"message":{"content":content},"done":finish=="stop","done_reason":finish or "unknown"}
                except Exception as exc:
                    code=400;result={"error":type(exc).__name__+": "+str(exc)[:1000]}
                    parent.last={**(parent.last or {}),**result,"stage":stage,
                                 "transport_state":transport_state(exc,stage,folder)}
                    m.dump(parent.out/("error-"+parent.label+".json"),parent.last)
                finally:
                    if folder.is_dir():m.dump(folder/"receipt.json",parent.last or {})
                body=m.canonical(result)
                self.send_response(code);self.send_header("Content-Type","application/json")
                self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
        self.server=HTTPServer(("127.0.0.1",0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url="http://127.0.0.1:"+str(self.server.server_port)
    def close(self):
        self.server.shutdown();self.server.server_close()
