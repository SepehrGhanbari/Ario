"""Bounded critique recall, retaining original opinions rather than voting on them."""
from collections import Counter
from dataclasses import asdict
from math import log
from pathlib import Path
import re

from research import ario_mci_archive_v01 as a
from research.ario_mci_archive_v02 import decode, ScanSession
from research import ario_mci_review_handoff as handoff
from research.w38_receipt_fd_guard import read_bounded_regular

SCHEMA = "ARIO-CRITIQUE-HANDOFF/1"
MAX_RECORD = 65536
MAX_SELECTED = 2
MAX_SCAN = 10000
MAX_QUERY_CHARS = 20000
MAX_QUERY_TERMS = 256
MAX_RELATED_SUMMARIES = 8
MAX_RELATED_SCAN_BYTES = 32 * 1024 * 1024
MAX_DOCUMENT_TOKENS = 1024
MAX_DOCUMENT_UNIQUE_TERMS = 512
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


def validate_archive_record(envelope):
    if type(envelope) is dict and type(envelope.get('payload')) is dict and envelope['payload'].get('schema')==handoff.SCHEMA:
        return handoff.validate(envelope)
    return validate(envelope)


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
                p = validate_archive_record(envelope)
                if p is None or "review_handoff" in p:
                    continue
            except (ValueError,UnicodeError,TypeError,KeyError,AttributeError,RecursionError):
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



_SEARCH_STOPWORDS = frozenset({
    "the","a","an","and","or","to","of","in","on","for","with","is","are","be","as",
    "by","from","that","this","it","can","should","could","would","will","then","than",
    "into","about","after","before","during","between","over","under","using","use",
    "used","does","do","did","has","have","had","we","you","they","he","she","i",
    "our","their","your","its","all","any","some","more","less","very","also",
    "و","در","از","به","که","را","با","برای","این","آن","یک","تا","اما","یا",
    "اگر","هم","است","بود","هست","شده","کرد","کند","کنند","باید","بر","روی",
    "بین","هر","همه","خود","من","تو","ما","شما","او","آنها","های","ها"
})


def _tokens(value):
    if type(value) is not str:
        return []
    normalized = (value.casefold().replace("ي","ی").replace("ك","ک")
                  .replace("\u200c","").replace("\u0640",""))
    return [token for token in re.findall(r"[^\W_]+", normalized, flags=re.UNICODE)
            if len(token) >= 2 and token not in _SEARCH_STOPWORDS]


def discover_related(store, snapshot, query, *, max_records=MAX_SCAN, limit=MAX_RELATED_SUMMARIES):
    """Find lexical candidates without requiring the producer's path/start subject.

    This is a disposable, full-scan BM25 hint over original records. It never
    treats ranking as contradiction, truth, authority, or a complete semantic search.
    """
    if (type(query) is not str or not 1 <= len(query.strip()) <= MAX_QUERY_CHARS
            or type(max_records) is not int or not 1 <= max_records <= MAX_SCAN
            or type(limit) is not int or not 1 <= limit <= MAX_RELATED_SUMMARIES):
        raise ValueError("invalid related critique query")
    query_terms = Counter(_tokens(query))
    if not query_terms:
        raise ValueError("related critique query has no searchable terms")
    if len(query_terms) > MAX_QUERY_TERMS:
        query_terms = Counter(dict(query_terms.most_common(MAX_QUERY_TERMS)))
    if store.open_snapshot(snapshot.head) != snapshot:
        raise ValueError("snapshot mismatch")
    scan = ScanSession(store,snapshot.head)
    documents = {}
    count = errors = gaps = total_bytes = 0
    page = {"done":False}
    while count < max_records and total_bytes < MAX_RELATED_SCAN_BYTES:
        remaining = MAX_RELATED_SCAN_BYTES-total_bytes
        if remaining < MAX_RECORD+1:
            break
        page = scan.page(max_records=min(256,max_records-count),
                         max_bytes=min(16*1024*1024,remaining))
        total_bytes += page["returned_bytes"]
        gaps += len(page["gaps"])
        for ref,raw in page["records"]:
            count += 1
            try:
                if len(raw) > MAX_RECORD+1:
                    raise ValueError("record too large")
                p = validate_archive_record(decode(raw))
                if p is None:
                    continue
                metadata = p.get("review_handoff", {})
                terms = _tokens(" ".join((p["kind"],p["source"]["path"],
                    p["source"]["anchor"],p["argument"],p["counterargument"],p["proposal"],
                    str(metadata.get("key","")), str(metadata.get("metadata",{}).get("topic","")))))
                tokens = Counter(terms[:MAX_DOCUMENT_TOKENS])
                if len(tokens)>MAX_DOCUMENT_UNIQUE_TERMS:
                    tokens = Counter(dict(tokens.most_common(MAX_DOCUMENT_UNIQUE_TERMS)))
                if tokens:
                    candidate={"id":p["fingerprint"],"ref":ref,"kind":p["kind"],
                        "source_path":p["source"]["path"],"source_start":p["source"]["start"],
                        "source_hash":p["source"]["source_hash"],
                        "tokens":tokens,"length":sum(tokens.values())}
                    old=documents.get(p["fingerprint"])
                    key=(candidate["source_path"],candidate["source_start"],
                         candidate["source_hash"],ref.record_sha256)
                    old_key=((old["source_path"],old["source_start"],
                              old["source_hash"],old["ref"].record_sha256)
                             if old is not None else None)
                    if old is None or key<old_key:
                        documents[p["fingerprint"]]=candidate
            except (ValueError,UnicodeError,TypeError,RecursionError):
                errors += 1
        if page["done"]:
            break
    if not documents:
        complete = bool(page["done"] and not errors and not gaps
                        and count < max_records+1 and total_bytes < MAX_RELATED_SCAN_BYTES)
        return {"query_sha256":a.sha(query.encode("utf-8")),
            "method":"BM25_LEXICAL_CANDIDATES_ONLY",
            "status":"SEARCHED_NO_LEXICAL_MATCH" if complete else "SEARCH_INCOMPLETE",
            "coverage":"COMPLETE_DECLARED_SCAN" if complete else "INCOMPLETE",
            "records_checked":count,"scan_bytes":total_bytes,
            "parse_errors":errors,"gaps":gaps,
            "candidate_count":0,"candidates":[],"negative_authoritative":False}
    df = Counter()
    for doc in documents.values():
        df.update(doc["tokens"].keys())
    average_length = sum(d["length"] for d in documents.values()) / len(documents)
    ranked = []
    for doc in documents.values():
        score = 0.0
        contributions = []
        for term in query_terms:
            frequency = doc["tokens"].get(term,0)
            if not frequency:
                continue
            inverse = log(1.0 + (len(documents)-df[term]+0.5)/(df[term]+0.5))
            denominator = frequency + 1.2*(1.0-0.75+0.75*doc["length"]/max(average_length,1.0))
            value = inverse*(frequency*2.2)/denominator
            score += value
            contributions.append((value,term))
        if score > 0:
            ranked.append({k:doc[k] for k in ("id","ref","kind","source_path")}
                | {"score":round(score,6),
                   "matched_terms":[term for _,term in sorted(contributions,key=lambda x:(-x[0],x[1]))[:16]]})
    ranked.sort(key=lambda item:(-item["score"],item["id"]))
    complete = bool(page["done"] and not errors and not gaps)
    status=("SEARCH_INCOMPLETE" if not complete else
            "CANDIDATES_FOUND" if ranked else "SEARCHED_NO_LEXICAL_MATCH")
    return {"query_sha256":a.sha(query.encode("utf-8")),
        "method":"BM25_LEXICAL_CANDIDATES_ONLY",
        "status":status,
        "coverage":"COMPLETE_DECLARED_SCAN" if complete else "INCOMPLETE",
        "records_checked":count,"scan_bytes":total_bytes,
        "parse_errors":errors,"gaps":gaps,
        "candidate_count":len(ranked),"candidates":ranked[:limit],
        "negative_authoritative":False}


def related_context(store, snapshot, query, workspace, *, selected=None):
    """Build a bounded Planner view from relevance-ranked original critique records."""
    result = discover_related(store,snapshot,query)
    candidates = result["candidates"]
    by_id = {item["id"]:item for item in candidates}
    if selected is None:
        selected_ids = tuple(item["id"] for item in candidates[:MAX_SELECTED])
    else:
        if (type(selected) is not tuple or len(selected)>MAX_SELECTED
                or len(set(selected))!=len(selected)
                or any(type(item) is not str or item not in by_id for item in selected)):
            raise ValueError("invalid related critique selection")
        selected_ids = selected
    opinions = []
    for ident in selected_ids:
        item = by_id[ident]
        p = validate_archive_record(decode(store.read_original(snapshot,item["ref"])))
        if p is None or p["fingerprint"] != ident:
            raise ValueError("related record changed")
        opinions.append({"id":ident,"source_ref":asdict(item["ref"]),
            "source":p["source"],"source_status":_current_source(workspace,p["source"]),
            "kind":p["kind"],"argument":p["argument"],
            "counterargument":p["counterargument"],"proposal":p["proposal"],
            "claim_truth":"UNKNOWN","retrieval_score":item["score"],
            "matched_terms":item["matched_terms"],
            "retrieval_method":result["method"]})
        if "review_handoff" in p:
            opinions[-1]["review_handoff"]=p["review_handoff"]
    body = {"schema":"ARIO-MCI/CRITIQUE-RELATED-CONTEXT/1",
        "source_id":snapshot.source_id,"head":snapshot.head,
        "query_sha256":result["query_sha256"],"retrieval_method":result["method"],
        "retrieval_status":result["status"],"coverage":result["coverage"],
        "records_checked":result["records_checked"],"scan_bytes":result["scan_bytes"],
        "parse_errors":result["parse_errors"],"gaps":result["gaps"],
        "candidate_count":result["candidate_count"],
        "omitted_count":max(0,result["candidate_count"]-len(opinions)),
        "negative_authoritative":False,
        "candidates":[{"id":item["id"],"kind":item["kind"],
            "source_path":item["source_path"],"score":item["score"],
            "matched_terms":item["matched_terms"]} for item in candidates[:MAX_RELATED_SUMMARIES]],
        "opinions":opinions,"authority":"NONE"}
    return {"record":body,"sha256":a.sha(a.canonical(body))}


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
    if type(body) is not dict:
        raise ValueError("invalid critique context identity")
    common={"source_id","head","coverage","records_checked","omitted_count","opinions","authority"}
    legacy=body.get("schema")=="ARIO-MCI/CRITIQUE-CONTEXT/1"
    related=body.get("schema")=="ARIO-MCI/CRITIQUE-RELATED-CONTEXT/1"
    expected=(common|{"schema","subject","matched_count"} if legacy else
        common|{"schema","query_sha256","retrieval_method","retrieval_status","scan_bytes",
                "parse_errors","gaps","candidate_count","negative_authoritative","candidates"} if related else set())
    if (not expected or set(body)!=expected or body["authority"]!="NONE"
            or body["coverage"] not in ("COMPLETE_DECLARED_SCAN","INCOMPLETE")
            or (legacy and not a._digest(body["subject"]))
            or (related and (not a._digest(body["query_sha256"])
                or body["retrieval_method"]!="BM25_LEXICAL_CANDIDATES_ONLY"
                or body["retrieval_status"] not in ("CANDIDATES_FOUND","SEARCHED_NO_LEXICAL_MATCH","SEARCH_INCOMPLETE")
                or body["negative_authoritative"] is not False
                or any(type(body[k]) is not int or body[k]<0 for k in
                       ("scan_bytes","parse_errors","gaps","candidate_count"))
                or body["scan_bytes"]>MAX_RELATED_SCAN_BYTES
                or type(body["records_checked"]) is not int or body["records_checked"]>MAX_SCAN
                or (body["coverage"]=="INCOMPLETE" and body["retrieval_status"]!="SEARCH_INCOMPLETE")
                or (body["coverage"]=="COMPLETE_DECLARED_SCAN" and
                    body["retrieval_status"]!=("CANDIDATES_FOUND" if body["candidate_count"] else "SEARCHED_NO_LEXICAL_MATCH"))
                or type(body["candidates"]) is not list
                or len(body["candidates"])!=min(body["candidate_count"],MAX_RELATED_SUMMARIES)))
            or (body["head"] is not None and not a._digest(body["head"]))
            or type(body["source_id"]) is not str or not a.SOURCE.fullmatch(body["source_id"])
            or type(body["records_checked"]) is not int or body["records_checked"]<0
            or type(body["omitted_count"]) is not int or body["omitted_count"]<0
            or type(body["opinions"]) is not list or len(body["opinions"])>MAX_SELECTED
            or len(a.canonical(body))>MAX_RECORD*2 or a.sha(a.canonical(body))!=envelope["sha256"]):
        raise ValueError("invalid critique context identity")
    ids=set()
    for opinion in body["opinions"]:
        required={"id","source_ref","source","source_status","kind","argument",
                  "counterargument","proposal","claim_truth"}
        optional={"retrieval_score","matched_terms","retrieval_method","review_handoff"}
        if (type(opinion) is not dict or not required<=set(opinion)
                or set(opinion)-required-optional
                or not a._digest(opinion["id"]) or opinion["id"] in ids
                or opinion["claim_truth"]!="UNKNOWN" or opinion["kind"] not in KINDS
                or opinion["source_status"] not in ("SOURCE_UNAVAILABLE","CURRENT_SOURCE_CHANGED",
                    "ANCHOR_MISMATCH","CURRENT_BYTES_AND_ANCHOR_MATCH")
                or any(not _text(opinion[k],1200,12) for k in ("argument","counterargument","proposal"))):
            raise ValueError("invalid opinion view")
        retrieval_fields=optional-{"review_handoff"}
        if "review_handoff" in opinion:
            h=opinion["review_handoff"]
            if (not related or type(h) is not dict or set(h)!={"record_type","key","metadata","memory_status","admission","claim_support","claim_truth","authority"}
                or h["record_type"] not in ("ORIGINAL_OPINION","REVIEW_DECISION","EXTERNAL_REPAIR_REPORT","EXTERNAL_CI_OBSERVATION")
                or (h["memory_status"],h["admission"],h["claim_support"],h["claim_truth"],h["authority"])!=("RECORDED","NOT_EVALUATED","NOT_ESTABLISHED","UNKNOWN","NONE")
                or type(h["metadata"]) is not dict or type(h["key"]) is not str):
                raise ValueError("invalid review handoff metadata")
        if set(opinion)&retrieval_fields and not retrieval_fields<=set(opinion):
            raise ValueError("partial lexical retrieval metadata")
        if "retrieval_score" in opinion:
            if (type(opinion["retrieval_score"]) not in (int,float)
                    or not 0 < opinion["retrieval_score"] < 1000
                    or opinion["retrieval_method"]!="BM25_LEXICAL_CANDIDATES_ONLY"
                    or type(opinion["matched_terms"]) is not list
                    or len(opinion["matched_terms"])>16
                    or any(not _text(t,80) for t in opinion["matched_terms"])):
                raise ValueError("invalid lexical retrieval metadata")
        ids.add(opinion["id"])
    if related:
        if (body["candidate_count"] < len(body["opinions"])
                or body["omitted_count"] != body["candidate_count"]-len(body["opinions"])):
            raise ValueError("related candidate count mismatch")
        candidate_ids=set()
        previous_key=None
        for item in body["candidates"]:
            if (type(item) is not dict or set(item)!={"id","kind","source_path","score","matched_terms"}
                    or not a._digest(item["id"]) or item["kind"] not in KINDS
                    or not _path(item["source_path"])
                    or type(item["score"]) not in (int,float) or not 0 < item["score"] < 1000
                    or type(item["matched_terms"]) is not list
                    or not 1<=len(item["matched_terms"])<=16
                    or any(not _text(t,80) for t in item["matched_terms"])):
                raise ValueError("invalid related critique candidate")
            if item["id"] in candidate_ids:
                raise ValueError("duplicate related critique candidate")
            candidate_ids.add(item["id"])
            key=(-item["score"],item["id"])
            if previous_key is not None and key<previous_key:
                raise ValueError("related candidates are not stably ranked")
            previous_key=key
        if not ids<=candidate_ids:
            raise ValueError("selected opinions missing from candidate summaries")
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
