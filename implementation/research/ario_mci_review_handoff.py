"""Adapter for retained review documents, not a producer or evidence-admission engine."""
import base64
import hashlib
import json
import re
from pathlib import Path
from research import ario_mci_archive_v01 as a
from research.ario_mci_archive_v02 import decode, ScanSession
from research.w38_receipt_fd_guard import read_bounded_regular

HANDOFF = "Resources/2026-11-30_ARIO_CRITIQUE_REVIEW_HANDOFF.json"
OBS = "Resources/2026-11-30_ARIO_CRITIQUE_CI_OBSERVATION.json"
HANDOFF_BLOB = "8e2ff3b68e3f1e50499c6139c92abf24309fc864"
HANDOFF_REV = "aed2b3b2d39df12331fe4f2f8aeb11555c7b0a79"
OBS_REV = "66e6f32cdcc5bf23ba3f6f2f0cd90c57826e9567"
OBS_BLOB = "fea72291bf5c80c93681366a3edc509cb9b00494"
SCHEMA = "ARIO-MCI/REVIEW-HANDOFF-RECORD/1"
MAX_BYTES = 65536

def envelope(payload):
    return {"payload":payload,"sha256":a.sha(a.canonical(payload))}

def source(raw, path, head, needle):
    lines=raw.decode("utf-8").splitlines()
    hits=[(i,line) for i,line in enumerate(lines,1) if needle in line]
    if len(hits)!=1:
        raise ValueError("ambiguous source anchor")
    i,line=hits[0]
    return {"head":head,"path":path,"start":i,"line":i,"anchor":line,
            "source_hash":a.sha(raw)}

def build_records(root):
    """Materialize an exact pinned historical handoff plus distinct attributed rows."""
    root=Path(root).resolve()
    raw=read_bounded_regular(root/HANDOFF,MAX_BYTES)
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if blob!=HANDOFF_BLOB:
        raise ValueError("handoff differs from pinned main blob")
    observed=read_bounded_regular(root/OBS,MAX_BYTES)
    if hashlib.sha1(b"blob "+str(len(observed)).encode()+b"\0"+observed).hexdigest()!=OBS_BLOB:
        raise ValueError("CI observation differs from pinned blob")
    obj=decode(raw)
    ci=decode(observed)
    if obj["schema"]!="ARIO-CRITIQUE-REVIEW-HANDOFF-0.1" or ci["schema"]!="ARIO-EXTERNAL-REVIEW-OBSERVATION/1":
        raise ValueError("unsupported handoff")
    records=[]
    def add(record_type, key, src, kind, arg, counter, proposal, meta):
        p={"schema":SCHEMA,"record_type":record_type,"key":key,"source":src,
           "kind":kind,"argument":arg,"counterargument":counter,"proposal":proposal,
           "metadata":meta,"memory_status":"RECORDED","admission":"NOT_EVALUATED",
           "claim_support":"NOT_ESTABLISHED","claim_truth":"UNKNOWN","authority":"NONE"}
        records.append(envelope(p))
    for path, data, head in ((HANDOFF,raw,HANDOFF_REV),(OBS,observed,OBS_REV)):
        records.append(envelope({"schema":SCHEMA,"record_type":"ORIGINAL_DOCUMENT",
            "path":path,"head":head,"raw_sha256":a.sha(data),
            "raw_base64":base64.b64encode(data).decode("ascii")}))
    opinions={}
    for doc in obj["original_documents"][:2]:
        src=source(raw,HANDOFF,HANDOFF_REV,'"id": "'+doc["id"]+'"')
        body=doc["body"]
        if doc["id"]=="issue-479":
            sections=[("memory","PHILOSOPHICAL",body)]
        else:
            sections=[]
            for part in re.split(r"\n\n(?=\*\*(?:PHILOSOPHICAL|SCIENTIFIC|SECURITY|Direct model-backed code review))",body)[1:]:
                header=part.splitlines()[0]
                kind="PHILOSOPHICAL" if "PHILOSOPHICAL" in header else "TECHNICAL" if "TECHNICAL" in header or "SECURITY" in header else "RESEARCH"
                locator=(re.search(r"PR text line \d+",header) or re.search(r"arg01_lineage_lab_v0_1.py:\d+",part))
                if locator is None: raise ValueError("missing original locator")
                sections.append((locator.group(),kind,part))
        for locator,kind,part in sections:
            def field(*names):
                for name in names:
                    m=re.search(r"(?m)^(?:\*\*)?"+re.escape(name)+r":(?:\*\*)? (.+)$",part)
                    if m:return m.group(1)
                raise ValueError("missing opinion field")
            key=doc["id"]+"#"+locator
            add("ORIGINAL_OPINION",key,src,kind,field("Argument","Assessment"),
                field("Counterargument"),field("Proposed next step","Next step"),
                {"original_document":doc["id"],"locator":locator,"url":doc["url"],
                 "original_source_revision":doc["source_revision"],"recorded_author":doc["author"],
                 "source_independence":"NOT_ESTABLISHED","coverage":"REPORTED_BOUNDED_SAMPLE",
                 "source_identity_scope":"HANDOFF_DOCUMENT_ONLY"})
            opinions[(doc["id"],locator)]=key
    if len(opinions)!=7: raise ValueError("expected seven distinct original opinions")
    for d in obj["decisions"]:
        locator=d.get("locator","memory")
        key=opinions[(d["source"],locator)]
        add("REVIEW_DECISION",d["id"],source(raw,HANDOFF,HANDOFF_REV,'"id": "'+d["id"]+'"'),
            "RESEARCH",d["rationale"],"Earlier model opinion remains distinct and may be reassessed.",
            d["next"],{"related_opinion_key":key,"topic":d["topic"],"decision":d["decision"],
            "implementation_at_recording":d["implementation"],"evidence_links":d["evidence"],
            "source_identity_scope":"HANDOFF_DOCUMENT_ONLY"})
    repair=obj["repair_experience"]
    add("EXTERNAL_REPAIR_REPORT","PR478-repair",source(raw,HANDOFF,HANDOFF_REV,'"status": "LIVE_SYNTHETIC_ROUNDTRIP_VERIFIED"'),
        "TECHNICAL","One duplicate literal dictionary entry removed; the reported remote diff is one deletion, normalized AST equivalence and syntax compilation succeeded, and reapplying the repair yields no candidate.",
        "Candidate runtime and full regression are not established; the isolated synthetic probe is not independent review or merge approval.",
        "Reuse the minimal mechanically verified repair pattern only when the current defect and evidence match; recheck rather than assuming repair success.",
        {"original_document":"pr478","reassessment_document":repair["reassessment"],"report":repair,
         "source_identity_scope":"HANDOFF_DOCUMENT_ONLY"})
    for n in ("pr180","pr478"):
        data=ci[n]
        arg=("Exact PR180 head regression: Linux 3058 passed and Windows 3037 passed; each 399 subtests. "
             "Guard V2 advisory returned UNKNOWN/HOLD: PR_NOT_READY_OR_BASE_CHANGED."
             if n=="pr180" else "Synthetic PR478 roundtrip workflow succeeded; candidate CI is action_required.")
        add("EXTERNAL_CI_OBSERVATION",n+"-ci-20261130",source(observed,OBS,OBS_REV,'"'+n+'": {'),
            "RESEARCH",arg,
            "Point-in-time GitHub status and logs do not establish independent custody, authenticated source roots, full runtime correctness or truth.",
            "Use the scoped outcome when comparing related future decisions; check current exact-head CI before claiming new execution.",
            {"observation":data,"verification_scope":ci["verification_scope"],
             "source_identity_scope":"LOCAL_OBSERVATION_DOCUMENT_ONLY"})
    for row in records: validate(row)
    return records

def validate(row):
    if type(row) is not dict or set(row)!={"payload","sha256"}:
        raise ValueError("invalid review envelope")
    p=row["payload"]
    if type(p) is not dict or p.get("schema")!=SCHEMA or a.sha(a.canonical(p))!=row["sha256"] or len(a.canonical(row))>MAX_BYTES:
        raise ValueError("invalid review identity")
    if p.get("record_type")=="ORIGINAL_DOCUMENT":
        raw=base64.b64decode(p["raw_base64"],validate=True)
        if set(p)!={"schema","record_type","path","head","raw_sha256","raw_base64"} or a.sha(raw)!=p["raw_sha256"] or p["path"] not in (HANDOFF,OBS):
            raise ValueError("invalid original document")
        return None
    if set(p)!={"schema","record_type","key","source","kind","argument","counterargument","proposal","metadata","memory_status","admission","claim_support","claim_truth","authority"}:
        raise ValueError("invalid review fields")
    if p["record_type"] not in ("ORIGINAL_OPINION","REVIEW_DECISION","EXTERNAL_REPAIR_REPORT","EXTERNAL_CI_OBSERVATION") or p["kind"] not in ("TECHNICAL","PHILOSOPHICAL","RESEARCH"):
        raise ValueError("invalid review type")
    if (p["memory_status"],p["admission"],p["claim_support"],p["claim_truth"],p["authority"])!=("RECORDED","NOT_EVALUATED","NOT_ESTABLISHED","UNKNOWN","NONE"):
        raise ValueError("invalid review epistemic state")
    if any(type(p[k]) is not str or not 12<=len(p[k].strip())<=1200 for k in ("argument","counterargument","proposal")):
        raise ValueError("invalid review text")
    if type(p["metadata"]) is not dict or type(p["key"]) is not str:
        raise ValueError("invalid review metadata")
    s=p["source"]
    if (type(s) is not dict or set(s)!={"head","path","start","line","anchor","source_hash"} or s["path"] not in (HANDOFF,OBS)
        or not a._digest(s["source_hash"]) or not re.fullmatch("[0-9a-f]{40}",s["head"]) or type(s["line"]) is not int
        or s["start"]!=s["line"] or s["line"]<1 or type(s["anchor"]) is not str):
        raise ValueError("invalid review source")
    return {**p,"fingerprint":row["sha256"],"review_handoff":{"record_type":p["record_type"],
        "key":p["key"],"metadata":p["metadata"],"memory_status":"RECORDED",
        "admission":"NOT_EVALUATED","claim_support":"NOT_ESTABLISHED","claim_truth":"UNKNOWN","authority":"NONE"}}

def intake(store,snapshot,root):
    """Append a single validated batch; retries at an existing pin are idempotent."""
    from research import ario_mci_critique as c
    incoming=build_records(root)
    scan=ScanSession(store,snapshot.head)
    seen=set()
    while True:
        page=scan.page()
        if page["gaps"]: raise ValueError("archive gap during review intake")
        for _,raw in page["records"]:
            row=decode(raw)
            if row.get("payload",{}).get("schema")==SCHEMA: validate(row)
            else: c.validate(row)
            seen.add(row["sha256"])
        if page["done"]:break
    new=[row for row in incoming if row["sha256"] not in seen]
    if new: snapshot=store.append_batch(snapshot,b"".join(a.canonical(row)+b"\n" for row in new))
    return snapshot,len(new)
