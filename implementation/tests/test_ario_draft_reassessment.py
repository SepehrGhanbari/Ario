import base64
import hashlib
import json

import pytest

from research import ario_behavioral_repair as behavior
from research import ario_draft_reassessment as m

BEFORE=b"def clamp(x):\n    y = x + 1\n    if x <= 0:\n        return 0\n    return y\n"
AFTER=BEFORE.replace(b"y = x + 1",b"y = x")
PATH="implementation/research/behavioral_repair_probe.py"
HEAD="a"*40
BASE="b"*40
CASES=[{"args":[3],"expected":3},{"args":[0],"expected":0},{"args":[-2],"expected":0}]
REPORT=behavior.evaluate(BEFORE,2,"    y = x",CASES)
def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
BLOBS={blob(x):x for x in (BEFORE,AFTER)}

class Reader:
    def files(self):
        return [{"filename":PATH,"status":"modified","additions":1,"deletions":1,"sha":blob(AFTER)}]
    def blob(self,sha):
        raw=BLOBS[sha]
        return {"sha":sha,"size":len(raw),"encoding":"base64","content":base64.b64encode(raw).decode()}

class API:
    def __init__(self):
        self.history=[]
        self.head=HEAD
        self.report=REPORT
        self.origin_body="Contract: return zero for nonpositive integers, else preserve input."
        self.user={"id":m.p.BOT_ID,"login":"github-actions[bot]"}
    def get(self,suffix):
        def ref(sha,branch):
            return {"sha":sha,"ref":branch,"repo":{"full_name":m.p.REPO}}
        if suffix=="/pulls/8":
            return {"number":8,"user":self.user,"title":m.TITLE+"probe",
                    "draft":True,"state":"open","changed_files":1,
                    "head":ref(self.head,"ario-behavioral-fix/abc"),
                    "base":ref(BASE,"research/probe"),
                    "body":"Originating PR: #7; exact head: "+BASE+"\n"+chr(96)+json.dumps(self.report)+chr(96)}
        if suffix=="/pulls/7":
            return {"number":7,"title":"Probe","body":self.origin_body,
                    "head":ref(BASE,"research/probe"),"base":ref("c"*40,"research/base")}
        if suffix=="/git/commits/"+self.head:
            return {"sha":self.head,"parents":[{"sha":BASE}]}
        raise AssertionError(suffix)
    def comments(self,n):
        assert n==8
        return self.history
    def comment(self,n,body):
        self.history.append({"body":body,"user":self.user})
        return 10
    def _pages(self,*args):
        return [self.get("/pulls/8")]

@pytest.fixture
def api(monkeypatch):
    def entry(api,head,path):
        assert path==PATH
        return {"type":"blob","mode":"100644","sha":blob(BEFORE if head==BASE else AFTER)}
    monkeypatch.setattr(m.claims,"tree_entry",entry)
    return API()

def review(**kw):
    return dict({"decision":"KEEP","reason":"The stated integer contract matches the change.",
                 "counterargument":"A distinct input domain might require another contract.",
                 "extra_cases":[{"args":[4],"expected":4}],"alternative":""},**kw)

def test_real_snapshot_and_reassessment_publication(api):
    ctx=m.choose(api,lambda n:Reader())
    assert ctx["before"].encode()==BEFORE and ctx["after"].encode()==AFTER
    result=m.validate(review(),ctx)
    assert result["combined_assessment"]["status"]=="RED_GREEN_WITH_PRESERVATION_CONTROL"
    assert result["combined_assessment"]["cases"][:3]==REPORT["cases"]
    bundle={"context":ctx,"result":result}
    assert m.publish(api,lambda n:Reader(),bundle,1)["status"]=="SECOND_REVIEW_PUBLISHED"
    assert m.publish(api,lambda n:Reader(),bundle,2)["status"]=="SECOND_REVIEW_ALREADY_PUBLISHED"
    assert m.choose(api,lambda n:Reader()) is None
    assert "No change applied" in api.history[0]["body"]

def test_revised_expectations_cannot_overwrite_original_cases(api):
    ctx=m.context(api,lambda n:Reader(),8)
    with pytest.raises(ValueError):
        m.validate(review(extra_cases=[{"args":[3],"expected":4}]),ctx)

def test_new_counterexample_and_alternative_are_measured_not_applied(api):
    ctx=m.context(api,lambda n:Reader(),8)
    result=m.validate(review(decision="REVISE",extra_cases=[{"args":[4],"expected":5}],
                             alternative="    y = x + 2"),ctx)
    assert result["combined_assessment"]["status"]=="CANDIDATE_FAILS_PROPOSED_CASES"
    assert result["alternative_assessment"]["status"]=="CANDIDATE_FAILS_PROPOSED_CASES"
    assert not api.history

def test_retained_report_mismatch_and_stale_origin(api):
    ctx=m.context(api,lambda n:Reader(),8)
    result=m.validate(review(),ctx)
    api.origin_body="Different proposed contract."
    assert m.publish(api,lambda n:Reader(),{"context":ctx,"result":result},1)["status"]=="STALE_DRAFT_CONTEXT"
    api.report=dict(REPORT,after_sha256="0"*64)
    with pytest.raises(ValueError,match="retained tests"):
        m.context(api,lambda n:Reader(),8)
    assert not api.history

def test_nonbot_and_nonadvisory_replacement_rejected(api):
    ctx=m.context(api,lambda n:Reader(),8)
    with pytest.raises(ValueError):
        m.validate(review(alternative="    y = 0"),ctx)
    api.user={"login":"someone","id":1}
    with pytest.raises(ValueError,match="eligible"):
        m.context(api,lambda n:Reader(),8)


def test_empty_queue_is_not_blocked(api,monkeypatch):
    monkeypatch.setattr(api,"_pages",lambda *a: [])
    blocked=[]
    ctx=m.choose(api,lambda n:Reader(),blocked=blocked)
    assert m.selection_report(ctx,blocked)=={
        "status":"NO_UNREVIEWED_BEHAVIORAL_DRAFT","selected":None,"blocked_checks":[]}


def test_invalid_retained_report_is_not_empty_queue(api):
    api.report=dict(REPORT,after_sha256="0"*64)
    blocked=[]
    ctx=m.choose(api,lambda n:Reader(),blocked=blocked)
    assert m.selection_report(ctx,blocked)=={
        "status":"DRAFT_CHECKS_BLOCKED","selected":None,
        "blocked_checks":[{"number":8,"phase":"CONTEXT","reason":"ValueError"}]}


def test_comment_read_failure_is_not_empty_queue(api,monkeypatch):
    def unavailable(n):
        raise OSError("private diagnostic must not be emitted")
    monkeypatch.setattr(api,"comments",unavailable)
    blocked=[]
    ctx=m.choose(api,lambda n:Reader(),blocked=blocked)
    report=m.selection_report(ctx,blocked)
    assert report=={"status":"DRAFT_CHECKS_BLOCKED","selected":None,
                    "blocked_checks":[{"number":8,"phase":"COMMENT_HISTORY","reason":"OSError"}]}
    assert "private diagnostic" not in json.dumps(report)


def test_blocked_draft_does_not_prevent_later_valid_review(api,monkeypatch):
    valid=api.get("/pulls/8")
    first=dict(valid,number=9)
    monkeypatch.setattr(api,"_pages",lambda *a:[first,valid])
    real_context=m.context
    def check(a,r,n):
        if n==9:
            raise ValueError("retained tests differ")
        return real_context(a,r,n)
    monkeypatch.setattr(m,"context",check)
    blocked=[]
    ctx=m.choose(api,lambda n:Reader(),blocked=blocked)
    assert m.selection_report(ctx,blocked)=={
        "status":"DRAFT_SELECTED_WITH_BLOCKED_CHECKS","selected":8,
        "blocked_checks":[{"number":9,"phase":"CONTEXT","reason":"ValueError"}]}


def test_already_reviewed_queue_remains_distinct(api):
    ctx=m.context(api,lambda n:Reader(),8)
    api.history.append({"body":m.MARK+m.guard.digest(ctx)+" old-result -->","user":api.user})
    blocked=[]
    selected=m.choose(api,lambda n:Reader(),blocked=blocked)
    assert m.selection_report(selected,blocked)["status"]=="NO_UNREVIEWED_BEHAVIORAL_DRAFT"
    assert not blocked
