"""Future MG-02.2 single-cell execution seam. Not used in preflight.

No executable CLI or automatic workflow dispatch. The caller must supply an
explicitly authorised, verified exact freeze plus a raw-response transport.
The preflight has no provider at all. This reusable seam controls byte equality,
durable dispatch/response preservation and fail-closed recovery. A later authorised
runner must verify the model/runtime bytes, frozen scope and cohort before calling.
"""
from pathlib import Path
import json
from research.mg02 import mg022_native_preflight as a, run_mg02 as m, mg022_v02 as spec

def provider(frozen, token_receipt, exact_native, exact_wire, raw_transport):
    """Construct a one-attempt provider; never retries unknown completion.
    raw_transport must send exactly the supplied bytes and return raw bytes;
    injected transports are for offline controls only. No default HTTP transport.
    """
    used=False
    def run(folder,cell,schema,native,wire):
        nonlocal used
        if used:raise ValueError("provider already attempted")
        if frozen!="READY_APPROVED_FOR_THIS_CELL":raise ValueError("no approved frozen execution")
        if native!=exact_native or wire!=exact_wire:raise ValueError("native/model wire drift")
        if token_receipt["wire_sha256"]!=m.hash_bytes(wire):raise ValueError("token receipt mismatch")
        n=token_receipt["prompt_tokens"]
        if n!=token_receipt["tokenize_count"] or n+m.MAX_OUTPUT+m.RESERVE>m.CTX:raise ValueError("token budget mismatch")
        # Persist before external dispatch: any interruption from this point is
        # UNKNOWN completion and may not be automatically replayed.
        a.dump(folder/"dispatch.json",{"id":cell["id"],"wire_sha256":m.hash_bytes(wire),
               "native_sha256":m.hash_bytes(native),"prompt_tokens":n,"state":"DISPATCHED_COMPLETION_UNKNOWN"})
        used=True
        raw=raw_transport(wire)
        # Raw response captured and fsynced *before* parsing, usage or stripping.
        result=a.response_after_durable_capture(raw,folder,cell,schema,filename="llama_response.raw.json")
        actual=spec.strict(raw.decode())
        if actual.get("usage",{}).get("prompt_tokens")!=n:
            raise ValueError("actual input matches not established")
        a.dump(folder/"completion.json",{"raw_sha256":m.hash_bytes(raw),
            "transport_state":"RAW_RESPONSE_NO_RETRY","prompt_tokens":n})
        return result
    return run
