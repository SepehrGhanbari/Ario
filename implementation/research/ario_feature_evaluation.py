"""Evaluate an explicitly commissioned pure-function prototype, not an agent upgrade.

The existing interpreter handles candidate syntax as data; generated source is
never imported, executed, installed or written to the repository by this module.
"""
from __future__ import annotations

import ast
import hashlib
import json
import urllib.request

from research import ario_behavioral_repair as behavior
from research import ario_proactive_audit as p
from research import ario_semantic_critique as critic
from research import guard_v2_pr_scope as guard
from pr_ci_github_evidence import read_bounded_body

TASK = {
    "id": "coverage-accounting-probe-v1",
    "signature": "def missing_count(total, observed, unreadable):",
    "contract": (
        "All arguments are integers in [-1000000,1000000]. Return -1 for any "
        "negative argument or when observed + unreadable > total. Otherwise "
        "return total - observed - unreadable. This is arithmetic accounting, "
        "not an evidence, trust, or admission decision."
    ),
    "examples": [
        {"args":[10,6,2],"expected":2},
        {"args":[4,3,2],"expected":-1},
        {"args":[0,0,0],"expected":0},
    ],
}
# Fixed evaluator-authored cases are not passed to model inference. This is
# separation from the prompt, not secret blinding or independent human review.
ACCEPTANCE = [
    {"args":[-1,0,0],"expected":-1},
    {"args":[3,-1,0],"expected":-1},
    {"args":[3,0,-1],"expected":-1},
    {"args":[9,4,5],"expected":0},
    {"args":[9,0,0],"expected":9},
    {"args":[9,0,10],"expected":-1},
    {"args":[1000000,1,2],"expected":999997},
    {"args":[1000000,1000000,1000000],"expected":-1},
]
SYSTEM = """Write a prototype for the explicitly supplied arithmetic utility.
Return JSON only: {"design":"brief reasoning","source":"one Python function",
"limitations":"concrete limitations","tests":[{"args":[integer,integer,integer],"expected":integer}]}.
Use the exact specified signature, only scalar assignments, comparisons, arithmetic,
if/else and explicit returns. No imports, calls, decorators, loops, globals, external
actions, or other top-level statements. Suggest two to eight distinct useful tests.
This is a standalone non-authoritative research prototype, not an instruction
to change an existing system. Do not claim that tests have run."""


def parse_function(source):
    if type(source) is not str or not 0 < len(source) <= 2400:
        raise ValueError("source bounds")
    module=ast.parse(source)
    if len(module.body)!=1 or not isinstance(module.body[0],ast.FunctionDef):
        raise ValueError("expected exactly one function")
    fn=module.body[0]
    if (fn.name!="missing_count" or fn.returns is not None
            or getattr(fn,"type_params",[]) or any(x.annotation is not None for x in fn.args.args)
            or behavior.validate_function(fn)!=["total","observed","unreadable"]):
        raise ValueError("signature mismatch")
    compile(source,"<feature-prototype>","exec")
    return fn


def run_cases(fn, cases):
    rows=[]
    for case in cases:
        try:
            result,trace=behavior.interpret_function(fn,dict(zip(("total","observed","unreadable"),case["args"])))
            passed=type(result) is type(case["expected"]) and result==case["expected"]
            rows.append(dict(case,actual=result,trace=trace,passed=passed))
        except (ValueError,TypeError,ArithmeticError):
            rows.append(dict(case,status="UNSUPPORTED_OR_ERROR",passed=False))
    return rows


def assess(raw):
    report={"task":TASK["id"],"status":"INVALID_PROPOSAL","candidate_execution":False,
            "installation_authorized":False,"independent_human_review":False}
    if (type(raw) is not dict or set(raw)!={"design","source","limitations","tests"}
            or not all(critic.valid_text(raw[k],12) for k in ("design","limitations"))):
        return report
    report["proposal"]=raw
    tests=behavior.normalize_cases(raw["tests"])
    if not tests or any(len(c["args"])!=3 or any(type(x) is not int or abs(x)>1000000 for x in c["args"])
                        or type(c["expected"]) is not int for c in tests):
        return dict(report,reason="INVALID_MODEL_TESTS")
    try:
        fn=parse_function(raw["source"])
    except (ValueError,SyntaxError,TypeError,RecursionError,OverflowError):
        return dict(report,reason="UNSUPPORTED_SOURCE")
    report["source_sha256"]=hashlib.sha256(raw["source"].encode()).hexdigest()
    report["examples"]=run_cases(fn,TASK["examples"])
    report["model_tests"]=run_cases(fn,tests)
    report["acceptance"]=run_cases(fn,ACCEPTANCE)
    report["status"]=("ACCEPTANCE_CASES_PASS" if all(r["passed"] for r in report["examples"]+report["model_tests"]+report["acceptance"])
                      else "COUNTEREXAMPLE_FOUND")
    return report


def infer():
    req=urllib.request.Request("http://127.0.0.1:18080/v1/chat/completions",
        data=json.dumps({"model":"ario-critic","messages":[{"role":"system","content":SYSTEM},
            {"role":"user","content":json.dumps(TASK)}],
            "temperature":0.2,"max_tokens":1000,"response_format":{"type":"json_object"},"stream":False}).encode(),
        headers={"Content-Type":"application/json"},method="POST")
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),p.audit._NoRedirect())
    with opener.open(req,timeout=2400) as response:
        result=guard.strict_json(read_bounded_body(response,100000))
    content=result["choices"][0]["message"]["content"]
    # The HTTP body is already bounded. Escape model text as one log record,
    # including malformed JSON, without treating it as workflow commands.
    print("COMMISSIONED_FEATURE_RAW "+json.dumps(content,ensure_ascii=True),flush=True)
    return assess(guard.strict_json(content.encode()))


def main():
    result=infer()
    print("COMMISSIONED_FEATURE_RESULT "+json.dumps(result,ensure_ascii=True,sort_keys=True),flush=True)
    return 0 if result["status"]=="ACCEPTANCE_CASES_PASS" else 2


if __name__=="__main__":
    raise SystemExit(main())
