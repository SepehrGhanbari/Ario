import base64
import hashlib
import pytest

from research import ario_repair_roundtrip as m
from research import ario_auto_repair as r
from research import ario_proactive_audit as p

BASE=m.BASE_SHA
HEAD="a"*40
PATCH=r.repair(r.PROBE_SOURCE)
BLOB=hashlib.sha1(b"blob "+str(len(PATCH["bytes"])).encode()+b"\0"+PATCH["bytes"]).hexdigest()
BOT={"id":p.BOT_ID,"login":"github-actions[bot]"}


class API:
    def __init__(self):
        self.history=[]
        self.bad=False
        self.row={"number":8,"user":BOT,"draft":True,"state":"open",
                  "base":{"ref":r.PROBE_BASE,"sha":BASE},
                  "head":{"sha":HEAD,"repo":{"full_name":p.REPO},
                          "ref":"ario-repair-probe/fix-"+BASE[:12]+"-"+p.sha256((r.PROBE_PATH+"\0"+PATCH["new_sha256"]).encode())[:16]},
                  "changed_files":1}
    def get(self,path):
        if path=="/pulls/8":
            return self.row
        if path=="/git/commits/"+HEAD:
            return {"sha":HEAD,"parents":[{"sha":BASE}]}
        if path=="/pulls/8/files?per_page=100":
            return [{"filename":r.PROBE_PATH,"status":"modified","sha":BLOB,
                     "additions":int(self.bad),"deletions":1}]
        if path=="/git/blobs/"+BLOB:
            return {"sha":BLOB,"size":len(PATCH["bytes"]),"encoding":"base64",
                    "content":base64.b64encode(PATCH["bytes"]).decode()}
        raise AssertionError(path)
    def comments(self,n):
        return self.history
    def comment(self,n,body):
        self.history.append({"body":body,"user":BOT})
        return 9


def test_reassess_exact_remote_patch_and_deduplicate():
    api=API()
    assert m.verify(api,8,BASE,PATCH,1)["status"]=="REASSESSMENT_PUBLISHED"
    assert "exactly one deletion" in api.history[0]["body"]
    assert m.verify(api,8,BASE,PATCH,2)["status"]=="REASSESSMENT_ALREADY_PUBLISHED"


def test_reassess_rejects_unexpected_diff_or_main_target():
    api=API()
    api.bad=True
    with pytest.raises(ValueError,match="diff"):
        m.verify(api,8,BASE,PATCH,1)
    api.bad=False
    api.row["base"]["ref"]="main"
    with pytest.raises(ValueError,match="identity"):
        m.verify(api,8,BASE,PATCH,1)
    assert not api.history


def test_repair_publisher_rejects_arbitrary_non_main_base():
    with pytest.raises(ValueError,match="unsupported"):
        r.publish(None,BASE,None,1,base="other")


def test_probe_publisher_refuses_moved_base():
    class Moved:
        def existing_ref(self,branch):
            assert branch==r.PROBE_BASE
            return "b"*40
    assert r.publish(None,BASE,Moved(),1,base=r.PROBE_BASE)=={"status":"STALE_BASE"}
