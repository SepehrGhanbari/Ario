import base64
import hashlib

from research import ario_pr_semantic_claims as m
from research import ario_proactive_audit as p

HEAD="a"*40
BASE="b"*40
BODY="This proves causal identification.\nMemory is not truth.\nThe mechanism prevents rollback."
RAW=b"def result():\n    return 'simulated'\n"
BLOB=hashlib.sha1(b"blob "+str(len(RAW)).encode()+b"\0"+RAW).hexdigest()


class Reader:
    def files(self):
        return [{"filename":"implementation/sample.py","status":"added","sha":BLOB,
                 "additions":2,"patch":"@@ -0,0 +1,2 @@\n+def result():\n+    return 'simulated'"}]
    def blob(self,sha):
        return {"sha":sha,"size":len(RAW),"encoding":"base64","content":base64.b64encode(RAW).decode()}


class API:
    def __init__(self):
        self.body=BODY
        self.history=[]
    def _request(self,path):
        assert path=="/pulls/7"
        return {"number":7,"state":"open","title":"Research proposal","body":self.body,
                "head":{"sha":HEAD,"repo":{"full_name":p.REPO}},
                "base":{"sha":BASE,"repo":{"full_name":p.REPO}},"changed_files":1},False
    def comments(self,n):
        assert n==7
        return self.history
    def comment(self,n,body):
        assert n==7
        self.history.append({"body":body,"user":{"id":p.BOT_ID,"login":"github-actions[bot]"}})
        return 22


def item(line=1,category="SCIENTIFIC",refs=None):
    return {"line":line,"category":category,"assessment":"Simulation alone does not establish external validity.",
            "counterargument":"A restricted model can still establish a conditional result.",
            "next_step":"State assumptions and test a counterexample.","evidence_ids":[1] if refs is None else refs}


def test_snapshot_binds_body_head_base_and_real_blob():
    snap=m.snapshot(API(),lambda n:Reader(),7,0)
    assert snap["head"]==HEAD and snap["base"]==BASE
    assert snap["samples"][0]["blob"]==BLOB and snap["samples"][0]["added_anchor_verified"]
    assert snap["inventory"]["count"]==1


def test_categories_and_unknown_references_preserve_reasoning():
    snap=m.snapshot(API(),lambda n:Reader(),7,0)
    result=m.validate({"claims":[item(),item(2,"PHILOSOPHICAL",[]),item(3,"SECURITY",[999])]},snap)
    assert len(result["claims"])==3
    assert result["claims"][0]["reference_status"]=="SUPPLIED_REFERENCES"
    assert result["claims"][2]["reference_status"]=="NO_VERIFIED_REFERENCE"
    assert result["claims"][2]["assessment"]==item()["assessment"]
    body,_=m.render(snap,result,1)
    assert "SECURITY" in body and "Memory is not truth." in body and BLOB in body


def test_bad_item_does_not_discard_other_opinions():
    snap=m.snapshot(API(),lambda n:Reader(),7,0)
    result=m.validate({"claims":[item(999),item(2,"ETHICAL"),item(3,[])]},snap)
    assert result["rejected"]==2 and len(result["claims"])==1


def test_real_publisher_contract_and_dedup_and_stale_body():
    api=API()
    snap=m.snapshot(api,lambda n:Reader(),7,0)
    bundle={"snapshot":snap,"result":m.validate({"claims":[item(refs=[999])]},snap)}
    assert m.publish(api,lambda n:Reader(),bundle,1)["status"]=="COMMENT_PUBLISHED"
    assert m.publish(api,lambda n:Reader(),bundle,2)["status"]=="ALREADY_PUBLISHED"
    api.body="changed"
    assert m.publish(api,lambda n:Reader(),bundle,3)["status"]=="STALE_PR_SAMPLE"
    assert len(api.history)==1


def test_source_unavailable_does_not_fabricate_evidence():
    class Bad(Reader):
        def blob(self,sha): raise ValueError("unavailable")
    snap=m.snapshot(API(),lambda n:Bad(),7,0)
    assert snap["samples"]==[]
    result=m.validate({"claims":[item()]},snap)
    assert result["claims"][0]["evidence_ids"]==[]
    assert "NO_VERIFIED_REFERENCE" in m.render(snap,result,1)[0]



def test_open_pr_rotation_excludes_carriers_forks_and_deleted_heads():
    class Inventory:
        def _pages(self, prefix, cap):
            assert prefix.startswith("/pulls?state=open") and cap==65
            common={"state":"open","head":{"sha":HEAD,"repo":{"full_name":p.REPO}},
                    "base":{"sha":BASE,"repo":{"full_name":p.REPO}}}
            return [dict(common,number=2,title="fork",head={"sha":HEAD,"repo":{"full_name":"other/fork"}}),
                    dict(common,number=3,title="[DO NOT MERGE] probe"),
                    dict(common,number=4,title="research"),
                    dict(common,number=5,title="deleted head",head={"sha":HEAD,"repo":None})]
    assert m.select(Inventory(),0)==(4,0)
    assert m.select(Inventory(),2,7)==(7,0)


def test_changed_anchor_survives_long_preceding_lines():
    start,text,truncated=m.source_excerpt(["x"*1500,"y"*1000,"actual changed line","later"],3)
    assert start==3 and text.startswith("actual changed line") and not truncated
    assert len(text)<=m.MAX_SAMPLE


def test_long_anchor_is_explicitly_truncated():
    start,text,truncated=m.source_excerpt(["prefix","z"*1500],2)
    assert start==2 and len(text)==m.MAX_SAMPLE and truncated


def code_review(line=1, replacement="def result() -> str:"):
    return {"evidence_id":1,"line":line,"category":"TECHNICAL",
            "assessment":"A return annotation would document the expected result.",
            "counterargument":"A type annotation does not enforce the value at runtime.",
            "next_step":"Add an annotation and a regression for the intended contract.",
            "replacement":replacement}


def test_code_only_review_can_be_published_without_body_claims():
    api=API()
    api.body=""
    snap=m.snapshot(api,lambda n:Reader(),7,0)
    anchor=snap["samples"][0]["anchor"]
    result=m.validate({"claims":[],"code_reviews":[code_review(anchor)]},snap)
    assert len(result["code_reviews"])==1
    assert result["code_reviews"][0]["replacement_status"]=="ADVISORY_ONLY"
    bundle={"snapshot":snap,"result":result}
    assert m.publish(api,lambda n:Reader(),bundle,1)["code_reviews"]==1
    assert "Direct model-backed code review" in api.history[0]["body"]
    assert "unexecuted, not applied" in api.history[0]["body"]
    assert m.publish(api,lambda n:Reader(),bundle,2)["status"]=="ALREADY_PUBLISHED"


def test_invalid_edit_preserves_review_and_invalid_anchor_is_rejected():
    snap=m.snapshot(API(),lambda n:Reader(),7,0)
    anchor=snap["samples"][0]["anchor"]
    raw={"claims":[],"code_reviews":[code_review(anchor,"two\nlines"),code_review(999)]}
    result=m.validate(raw,snap)
    assert result["code_rejected"]==1
    assert result["code_reviews"][0]["replacement"]==""
    assert result["code_reviews"][0]["replacement_status"]=="NO_VALID_REPLACEMENT"
    assert result["code_reviews"][0]["assessment"]==raw["code_reviews"][0]["assessment"]


def test_code_sample_rotates_added_lines_on_later_visits():
    a=m.snapshot(API(),lambda n:Reader(),7,0)["samples"][0]
    b=m.snapshot(API(),lambda n:Reader(),7,1)["samples"][0]
    assert a["anchor"] != b["anchor"]
    assert a["added_anchor_verified"] and b["added_anchor_verified"]


def test_code_edit_only_on_verified_complete_added_anchor():
    snap=m.snapshot(API(),lambda n:Reader(),7,0)
    sample=snap["samples"][0]
    anchor=sample["anchor"]
    sample["added_anchor_verified"]=False
    result=m.validate({"claims":[],"code_reviews":[code_review(anchor)]},snap)
    assert len(result["code_reviews"])==1
    assert result["code_reviews"][0]["replacement_status"]=="NO_VALID_REPLACEMENT"


def test_exact_replacement_rendering_preserves_whitespace_and_backticks():
    snap=m.snapshot(API(),lambda n:Reader(),7,0)
    anchor=snap["samples"][0]["anchor"]
    replacement="    result = 'a  b" + chr(96) + "'"
    result=m.validate({"claims":[],"code_reviews":[code_review(anchor,replacement)]},snap)
    body,_=m.render(snap,result,1)
    import json
    literal=json.dumps(replacement,ensure_ascii=True).replace(chr(96),"\\u0060")
    assert literal in body and json.loads(literal)==replacement


def test_independent_envelopes_preserve_valid_sibling():
    snap=m.snapshot(API(),lambda n:Reader(),7,0)
    anchor=snap["samples"][0]["anchor"]
    result=m.validate({"claims":[item()],"code_reviews":"malformed"},snap)
    assert len(result["claims"])==1 and result["code_rejected"]==1
    result=m.validate({"claims":None,"code_reviews":[code_review(anchor)]},snap)
    assert result["rejected"]==1 and len(result["code_reviews"])==1


def test_file_group_rotation_covers_both_added_lines_for_each_file():
    class Six(Reader):
        def files(self):
            return [dict(super(Six,self).files()[0], filename=f"implementation/f{i}.py")
                    for i in range(6)]
    observed={}
    for visit in range(4):
        _, samples=m.evidence(Six(),{"changed_files":6},[{"text":str(visit)}],visit)
        assert len(samples)==3
        for sample in samples:
            assert sample["added_anchor_verified"]
            observed.setdefault(sample["path"],set()).add(sample["anchor"])
    assert len(observed)==6 and all(lines=={1,2} for lines in observed.values())


def test_fingerprint_distinguishes_files_even_when_local_ids_match():
    from copy import deepcopy
    snap=m.snapshot(API(),lambda n:Reader(),7,0)
    anchor=snap["samples"][0]["anchor"]
    result=m.validate({"claims":[item()],"code_reviews":[code_review(anchor)]},snap)
    _,a=m.render(snap,result,1)
    other=deepcopy(snap)
    other["samples"][0]["path"]="implementation/another.py"
    _,b=m.render(other,result,1)
    assert a!=b
    other=deepcopy(snap)
    other["samples"][0]["blob"]="f"*40
    assert m.render(other,result,1)[1]!=a
    # Same source, different sample ID: not a new opinion.
    other=deepcopy(snap)
    other["samples"][0]["id"]=2
    renamed=deepcopy(result)
    renamed["claims"][0]["evidence_ids"]=[2]
    renamed["code_reviews"][0]["evidence_id"]=2
    assert m.render(other,renamed,2)[1]==a


def test_claim_only_fingerprint_binds_real_evidence():
    from copy import deepcopy
    snap=m.snapshot(API(),lambda n:Reader(),7,0)
    result=m.validate({"claims":[item()]},snap)
    other=deepcopy(snap)
    other["samples"][0]["path"]="implementation/different.py"
    assert m.render(snap,result,1)[1]!=m.render(other,result,1)[1]


def test_model_test_cases_recomputed_on_exact_blob_and_published():
    from research import ario_behavioral_repair as behavior
    raw=b"def clamp(x):\n    return 0 if x <= 0 else x + 1\n"
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    class BehavioralReader(Reader):
        def files(self):
            return [{"filename":"implementation/sample.py","status":"added","sha":blob,
                     "additions":2,"patch":"@@ -0,0 +1,2 @@\n+def clamp(x):\n+    return 0 if x <= 0 else x + 1"}]
        def blob(self,sha):
            assert sha==blob
            return {"sha":sha,"size":len(raw),"encoding":"base64","content":base64.b64encode(raw).decode()}
    api=API()
    snap=m.snapshot(api,lambda n:BehavioralReader(),7,1)
    assert snap["samples"][0]["anchor"]==2
    review=code_review(2,"    return 0 if x <= 0 else x")
    review["test_cases"]=[{"args":[3],"expected":3},{"args":[0],"expected":0}]
    result=m.validate({"claims":[],"code_reviews":[review]},snap)
    assert result["code_reviews"][0]["test_cases"]==review["test_cases"]
    outcomes=m.assess_behavior(snap,result,BehavioralReader())
    assert outcomes[0]["status"]=="RED_GREEN_WITH_PRESERVATION_CONTROL"
    bundle={"snapshot":snap,"result":result}
    assert m.publish(api,lambda n:BehavioralReader(),bundle,1)["status"]=="COMMENT_PUBLISHED"
    assert "RED_GREEN_WITH_PRESERVATION_CONTROL" in api.history[0]["body"]
    assert "model-supplied expectations" in api.history[0]["body"]
    assert m.publish(api,lambda n:BehavioralReader(),bundle,2)["status"]=="ALREADY_PUBLISHED"


def test_invalid_test_cases_do_not_erase_original_code_opinion():
    snap=m.snapshot(API(),lambda n:Reader(),7,0)
    anchor=snap["samples"][0]["anchor"]
    review=code_review(anchor)
    review["test_cases"]=[{"args":[{"unsafe":"object"}],"expected":1}]
    result=m.validate({"claims":[],"code_reviews":[review]},snap)
    assert len(result["code_reviews"])==1
    assert "test_cases" not in result["code_reviews"][0]
    assert result["code_reviews"][0]["assessment"]==review["assessment"]


def test_behavioral_draft_recomputes_and_targets_only_origin_branch(monkeypatch):
    raw=b"def clamp(x):\n    y = x + 1\n    if x <= 0:\n        return 0\n    return y\n"
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    path="implementation/research/behavioral_repair_probe.py"
    class MultiReader(Reader):
        def files(self):
            return [{"filename":path,"status":"added","sha":blob,"additions":5,
                     "patch":"@@ -0,0 +1,5 @@\n"+ "\n".join("+"+x for x in raw.decode().splitlines())}]
        def blob(self,sha):
            assert sha==blob
            return {"sha":sha,"size":len(raw),"encoding":"base64","content":base64.b64encode(raw).decode()}
    class DraftAPI(API):
        base_ref="research/behavioral-probe"
        current_head=HEAD
        def get(self,suffix):
            row,_=self._request(suffix)
            row["head"]["ref"]=self.base_ref
            return row
        def existing_ref(self,branch):
            assert branch==self.base_ref
            return self.current_head
    api=DraftAPI()
    snap=m.snapshot(api,lambda n:MultiReader(),7,1)
    review=code_review(2,"    y = x")
    review["test_cases"]=[{"args":[3],"expected":3},{"args":[0],"expected":0}]
    bundle={"snapshot":snap,"result":m.validate({"claims":[],"code_reviews":[review]},snap)}
    monkeypatch.setattr(m,"tree_entry",lambda *a:{"sha":blob,"type":"blob","mode":"100644"})
    calls=[]
    def publish(api,head,base,current,branch,path,mode,data,message,title,body):
        assert head==current()==HEAD and base=="research/behavioral-probe"
        assert branch.startswith("ario-behavioral-fix/") and mode=="100644"
        assert data==raw.replace(b"y = x + 1",b"y = x")
        assert "RED_GREEN_WITH_PRESERVATION_CONTROL" in body
        assert "DO NOT MERGE" in title
        calls.append(branch)
        return {"status":"DRAFT_PR_CREATED","number":99}
    monkeypatch.setattr(m.repair,"publish_candidate",publish)
    assert m.publish_behavioral(api,lambda n:MultiReader(),bundle,1)["number"]==99
    api.base_ref="main"
    assert m.publish_behavioral(api,lambda n:MultiReader(),bundle,1)["status"]=="UNSUPPORTED_REPAIR_BASE"
    api.base_ref="research/behavioral-probe"
    wrong=dict(review,test_cases=[{"args":[3],"expected":900},{"args":[0],"expected":0}])
    bad={"snapshot":snap,"result":m.validate({"claims":[],"code_reviews":[wrong]},snap)}
    assert m.publish_behavioral(api,lambda n:MultiReader(),bad,1)["status"]=="NO_ELIGIBLE_TESTED_BEHAVIORAL_PATCH"
    assert len(calls)==1


def test_behavioral_scope_does_not_include_engine_or_trust_code():
    assert m.behavioral_scope("implementation/research/arg01_lineage_lab_v0_1.py")
    for path in ("implementation/core/memory_consolidation.py",
                 "implementation/research/ario_auto_repair.py",
                 "implementation/research/r63_signer.py",
                 ".github/workflows/ario-semantic-critique.yml"):
        assert not m.behavioral_scope(path)


def test_explicit_source_window_can_target_nonfirst_anchor():
    import pytest
    assert m.select(None,99,485,1)==(485,1)
    assert m.select(None,99,485)==(485,0)
    for invalid in (-1,100001,True):
        with pytest.raises(ValueError,match="source window"):
            m.select(None,99,485,invalid)
