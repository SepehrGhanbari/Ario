"""Ask the same local model for a bounded, unexecuted strategy hypothesis."""
import argparse
import json
from pathlib import Path
import tempfile
from urllib.request import OpenerDirector

import decision_repair_strategy_probe as s

b=s.b
FIELDS=("name","trigger","procedure","falsifier","budget_stop")
SYSTEM=("You are considering observed model decision episodes. Propose one different, low-cost "
        "way to test or resolve a specific error. Do not choose from a preset strategy list, just "
        "give a concrete procedure. Do not infer internal causes; state a falsifier. Do not execute. "
        "The previous alternatives simply reread the source locations or supplied the same verified "
        "counts. Do not just say repeat, consult another model, or vote. Stop after one bounded "
        "observation or explain why further review is unhelpful. Respond with the small JSON object.")


def extract_valid_candidate(raw):
    if type(raw) is not dict or set(raw)!=set(FIELDS):
        return None
    if any(type(v) is not str or not 6<=len(v.strip())<=240 for v in raw.values()):
        return None
    return raw


def run(receipt,port):
    data_bytes=receipt.read_bytes()
    data=json.loads(data_bytes)
    if data["scope"]!="SHADOW_ONLY" or data["authority"]!="NONE" or data["planner_commit"]!=b.HEAD:
        raise ValueError("invalid scope")
    inputs=[]
    for row in data["rows"]:
        inputs.append({"case":row["case"],"observed_expected":row["implied"],
                       "first_choice":row["initial"]["choice"],"decision_record":row["initial"]["native_choice_record"],
                       "alternatives":{k:{"choice":v["choice"],"tokens":v["tokens"],
                                           "record":v["native_choice_record"]}
                                       for k,v in row["arms"].items()}})
    schema={"type":"object","properties":{k:{"type":"string","minLength":6,"maxLength":240} for k in FIELDS},
            "required":list(FIELDS),"additionalProperties":False}
    messages=[{"role":"system","content":SYSTEM},{"role":"user","content":b.wire_json(inputs).decode()}]
    original=OpenerDirector.open
    def deadline(client,request,*args,**kwargs):
        kwargs["timeout"]=180
        return original(client,request,*args,**kwargs)
    with b.patch.object(OpenerDirector,"open",deadline):
        sent,raw,envelope=b._local_chat(messages,schema,593,port)
    try:
        val=json.loads(envelope["message"]["content"],
                       object_pairs_hook=s.q.native._inspection_unique_pairs)
    except (ValueError,KeyError,TypeError):
        val=None
    proposal=extract_valid_candidate(val) if envelope["done_reason"]!="length" else None
    answer={"proposal":proposal,"status":"UNTESTED_MODEL_HYPOTHESIS" if proposal else "UNVALIDATED",
            "input_receipt_sha256":b.pin(data_bytes),"observed_records":[r["decision_record"] for r in inputs],
            "request_sha256":b.pin(sent),"raw_response_sha256":b.pin(raw),
            "usage":json.loads(raw).get("usage",{}),"authority":"NONE","actions_executed":0}
    with tempfile.TemporaryDirectory(prefix="ario-hypothesis-") as name:
        root=Path(name);work=root/"workspace";work.mkdir()
        exp=b.Experience(root/"history",work,root/"unexecuted.jsonl",SYSTEM)
        try:
            key=exp.choice_only({"strategy_hypothesis_shadow":answer},answer["status"])
        finally:exp.close()
        exp=b.Experience(root/"history",work,root/"unexecuted.jsonl",SYSTEM)
        try:
            assert exp.rows[0]["sha256"]==key
            assert exp.rows[0]["payload"]["choice"]["strategy_hypothesis_shadow"]==answer
            assert not exp.ledger.exists()
        finally:exp.close()
    assert b.pin(receipt.read_bytes())==answer["input_receipt_sha256"]
    return {**answer,"native_choice_record":key}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("receipt",type=Path)
    p.add_argument("--port",type=int,default=17874)
    a=p.parse_args()
    print(json.dumps(run(a.receipt,a.port),indent=2))
