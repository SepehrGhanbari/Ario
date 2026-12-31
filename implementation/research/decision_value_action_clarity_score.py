"""Append matched wording rerender to the sealed primary report."""
import collections,hashlib,json
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return json.dumps(x,ensure_ascii=False,separators=(",",":")).encode()
p=Path("receipt.json")
r=json.loads(p.read_bytes())
q=json.loads(Path("clarity_plan.json").read_bytes())
w=json.loads(Path("clarity_outcomes.json").read_bytes())
base={x["request_sha256"]:x for x in r["rows"]}
assert len(w)==len(q)==12
d=collections.defaultdict(list)
for a,b in zip(q,w):
    assert a["prior_request_sha256"]==b["prior_request_sha256"]
    old=base[b["prior_request_sha256"]]
    assert sha(wire(a["request"]))==b["request_sha256"]
    assert a["prompt_tokens"]==old["prompt_tokens"]==b["usage"]["prompt_tokens"]
    assert b["correct"]==(b["expected_read"]==b["decoded"])
    d[b["stage"]].append({"family":b["family"],"kind":b["kind"],"before":old["decoded"],"after":b["decoded"],
                         "expected_read":b["expected_read"],"before_correct":old["correct"],"after_correct":b["correct"]})
s={k:{"n":len(v),"before_correct":sum(x["before_correct"] for x in v),"after_correct":sum(x["after_correct"] for x in v),
      "decoded_changed":sum(x["before"]!=x["after"] for x in v),"details":v} for k,v in d.items()}
r["exploratory_policy_clarity"]={"stage":"EXPLORATORY_AFTER_PRIMARY_PROTOCOL",
    "clarity_probe_sha256":sha(Path("clarify.py").read_bytes()),"plan_sha256":sha(Path("clarity_plan.json").read_bytes()),
    "score_integration_sha256":sha(Path("attach_clarity.py").read_bytes()),
    "only_treatment":"Rewrite baseline's necessity-only policy as explicitly necessary and sufficient; rematch padding to the same token counts.",
    "limits":"Same scenarios and baseline option position/label, not a fresh held-out generalization test. No transfer, real readings or actions.",
    "summary":s,"rows":w}
p.write_bytes(wire(r)+b"\n")
print(json.dumps(s,indent=2))
