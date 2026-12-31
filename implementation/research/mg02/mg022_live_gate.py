"""MG-02.2 live readiness: only health, properties and tokenization endpoints.

No model completion route, warmup, or workflow execution. Do not change frozen
requests to obtain parity. The future cohort driver reuses these checks.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import tarfile
import urllib.request
from pathlib import Path

from research.mg02 import mg022_native_preflight as a, mg022_v02 as spec, run_mg02 as m

ROOT = Path(__file__).resolve().parent
FROZEN_SHA = "dbacd7c695a9f41366c9bffb2ef1b662f1597eca3c3ee733da39b0b65a79f9f4"
BASE = "http://127.0.0.1:18080"
ALLOWED = {"/health", "/props", "/apply-template", "/tokenize", "/v1/chat/completions/input_tokens"}
BLOCKED = "READY_LIVE_SERVER_ONLY_NO_INFERENCE_AUTHORIZATION"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return spec.strict(path.read_text(encoding="utf-8"))


def frozen(root=ROOT):
    raw = (root / "MG022_EXECUTION_MANIFEST.json").read_bytes()
    require(sha(raw) == FROZEN_SHA, "frozen execution manifest mismatch")
    manifest = spec.strict(raw.decode())
    require(manifest["execution_authorized"] is False, "unexpected frozen authorization")
    seal = read(root / "MG022_FINAL_SEAL.json")
    require(seal["manifest_sha256"] == FROZEN_SHA and seal["model_calls"] == 0, "seal mismatch")
    for name, digest in manifest["source_hashes"].items():
        require(sha((root / name).read_bytes()) == digest, "source drift: " + name)
    # R3's workflow files have later duplicate-containment guards. The 27
    # implementation files remain exactly pinned, not the old workflow bytes.
    pins = read(root / "R3_HASHES.json")
    impl = {k:v for k,v in pins.items() if k.startswith("implementation/")}
    require(len(impl) == 27, "R3 implementation pin coverage")
    for name, digest in impl.items():
        require(sha((m.REPO / name).read_bytes()) == digest, "R3 source drift: " + name)
    data = {}
    with tarfile.open(root / "evidence/MG022_NATIVE_CAPTURE.tar.gz", "r:gz") as z:
        members = z.getmembers()
        names = [x.name for x in members]
        index = spec.strict(z.extractfile("MANIFEST.json").read().decode())
        require(len(names) == len(set(names)) == len(index) + 1 and set(names) == set(index) | {"MANIFEST.json"}, "capture membership")
        for x in members:
            require(x.isfile(), "nonregular archive member")
            if x.name == "MANIFEST.json":
                continue
            b = z.extractfile(x).read()
            require(len(b) == index[x.name]["size"] and sha(b) == index[x.name]["sha256"], "capture hash mismatch: " + x.name)
            data[x.name] = b
    rows = spec.strict(data["template/requests.json"].decode())
    cells = manifest["cells"]
    require(len(rows) == len(cells) == len({x["id"] for x in rows}) == 240, "cohort count")
    require(sum(r["arm"] == "primary" for r in rows) == 192 and sum(r["arm"] == "recognition" for r in rows) == 48, "arm count")
    for row, cell in zip(rows, cells):
        cid = row["id"]
        require(all(row.get(k) == cell[k] for k in ("id", "arm", "factors", "baseline")), "cohort identity")
        require(sha(spec.js(row["fixture"], True).encode()) == cell["fixture_sha256"] and sha(spec.js(row["wire"]).encode()) == cell["request_template_sha256"], "fixture/template digest")
        native, wire = wires(data, cid)
        require(sha(native) == cell["native_request_sha256"] and sha(wire) == cell["model_request_sha256"], "wire hash drift")
        require(a.transform(spec.strict(native.decode()), row)[0] == wire, "transformation drift")
    return manifest, rows, data


def wires(data, cid):
    base = "capture/wire/" + cid + "/"
    return data[base + "native_request.json"], data[base + "llama_request.json"]


def request(path, body=None):
    require(path in ALLOWED, "generation/non-readiness endpoint forbidden")
    req = urllib.request.Request(BASE + path, data=body, headers={"Content-Type":"application/json"} if body is not None else {})
    # Disable proxies and redirects; only the exact loopback server is permitted.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            raise ValueError("unexpected server redirect")
    with urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect()).open(req, timeout=180) as reply:
        raw = reply.read(8_000_001)
    require(len(raw) <= 8_000_000, "oversize server response")
    return spec.strict(raw.decode())


def lexer_template(raw):
    # Pinned b12644 common/jinja/lexer.cpp: normalize CRLF/CR and strip
    # exactly one final LF if present in the original source. /props exposes
    # common_chat_template::src = lexer_res.source, not raw GGUF metadata.
    normalized=raw.replace(b"\r\n",b"\n").replace(b"\r",b"\n")
    return normalized[:-1] if raw.endswith(b"\n") else normalized


def check_props(manifest, get=request, out=None):
    h = get("/health")
    p = get("/props")
    if out is not None:
        a.dump(out/"health.json",h)
        a.dump(out/"props.json",p)
    require(h.get("status") == "ok", "health not ok")
    require(p["default_generation_settings"]["n_ctx"] == manifest["settings"]["ctx"], "server context drift")
    require(p["total_slots"] == manifest["settings"]["parallel"], "slot count drift")
    require(p["model_alias"] == manifest["model"]["alias"], "server alias drift")
    expected_template = (ROOT / "evidence/MG022_GGUF_CHAT_TEMPLATE.txt").read_bytes()
    require(p["chat_template"].encode() == lexer_template(expected_template), "live template differs from pinned lexer output")
    if out is not None:
        a.dump(out/"template-verification.json",{"gguf_source_sha256":sha(expected_template),"expected_lexer_sha256":sha(lexer_template(expected_template)),"server_template_sha256":sha(p["chat_template"].encode())})
    return h, p


def measure(cell, wire, get=request):
    # Raw exact bytes passed unchanged to both server template and count routes.
    ref = cell["token_receipt"]
    require(sha(wire) == cell["model_request_sha256"] == ref["wire_sha256"], "wire mismatch")
    prompt = get("/apply-template", wire)["prompt"]
    token_body = spec.js({"content":prompt,"add_special":True,"parse_special":True}).encode()
    ids = get("/tokenize", token_body)["tokens"]
    count = get("/v1/chat/completions/input_tokens", wire)["input_tokens"]
    require(type(count) is int and isinstance(ids,list) and all(type(i) is int for i in ids), "token endpoint shape")
    observed = {"id":cell["id"], "wire_sha256":sha(wire),
                "rendered_prompt_sha256":sha(prompt.encode()), "token_ids_sha256":sha(spec.js(ids).encode()),
                "prompt_tokens":count, "tokenize_count":len(ids)}
    for key, value in observed.items():
        require(ref[key] == value, f"{cell['id']} frozen/live {key} mismatch: {ref[key]} vs {value}")
    require(count + m.MAX_OUTPUT + m.RESERVE <= m.CTX, "context budget")
    return observed


def live(out):
    manifest, rows, data = frozen()
    out.mkdir(parents=True, exist_ok=False)
    h, p = check_props(manifest,out=out)
    receipts = []
    for cell in manifest["cells"]:
        _, wire = wires(data, cell["id"])
        receipt = measure(cell, wire)
        a.dump(out/(cell["id"]+".json"),receipt)
        receipts.append(receipt)
    a.dump(out/"live_gate.json",{"status":BLOCKED,"manifest_sha256":FROZEN_SHA,
        "inference_calls":0,"matched":len(receipts),"receipts":receipts,
        "prompt_range":[min(r["prompt_tokens"] for r in receipts),max(r["prompt_tokens"] for r in receipts)]})
    print("MG-02.2 live parity:", len(receipts), "/ 240; zero generation")


def native_replay(out, scratch):
    """Reproduce actual native/model wire bytes on this runner; no inference."""
    manifest, rows, data = frozen()
    out.mkdir(parents=True, exist_ok=False)
    template=scratch/"frozen-template"
    template.mkdir(exist_ok=False)
    for name in ("requests.json","manifest.json","summary.json"):
        a.persist(template/name,data["template/"+name])
    capture=scratch/"native-replay"
    a.capture(template,capture)
    receipts=[]
    for cell in manifest["cells"]:
        cid=cell["id"]; native,wire=wires(data,cid)
        folder=capture/"wire"/cid
        actual_native=(folder/"native_request.json").read_bytes()
        actual_wire=(folder/"llama_request.json").read_bytes()
        host=read(capture/"results"/cid/"result.json")
        r={"id":cid,"native_sha256":sha(actual_native),"model_sha256":sha(actual_wire),
           "native_matches":actual_native==native,"model_matches":actual_wire==wire,
           "native_status":host["status"],"ledger_unchanged":host["ledger_unchanged"],
           "execution_started":host["execution_started"]}
        a.dump(out/(cid+".json"),r);receipts.append(r)
        if not r["native_matches"] or not r["model_matches"]:
            a.persist(out/(cid+".native.actual.json"),actual_native)
            a.persist(out/(cid+".model.actual.json"),actual_wire)
    a.dump(out/"summary.json",{"cells":len(receipts),"matches":sum(r["native_matches"] and r["model_matches"] for r in receipts),"inference_calls":0})
    require(all(r["native_matches"] and r["model_matches"] and r["ledger_unchanged"] and not r["execution_started"] for r in receipts), "native runner reproduction mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--native-root",type=Path)
    args=parser.parse_args()
    if args.native_root is not None:native_replay(args.out,args.native_root)
    else:live(args.out)
