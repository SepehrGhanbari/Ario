"""Execute the exact staged-review candidate with pinned public CPU inference."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
from types import SimpleNamespace
import urllib.request

ROOT = Path(__file__).resolve().parent
CTX = 16384
PREDICT = 512
FIXTURE_SHA = "5d1d1ed856072eac46d711ea251aec6aba47898a197cb6787cc57599ba1114c0"
CANDIDATE_SHA = "8b664065ab396da8c9a48852b77b994f00ed19e27e37b9197d1608513c5ad21b"

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def main():
    assert sys.argv[1] == "14b"
    assert int(os.environ["ARIO_STAGED_CONTEXT"]) == CTX
    impl = Path(os.environ["RUNNER_TEMP"]) / "ario-trajectory-candidate" / "implementation"
    path = impl / "local_live_memory" / "ario_live_v09_1.py"
    assert sha(path.read_bytes()) == CANDIDATE_SHA
    sys.path.insert(0, str(impl))
    spec = importlib.util.spec_from_file_location("trajectory_candidate", path)
    live = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(live)
    fixture = ROOT / "trajectory-fixture.json"
    raw = fixture.read_bytes()
    assert sha(raw) == FIXTURE_SHA
    anchor = json.loads(raw)["anchor"]
    class FrozenMemory:
        def read_trajectory(self, key):
            assert key == anchor
            data = fixture.read_bytes()
            assert sha(data) == FIXTURE_SHA
            return json.loads(data)
    memory = FrozenMemory()
    # The candidate's local 32768 setting is only its conservative byte guard.
    # This adapter independently admits the actual tokenized messages to the
    # smaller pinned CPU server context below; no 32768-token allocation.
    mod = SimpleNamespace(MAX_PREDICT=PREDICT, TRAJECTORY_NUM_CTX=32768,
                          IDENTITY=None, PRINCIPLES=None)
    result = Path(os.environ["RUNNER_TEMP"]) / "rere-comparison-14b"
    result.mkdir(exist_ok=False)
    (result / "fixture.json").write_bytes(raw)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):
            raise ValueError("redirect refused")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    def post(route, payload):
        request = urllib.request.Request("http://127.0.0.1:18080/"+route,
            data=json.dumps(payload,ensure_ascii=False,separators=(",",":")).encode(),
            headers={"Content-Type":"application/json"},method="POST")
        with opener.open(request,timeout=1200) as response:
            data = response.read(4*1024*1024+1)
        assert len(data)<=4*1024*1024
        return data
    def tokens(messages):
        rendered = json.loads(post("apply-template",{"messages":messages}))["prompt"]
        ids = json.loads(post("tokenize",{"content":rendered,"add_special":True,"parse_special":True}))["tokens"]
        return len(ids)
    question = "What changed in this Planner experience, and what can be learned from it?"
    # Exercise the actual coordinator with a non-model placeholder first.
    # Independently reserve up to 4096 serialized draft bytes as tokens.
    preflight = []
    def inspect(controller,prompt,records):
        packet=records[0]["planner_trajectory"]
        messages,options=live.trajectory_wire(controller,packet,prompt)
        n=tokens(messages)
        reserve=4096 if packet["phase"]=="MUTUAL_CRITIQUE" else 0
        required = n + reserve + PREDICT + 64
        row = {"phase":packet["phase"],"tokens":n,"draft_reserve":reserve,
               "output_reserve":PREDICT,"template_margin":64,
               "required":required,"context":CTX,"admitted":required<=CTX}
        preflight.append(row)
        print("TOKEN_PREFLIGHT_PHASE",json.dumps(row),flush=True)
        (result / "preflight.json").write_text(json.dumps(preflight),encoding="utf8")
        assert row["admitted"], "trajectory does not fit actual model context"
        return "preflight only"
    live.review_planner_trajectory(mod,memory,anchor,question,inspect)
    assert len(preflight)==2
    print("TOKEN_PREFLIGHT",json.dumps(preflight),flush=True)
    (result / "preflight.json").write_text(json.dumps(preflight),encoding="utf8")
    calls=[]
    def chat(controller,prompt,records):
        packet=records[0]["planner_trajectory"]
        phase=packet["phase"]
        assert phase in ("INDEPENDENT_RECONSTRUCTION","MUTUAL_CRITIQUE")
        messages,options=live.trajectory_wire(controller,packet,prompt)
        if not calls:
            assert "historical_interpretation" not in packet
        else:
            assert packet["observation"]==calls[0]["packet"]["observation"]
            assert packet["trajectory_sha256"]==calls[0]["packet"]["trajectory_sha256"]
            assert packet["independent_current_assessment"]["text"]==calls[0]["answer"]
            assert packet["independent_current_assessment"]["sha256"]==sha(calls[0]["answer"].encode())
        count=tokens(messages)
        admission={"phase":phase,"tokens":count,"output_reserve":PREDICT,
                   "template_margin":64,"context":CTX,"admitted":count+PREDICT+64<=CTX}
        print("ACTUAL_REQUEST_ADMISSION",json.dumps(admission),flush=True)
        (result/(phase+".admission.json")).write_text(json.dumps(admission),encoding="utf8")
        assert admission["admitted"], "actual request exceeds context"
        payload={"model":"ario-compare","messages":messages,"max_tokens":PREDICT,
                 "temperature":options["temperature"],"seed":20261208,
                 "stream":False,"cache_prompt":False}
        req=json.dumps(payload,ensure_ascii=False,separators=(",",":")).encode()
        (result/(phase+".request.json")).write_bytes(req)
        started=time.monotonic()
        response=post("v1/chat/completions",payload)
        (result/(phase+".response.json")).write_bytes(response)
        obj=json.loads(response)
        choice=obj["choices"][0]
        answer=choice["message"]["content"]
        row={"phase":phase,"model":"14b","fixture_sha256":FIXTURE_SHA,
             "request_sha256":sha(req),"answer":answer,
             "answer_sha256":sha(answer.encode()),"finish_reason":choice["finish_reason"],
             "tokenizer_count":count,"usage":obj["usage"],"seconds":time.monotonic()-started}
        with (result/"results.jsonl").open("a",encoding="utf8") as f:
            f.write(json.dumps(row,ensure_ascii=False)+"\n")
        print(json.dumps(row,ensure_ascii=False),flush=True)
        assert choice["finish_reason"]=="stop", "incomplete model output"
        assert obj["usage"]["prompt_tokens"]+PREDICT<=CTX
        calls.append({"packet":packet,"answer":answer})
        return answer
    answer=live.review_planner_trajectory(mod,memory,anchor,question,chat)
    assert len(calls)==2
    (result/"review.txt").write_bytes(answer.encode())
    print("STAGED_REVIEW_COMPLETE_UNSCORED",sha(answer.encode()),flush=True)

if __name__=="__main__":
    main()
