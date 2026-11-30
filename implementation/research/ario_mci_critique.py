"""Bounded critique recall, retaining original opinions rather than voting on them."""
from dataclasses import asdict
from pathlib import Path
import re

from research import ario_mci_archive_v01 as a
from research.ario_mci_archive_v02 import decode, ScanSession
from research.w38_receipt_fd_guard import read_bounded_regular

SCHEMA = "ARIO-CRITIQUE-HANDOFF/1"
MAX_RECORD = 65536
MAX_SELECTED = 2
MAX_SCAN = 10000
KINDS = ("PHILOSOPHICAL", "TECHNICAL", "RESEARCH")
STANCES = ("AGREE", "DISAGREE", "REVISE", "UNRESOLVED")


def _text(value, limit, minimum=1):
    return (type(value) is str and minimum <= len(value.strip()) <= len(value) <= limit
            and not any(ord(c) < 32 and c not in "\n\t" for c in value))


def _path(value):
    return (type(value) is str and len(value) <= 512 and
            all(re.fullmatch(r"[\w. -]+", part) and part not in (".", "..")
                for part in value.split("/")))


def validate(envelope):
    if type(envelope) is not dict or set(envelope) != {"payload", "sha256"}:
        raise ValueError("invalid critique envelope")
    p = envelope["payload"]
    fields = {"schema","repository","model","source","subject","fingerprint","kind",
              "argument","counterargument","proposal","routing_status","run_id",
              "coverage","publication_status"}
    if (type(p) is not dict or set(p) != fields or p["schema"] != SCHEMA
            or p["repository"] != "SepehrGhanbari/Ario"
            or not _text(p["model"],200) or p["kind"] not in KINDS
            or any(not _text(p[k],1200,12) for k in ("argument","counterargument","proposal"))
            or type(p["run_id"]) is not int or p["run_id"] < 1
            or p["coverage"] != "BOUNDED_SOURCE_WINDOW"
            or p["publication_status"] != "NOT_ASSERTED"
            or p["routing_status"] not in ("RELATED_EVIDENCE_MATCH","NO_TOPIC_SELECTED","RELATED_UNVERIFIED")
            or len(a.canonical(envelope)) > MAX_RECORD
            or a.sha(a.canonical(p)) != envelope["sha256"]):
        raise ValueError("invalid critique payload or digest")
    s = p["source"]
    if (type(s) is not dict or set(s) != {"head","path","start","line","anchor","source_hash"}
            or type(s["head"]) is not str or not re.fullmatch("[0-9a-f]{40}",s["head"])
            or not _path(s["path"]) or not a._digest(s["source_hash"])
            or type(s["start"]) is not int or type(s["line"]) is not int
            or not 1 <= s["start"] <= s["line"] < s["start"]+65
            or not _text(s["anchor"],7800)):
        raise ValueError("invalid critique source")
    subject = a.sha((s["path"]+"\0"+str(s["start"])).encode("utf-8"))
    import json
    values = [p["kind"],s["anchor"],p["argument"],p["counterargument"],p["proposal"]]
    # Same UTF-8 canonical fingerprint as the producer, not the envelope hash.
    fingerprint = a.sha(json.dumps([" ".join(v.split()) for v in values],
        sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8"))
    if p["subject"] != subject or p["fingerprint"] != fingerprint:
        raise ValueError("critique identity mismatch")
    return p


def retain(store, snapshot, envelope):
    validate(envelope)
    return store.append_batch(snapshot, a.canonical(envelope)+b"\n")


def discover(store, snapshot, subject, *, max_records=MAX_SCAN):
    """Scan originals, do not rank by age, model power or agreement.
    Exact fingerprints identify distinct text, not semantic contradiction.
    If too many match, expose all bounded identities for explicit selection.
    """
    if not a._digest(subject) or type(max_records) is not int or not 1 <= max_records <= MAX_SCAN:
        raise ValueError("invalid critique discovery")
    if store.open_snapshot(snapshot.head) != snapshot:
        raise ValueError("snapshot mismatch")
    scan = ScanSession(store,snapshot.head)
    matches, seen = [], set()
    count = errors = gaps = 0
    while count < max_records:
        page = scan.page(max_records=min(256,max_records-count))
        gaps += len(page["gaps"])
        for ref,raw in page["records"]:
            count += 1
            try:
                if len(raw) > MAX_RECORD+1:
                    raise ValueError("record too large")
                envelope = decode(raw)
                p = validate(envelope)
            except (ValueError,UnicodeError,TypeError,RecursionError):
                errors += 1
                continue
            if p["subject"] == subject and p["fingerprint"] not in seen:
                seen.add(p["fingerprint"])
                matches.append(ref)
        if page["done"]:
            break
    return {"refs": tuple(matches), "coverage": "COMPLETE_DECLARED_SCAN" if
            page["done"] and not errors and not gaps else "INCOMPLETE",
            "records_checked": count,"parse_errors":errors,"gaps":gaps}


def _current_source(workspace, source):
    root = Path(workspace).resolve()
    path = root / source["path"]
    try:
        if path.resolve() != path or root not in path.parents:
            return "SOURCE_UNAVAILABLE"
        raw = read_bounded_regular(path,512000)
        if a.sha(raw) != source["source_hash"]:
            return "CURRENT_SOURCE_CHANGED"
        lines = raw.decode("utf-8").splitlines()
        if source["line"] > len(lines) or lines[source["line"]-1] != source["anchor"]:
            return "ANCHOR_MISMATCH"
        return "CURRENT_BYTES_AND_ANCHOR_MATCH"
    except (OSError,ValueError,UnicodeError):
        return "SOURCE_UNAVAILABLE"


def context(store, snapshot, subject, workspace, *, selected=None):
    """Explicit subject scope; retain all originals even when focus is small."""
    result = discover(store,snapshot,subject)
    refs = result["refs"]
    if selected is None:
        if len(refs) > MAX_SELECTED:
            raise ValueError("more distinct opinions than focus; nominate references explicitly")
        selected = refs
    if (type(selected) is not tuple or len(selected)>MAX_SELECTED or
            len(set(selected)) != len(selected) or any(r not in refs for r in selected)):
        raise ValueError("invalid critique focus")
    opinions = []
    for ref in selected:
        p = validate(decode(store.read_original(snapshot,ref)))
        source_status = _current_source(workspace,p["source"])
        opinions.append({"id":p["fingerprint"],"source_ref":asdict(ref),"source":p["source"],
            "source_status":source_status,"kind":p["kind"],"argument":p["argument"],
            "counterargument":p["counterargument"],"proposal":p["proposal"],
            "claim_truth":"UNKNOWN"})
    # Stable ordering independent of which critic ran most recently.
    opinions.sort(key=lambda x:x["id"])
    body = {"schema":"ARIO-MCI/CRITIQUE-CONTEXT/1","source_id":snapshot.source_id,
            "head":snapshot.head,"subject":subject,"coverage":result["coverage"],
            "records_checked":result["records_checked"],"matched_count":len(refs),
            "omitted_count":len(refs)-len(opinions),"opinions":opinions,
            "authority":"NONE"}
    return {"record":body,"sha256":a.sha(a.canonical(body))}


def view(envelope):
    if type(envelope) is not dict or set(envelope)!={"record","sha256"}:
        raise ValueError("invalid critique context")
    body = envelope["record"]
    if (type(body) is not dict or set(body)!={"schema","source_id","head","subject","coverage",
            "records_checked","matched_count","omitted_count","opinions","authority"}
            or body["schema"]!="ARIO-MCI/CRITIQUE-CONTEXT/1" or body["authority"]!="NONE"
            or body["coverage"] not in ("COMPLETE_DECLARED_SCAN","INCOMPLETE")
            or not a._digest(body["subject"]) or (body["head"] is not None and not a._digest(body["head"]))
            or type(body["source_id"]) is not str or not a.SOURCE.fullmatch(body["source_id"])
            or type(body["opinions"]) is not list or len(body["opinions"])>MAX_SELECTED
            or len(a.canonical(body))>MAX_RECORD*2 or a.sha(a.canonical(body))!=envelope["sha256"]):
        raise ValueError("invalid critique context identity")
    ids=set()
    for opinion in body["opinions"]:
        if (type(opinion) is not dict or set(opinion)!={"id","source_ref","source","source_status",
                "kind","argument","counterargument","proposal","claim_truth"}
                or not a._digest(opinion["id"]) or opinion["id"] in ids
                or opinion["claim_truth"]!="UNKNOWN" or opinion["kind"] not in KINDS
                or opinion["source_status"] not in ("SOURCE_UNAVAILABLE","CURRENT_SOURCE_CHANGED",
                    "ANCHOR_MISMATCH","CURRENT_BYTES_AND_ANCHOR_MATCH")
                or any(not _text(opinion[k],1200,12) for k in ("argument","counterargument","proposal"))):
            raise ValueError("invalid opinion view")
        ids.add(opinion["id"])
    return body


def assessment_schema(body, observation=None):
    ids=[o["id"] for o in body["opinions"]]
    if not ids:
        return {"type":"array","maxItems":0}
    text={"type":"string","minLength":1,"maxLength":700}
    nullable={"anyOf":[{"type":"null"},text]}
    quote={"type":"string","minLength":8,"maxLength":512}
    paths=sorted({r["path"] for r in (observation or {}).get("planning_context",[])})
    path={"enum":paths} if paths else {"type":"string"}
    basis={"type":"object","properties":{"path":path,"quote":quote},
           "required":["path","quote"],"additionalProperties":False}
    basis_options=[{"type":"null"},basis] if observation is None or paths else [{"type":"null"}]
    properties={"id":{"enum":ids},"stance":{"enum":list(STANCES)},"reason":text,
                "replacement":nullable,"basis":{"anyOf":basis_options}}
    return {"type":"array","maxItems":len(ids),"items":{"type":"object","properties":properties,
        "required":list(properties),"additionalProperties":False}}


def assess(body, proposed, observation):
    """Retain independently valid items. Ambiguous duplicate IDs are all rejected."""
    ids={o["id"] for o in body["opinions"]}
    result={"status":"NOT_REPORTED","items":[],"claim_truth":"UNKNOWN"}
    if proposed is None:
        return result
    if type(proposed) is not list or len(proposed)>len(ids):
        return {"status":"INVALID_ASSESSMENT","items":[],"claim_truth":"UNKNOWN"}
    counts={}
    for item in proposed:
        if type(item) is dict and type(item.get("id")) is str:
            counts[item["id"]]=counts.get(item["id"],0)+1
    rejected=[]
    for index,item in enumerate(proposed):
        if (type(item) is not dict or set(item)!={"id","stance","reason","replacement","basis"}
                or type(item["id"]) is not str or item["id"] not in ids or counts[item["id"]]!=1
                or item["stance"] not in STANCES or not _text(item["reason"],700)
                or (item["stance"]=="REVISE" and not _text(item["replacement"],700))
                or (item["stance"]!="REVISE" and item["replacement"] is not None)):
            rejected.append({"index":index,"reason":"INVALID_OR_DUPLICATE_ITEM"})
            continue
        basis=item["basis"]
        binding="ARGUMENT_ONLY"
        if basis is not None:
            if (type(basis) is not dict or set(basis)!={"path","quote"}
                    or type(basis["path"]) is not str or not _text(basis["quote"],512,8)):
                rejected.append({"index":index,"reason":"INVALID_BASIS"})
                continue
            matches=[r for r in observation.get("planning_context",[])
                     if r["path"]==basis["path"] and basis["quote"] in r["content"]]
            if len(matches)!=1:
                rejected.append({"index":index,"reason":"BASIS_NOT_IN_SENT_CONTEXT"})
                continue
            binding="EXACT_SENT_QUOTE"
            digest=matches[0].get("source_sha256")
            basis={**basis,"context_sha256":a.sha(matches[0]["content"].encode("utf-8")),
                   "source_sha256":digest if a._digest(digest) else None}
        result["items"].append({**item,"basis":basis,"basis_status":binding,
                                "claim_truth":"UNKNOWN"})
    result["status"]=("PARTIAL_ASSESSMENT" if rejected and result["items"] else
                      "INVALID_ASSESSMENT" if rejected else
                      "REPORTED_EVALUATION" if result["items"] else "NOT_REPORTED")
    result["unassessed_ids"]=sorted(ids-{item["id"] for item in result["items"]})
    result["rejected_items"]=rejected
    return result


MAX_PRIOR_PER_OPINION = 4


def historical_assessment(body, items):
    """Validate retained reports; an old quote is never a current-context match.

    Idempotent because the cycle and Planner both validate the historical view.
    Legacy reports lack a complete-source digest; preserve that as unknown.
    """
    if type(items) is not list or len(items)>MAX_SELECTED*MAX_PRIOR_PER_OPINION:
        raise ValueError("invalid prior critique assessment")
    ids={o["id"] for o in body["opinions"]}
    seen=set()
    counts={}
    clean=[]
    for item in items:
        if (type(item) is not dict or set(item)!={"id","stance","reason","replacement",
                "basis","basis_status","claim_truth","prior_choice_sha256"}
                or type(item["id"]) is not str or item["id"] not in ids
                or item["stance"] not in STANCES or not _text(item["reason"],700)
                or item["claim_truth"]!="UNKNOWN" or not a._digest(item["prior_choice_sha256"])
                or item["basis_status"] not in ("ARGUMENT_ONLY","EXACT_SENT_QUOTE","HISTORICAL_SENT_QUOTE")
                or (item["stance"]=="REVISE" and not _text(item["replacement"],700))
                or (item["stance"]!="REVISE" and item["replacement"] is not None)):
            raise ValueError("invalid prior critique assessment item")
        key=(item["id"],item["prior_choice_sha256"])
        counts[item["id"]]=counts.get(item["id"],0)+1
        if key in seen or counts[item["id"]]>MAX_PRIOR_PER_OPINION:
            raise ValueError("duplicate or excess historical assessment")
        basis=item["basis"]
        entry=dict(item)
        if item["basis_status"]=="ARGUMENT_ONLY":
            if basis is not None:
                raise ValueError("invalid prior basis")
        else:
            if (type(basis) is not dict or set(basis) not in (
                    {"path","quote","context_sha256"},
                    {"path","quote","context_sha256","source_sha256"})
                    or not _path(basis["path"]) or not _text(basis["quote"],512,8)
                    or not a._digest(basis["context_sha256"])
                    or (basis.get("source_sha256") is not None
                        and not a._digest(basis["source_sha256"]))):
                raise ValueError("invalid prior basis")
            entry["basis"]={**basis,"source_sha256":basis.get("source_sha256")}
            entry["basis_status"]="HISTORICAL_SENT_QUOTE"
        clean.append(entry)
        seen.add(key)
    return clean
