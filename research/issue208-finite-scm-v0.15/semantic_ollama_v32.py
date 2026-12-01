"""Optional local Ollama semantic model adapter, no Planner invocation.

Reuse Ario's existing loopback transport/framing and bounded JSON parser.
The caller chooses model and endpoint; no network call occurs on import.
"""
import json
import urllib.request
from semantic_review_v32 import CLARIFY_GENERATOR,CLARIFY_CRITIC

def local_model(model,ollama_url="http://127.0.0.1:11600",timeout=300):
    from ario_planner import (_local_ollama_endpoint,_open_local_ollama,
        _validate_ollama_response_framing,_inspection_unique_pairs,MAX_RESPONSE_BYTES)
    from bounded_json import loads_bounded
    if type(model) is not str or not model.strip() or len(model)>200:
        raise ValueError("Invalid model")
    if type(timeout) is not int or not 1<=timeout<=1800:raise ValueError("Invalid timeout")
    endpoint=_local_ollama_endpoint(ollama_url)
    def call(system,data):
        fmt="json"
        # A smaller response grammar prevents source-ID and patch invention
        # in clarification-only mode. It does not guarantee semantic quality.
        if system==CLARIFY_GENERATOR:
            fmt={"type":"object","properties":{"readings":{"type":"array","maxItems":3,
                 "items":{"type":"object","properties":{"meaning":{"type":"string"},"quote":{"type":"string"}},
                          "required":["meaning","quote"],"additionalProperties":False}}},
                 "required":["readings"],"additionalProperties":False}
        elif system==CLARIFY_CRITIC:
            n=len(data["readings"])
            fmt={"type":"object","properties":{"critiques":{"type":"array","minItems":n,"maxItems":n,
                 "items":{"type":"object","properties":{"counterexample":{"type":"string"},"question":{"type":"string"},
                          "counterquote":{"type":["string","null"]}},
                          "required":["counterexample","question","counterquote"],"additionalProperties":False}}},
                 "required":["critiques"],"additionalProperties":False}
        body=json.dumps({"model":model,"stream":False,"format":fmt,
                         "options":{"temperature":0},
                         "messages":[{"role":"system","content":system},
                                     {"role":"user","content":json.dumps(data,ensure_ascii=False)}]},
                        ensure_ascii=False).encode("utf-8")
        req=urllib.request.Request(endpoint,data=body,method="POST",
                headers={"Content-Type":"application/json","Accept":"application/json"})
        with _open_local_ollama(req,timeout=timeout) as response:
            expected=_validate_ollama_response_framing(response)
            raw=response.read(MAX_RESPONSE_BYTES+1)
            remaining=getattr(response,"length",None)
        if len(raw)>MAX_RESPONSE_BYTES or (expected is not None and len(raw)!=expected) or (type(remaining) is int and remaining>0):
            raise ValueError("Incomplete or oversized model response")
        envelope=loads_bounded(raw.decode("utf-8"),object_pairs_hook=_inspection_unique_pairs)
        if envelope.get("done") is not True or envelope.get("done_reason")=="length":
            raise ValueError("Incomplete model response")
        return loads_bounded(envelope["message"]["content"],object_pairs_hook=_inspection_unique_pairs)
    return call
