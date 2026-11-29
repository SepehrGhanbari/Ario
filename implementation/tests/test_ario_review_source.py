import base64
import hashlib

import pytest

from research import ario_review_source as src
from research import ario_autonomous_review as review


RAW = b"def f(items=[]):\n    return items\n\nd = {'x': 1, 'x': 2}\n\ndef g():\n    try:\n        raise ValueError()\n    finally:\n        return 3\n"
SHA = hashlib.sha1(b"blob " + str(len(RAW)).encode() + b"\0" + RAW).hexdigest()
TEXT = RAW.decode()
PATCH = "@@ -0,0 +1,10 @@\n" + "\n".join("+" + x for x in TEXT.splitlines())
ROW = {"filename": "implementation/sample.py", "sha": SHA,
       "status": "added", "additions": 10, "patch": PATCH}

class Reader:
    def __init__(self, rows=None):
        self.rows = [ROW] if rows is None else rows
    def files(self):
        return self.rows
    def blob(self, sha):
        return {"sha": sha, "encoding":"base64", "size":len(RAW),
                "content":base64.b64encode(RAW).decode()}


def test_three_actual_ast_rules():
    assert src.check_python(RAW, set(range(1, 11))) == [
        ("PY_DUPLICATE_DICT_KEY", 4), ("PY_FINALLY_RETURN", 10),
        ("PY_MUTABLE_DEFAULT", 1)]
    assert src.check_python(RAW, {2, 3, 5}) == []
    assert src.check_python(b"def f(x=None):\n    try:\n        return x\n    finally:\n        def nested():\n            return 1\n", set(range(1,7))) == []


def test_full_sample_has_bound_lines_and_blobs():
    result = src.scan(Reader(), 1)
    assert result["status"] == "COMPLETE_SAMPLED_SCOPE"
    assert len(result["findings"]) == 3
    assert all(x["blob"] == SHA and x["path"] == ROW["filename"] for x in result["findings"])


@pytest.mark.parametrize("patch,count", [(PATCH[:-8],10), (PATCH,11),
    (PATCH.replace("+    return items", "+    return secret"),10),
    (PATCH.replace("@@ -0,0 +1,10 @@", "@@ -0,1 +1,10 @@"),10)])
def test_partial_or_forged_patch_is_unknown(patch,count):
    assert src.scan(Reader([dict(ROW, patch=patch, additions=count)]), 1)["status"] == "UNKNOWN"


def test_context_hunk_and_removed_lines():
    assert src.added_lines("@@ -1,2 +1,2 @@\n a\n-b\n+c", 1, "a\nc\n") == {2}


def test_coverage_and_blob_identity():
    assert src.scan(Reader(), 2)["status"] == "UNKNOWN"
    assert src.scan(Reader([dict(ROW, sha="0"*40)]), 1)["status"] == "UNKNOWN"
    assert src.scan(Reader([dict(ROW, filename="../bad.py")]), 1)["status"] == "UNKNOWN"
    assert src.scan(Reader([]), 0)["status"] == "COMPLETE_SAMPLED_SCOPE"


def test_snapshot_changes_do_not_publish():
    class Changed(Reader):
        calls = 0
        def files(self):
            self.calls += 1
            return self.rows if self.calls == 1 else []
    assert src.scan(Changed(), 1) == {"status":"UNKNOWN", "findings":[]}


def test_comment_links_to_source_no_raw_text():
    result = src.scan(Reader(), 1)
    report = {"publisher_run_id":1, "source_findings":result["findings"]}
    head = "a"*40
    identity = {"head_sha":head, "base_sha":"b"*40, "body_hash":"c"*64}
    message = review.compose(identity, report, None, src.CODES, set())
    assert f"/blob/{head}/implementation/sample.py#L10" in message
    assert SHA in message and "raise ValueError()" not in message
    assert "PY_MUTABLE_DEFAULT" in message


def test_shared_scope_reports_distinguish_pr_and_main():
    pr=src.coverage("PR_ADDED_LINES","a"*40,src.scan(Reader(),1),base="b"*40,expected_files=1)
    main=src.coverage("MAIN_PYTHON_TREE","c"*40,{"coverage":"COMPLETE_INVENTORY_WITH_EXPLICIT_GAPS",
        "python_files":10,"scanned":9,"unknown":1},main_limits={"python_files":2000})
    assert pr["schema"]==main["schema"] and pr["rules"]==main["rules"]==sorted(src.CODES)
    assert pr["parsed_files"]==1 and main["parsed_files"]==9 and main["unknown_files"]==1
    assert "unchanged lines" in pr["omitted_scope"] and "unchanged lines" not in main["omitted_scope"]
    assert not pr["merge_authorized"] and not main["merge_authorized"]


def test_no_added_lines_and_incomplete_patch_are_not_full_file_coverage():
    row=dict(ROW, additions=0)
    pr=src.coverage("PR_ADDED_LINES","a"*40,src.scan(Reader([row]),1))
    assert pr["parsed_files"]==0 and pr["no_added_lines"]==1
    unknown=src.coverage("PR_ADDED_LINES","a"*40,src.scan(Reader(),2))
    assert unknown["status"]=="UNKNOWN" and unknown["parsed_files"] is None
