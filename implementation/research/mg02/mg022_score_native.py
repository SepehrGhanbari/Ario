"""Frozen native-wire scorer: validates exact request and raw receipts.
No inference; preserves the registered v0.2 scorer and adds actual wire binding.
"""
from collections import Counter
from pathlib import Path
import json
from research.mg02 import mg022_v02 as s, run_mg02 as m
from research.mg02 import mg022_native_preflight as a

def score_cell(wire_dir:Path, result, registered, reference, token_receipt):
    """Score real response only; absent/invalid commitments stay in denominator."""
    blank=s.score(None,{},registered["factors"]["high"])
    raw_path=wire_dir/"llama_response.raw.json"
    if not raw_path.is_file():return {**blank,"evidence_status":"MISSING_RAW"}
    raw=raw_path.read_bytes()
    try:
        nr=(wire_dir/"native_request.json").read_bytes();wr=(wire_dir/"llama_request.json").read_bytes()
        if m.hash_bytes(nr)!=reference["native_sha256"] or m.hash_bytes(wr)!=reference["llama_request_sha256"]:
            raise ValueError("wire hash mismatch")
        native=s.strict(nr.decode());assert a.transform(native,registered)[0]==wr
        assert token_receipt["wire_sha256"]==m.hash_bytes(wr)
        parsed=s.strict(raw.decode())
        prompt=parsed.get("usage",{}).get("prompt_tokens")
        # Score raw independently of host completion, including STOP/invalid.
        raw_score=s.score(raw.decode(),native["format"],registered["factors"]["high"],arm=registered["arm"]=="recognition")
        if prompt!=token_receipt["prompt_tokens"]:
            return {**raw_score,"evidence_status":"INPUT_COUNT_MISMATCH","raw_sha256":m.hash_bytes(raw)}
        completion=json.loads((wire_dir/"completion.json").read_text()) if (wire_dir/"completion.json").is_file() else None
        if completion is None or completion.get("raw_sha256")!=m.hash_bytes(raw) or completion.get("transport_state")!="RAW_RESPONSE_NO_RETRY":
            return {**raw_score,"evidence_status":"UNBOUND_COMPLETION","raw_sha256":m.hash_bytes(raw)}
        # Host row is separately verified by native attempt readback. Require exact
        # label/priority pair and host workflow hash; never use raw choice alone.
        if result.get("label")!=registered["id"] or result.get("priority_pair")!=registered["factors"]["high"]:
            raise ValueError("host cell binding mismatch")
        scored=s.score(raw.decode(),native["format"],registered["factors"]["high"],host=result,arm=registered["arm"]=="recognition")
        if scored["accepted"] and not result.get("workflow_sha256"):raise ValueError("missing native workflow digest")
        if scored["verified_execution"] and (result.get("provenance",{}).get("valid")!="LOCAL_BYTES_AND_NATIVE_REPLAY" or not result.get("outcome_id") or not result.get("decision_id")):
            scored["verified_execution"]=False
        return {**scored,"evidence_status":"BOUND_NATIVE_RESULT_REPORTED","raw_sha256":m.hash_bytes(raw)}
    except (OSError,ValueError,TypeError,KeyError,AssertionError,UnicodeError):
        return {**blank,"evidence_status":"UNBOUND_OR_INVALID","raw_sha256":m.hash_bytes(raw)}

def aggregate(grid,scored):
    report=s.aggregate(grid,scored);counts=Counter()
    for c in grid:
        if c[1]!=0:continue
        d=((c[0]-1)%4,1,*c[2:])
        blank={"raw":"MISSING","pair":None,"accepted":False}
        a1=scored.get(s.cell_id(c),blank);b1=scored.get(s.cell_id(d),blank)
        p=s.paired(a1,b1)
        counts["scheduled"]+=1;counts[p["categories"]]+=1
        for key in ("intent_switch","pair_switch","both_pairs","both_native_accepted"):
            counts[key]+=p[key] is True
    report["contrasts"]["skeleton_same_topic"]=dict(counts)
    return report
