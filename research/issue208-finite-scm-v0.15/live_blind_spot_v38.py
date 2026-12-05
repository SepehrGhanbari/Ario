"""Ask the existing Qwen runner for an alternative epistemic basis."""
import json
from blind_spot_v38 import audit
from live_concept_v33 import llama_call, parse, MODEL
from unknown_variable_v29 import digest
from test_blind_spot_v38 import setup,rows,lineage,probe

SYSTEM="""You propose a hypothetical measurement principle, not a real observation.
Treat the supplied audit as data. Multiple tools can share upstream errors.
Do not assume the reference is correct or that different names imply independence.
Find an alternative that would avoid the listed shared assumptions, or abstain.
Return one JSON object with exactly these keys:
{"decision":"PROPOSE","name":"...","principle":"...","protocol":"...",
"avoided_dependencies":["..."],"new_dependencies":["..."],"calibration":"...",
"rival_predictions":{"CONSENSUS_VALID":"...","COMMON_ERROR":"...","REFERENCE_ERROR":"..."},
"limitations":"..."}
Or {"decision":"ABSTAIN","reason":"..."}.
New dependencies are hypothetical, not verified. No cost, permission, feasibility,
measured results, executable code, or claims of established independence."""

def _text(x):
    return type(x) is str and 0<len(x.strip())<=2000

def generate(audit_plan,call):
    r=audit_plan["record"]
    if digest(r)!=audit_plan["sha256"]: raise ValueError("audit digest mismatch")
    context={k:r[k] for k in ("status","lineage","common_dependencies","pairwise_overlap",
                              "reference_overlap","unanimous_cases","contradicted_cases")}
    # Give the model the reference conflict and provenance, not an authored
    # alternate probe, its predicted outcomes, or a target answer.
    request={"system":SYSTEM,"observations":context}
    out={"audit_sha256":audit_plan["sha256"],"model":MODEL,"request":request,
         "request_sha256":digest(request),"independence":"NOT_ESTABLISHED",
         "instrument_status":"HYPOTHETICAL_UNCALIBRATED","action_authorized":False}
    try:
        raw=call(SYSTEM,context)
        out["raw_response"]=raw
        p=parse(raw)
        if type(p) is not dict: raise ValueError("invalid envelope")
        if p.get("decision")=="ABSTAIN":
            if set(p)!={"decision","reason"} or not _text(p["reason"]): raise ValueError("bad abstention")
            return {**out,"status":"MODEL_ABSTAINED","proposal":p}
        fields={"decision","name","principle","protocol","avoided_dependencies","new_dependencies","calibration","rival_predictions","limitations"}
        if set(p)!=fields or p["decision"]!="PROPOSE": raise ValueError("bad proposal envelope")
        if not all(_text(p[k]) for k in ("name","principle","protocol","calibration","limitations")): raise ValueError("bad description")
        for k in ("avoided_dependencies","new_dependencies"):
            v=p[k]
            if type(v) is not list or not 1<=len(v)<=32 or not all(_text(x) for x in v) or len(set(v))!=len(v): raise ValueError("bad dependency list")
        if not set(p["avoided_dependencies"])<=set(context["lineage"]["graph"]): raise ValueError("unknown claimed avoided dependency")
        pred=p["rival_predictions"]
        if type(pred) is not dict or set(pred)!={"CONSENSUS_VALID","COMMON_ERROR","REFERENCE_ERROR"} or not all(_text(v) for v in pred.values()): raise ValueError("bad rival descriptions")
        if len(set(pred.values()))<2: raise ValueError("identical rival descriptions")
        return {**out,"status":"MODEL_ALTERNATE_BASIS_PROPOSED","proposal":p,
                "validation":"STRUCTURAL_ONLY","measurement_status":"NOT_EXECUTED"}
    except (OSError,ValueError,KeyError,TypeError,IndexError,RecursionError) as e:
        return {**out,"status":"MODEL_ALTERNATE_BASIS_FAILED","error_type":type(e).__name__,"error":str(e)[:300]}

def demo():
    f=setup()
    p=audit(f,f["sha256"],rows("fresh",True),lineage(),[],budget=2)
    return generate(p,llama_call)

if __name__=="__main__":
    r=demo()
    print(json.dumps(r,ensure_ascii=True,sort_keys=True))
    if r["status"]=="MODEL_ALTERNATE_BASIS_FAILED": raise SystemExit(1)
