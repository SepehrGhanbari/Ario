from research import ario_free_claims as f
from research import ario_autonomous_review as review

HEAD = "a"*40
REPORT = {"disposition":"REVIEWABLE_ONLY","ci_run_id":7,"ci_job_id":8,
          "log_observation":{"status":"SAMPLED_LOG_TEXT_CONSISTENT","reported_passed":1200}}
INVENTORY = {"status":"COMPLETE_SAMPLED_FILE_LIST","count":2,
             "paths":["implementation/core/a.py","docs/a.md"]}


def test_free_text_claims_and_scope_discrepancies():
    result=f.evaluate("- **Current HEAD: 1,200 tests passed.**\n- 5 files changed\nNo changes to core\nDocumentation-only",HEAD,REPORT,INVENTORY)
    assert [x["status"] for x in result["claims"]]==["CONSISTENT_WITH_SAMPLED_CI","DIFF_SCOPE_DIFFERS","DIFF_SCOPE_DIFFERS","DIFF_SCOPE_DIFFERS"]
    assert result["other_claims"]=="NOT_ASSESSED" and not result["merge_authorized"]


def test_unbound_and_missing_evidence_are_not_contradictions():
    body="900 tests passed\nCurrent PR: 900 tests passed\nNo changes to core"
    items=f.evaluate(body,HEAD,REPORT,{"status":"UNKNOWN","count":None,"paths":[]})["claims"]
    assert [x["status"] for x in items]==["UNBOUND_CI_SCOPE","COUNT_DIFFERS_FROM_SAMPLED_CI","UNKNOWN"]
    items=f.evaluate(body,HEAD,{},INVENTORY)["claims"]
    assert [x["status"] for x in items][:2]==["UNKNOWN","UNKNOWN"]


def test_quotes_fences_comments_historical_and_other_claims_omitted():
    body="> 100 tests passed\n```\nNo changes to core\n```\n<!--\n5 files changed\n-->\nPreviously 10 tests passed\nThis proves truth.\n    6 files changed\nCurrent HEAD: 1,20 tests passed\n7 files changed"
    items, status=f.extract(body)
    assert len(items)==1 and items[0]["claimed"]==7


def test_complete_renamed_inventory_includes_old_core_path():
    class Reader:
        def files(self):
            return [{"filename":"docs/new.md","previous_filename":"implementation/core/old.py","status":"renamed"}]
    inventory=f.changed_inventory(Reader(),1)
    assert inventory["count"]==1 and len(inventory["paths"])==2
    assert f.evaluate("No changes to core",HEAD,REPORT,inventory)["claims"][0]["status"]=="DIFF_SCOPE_DIFFERS"
    assert f.changed_inventory(Reader(),2)["status"]=="UNKNOWN"


def test_changing_or_incomplete_inventory_not_evidence():
    class Reader:
        calls=0
        def files(self):
            self.calls+=1
            return [{"filename":"docs/a.md","status":"modified"}] if self.calls==1 else []
    assert f.changed_inventory(Reader(),1)["status"]=="UNKNOWN"


def test_existing_publisher_reports_discrepancy_as_question():
    result={"publisher_run_id":1,"free_claim_card":f.evaluate("Current HEAD: 100 tests passed",HEAD,REPORT,INVENTORY)}
    identity={"head_sha":HEAD,"base_sha":"b"*40,"body_hash":"c"*64}
    msg=review.compose(identity,result,None,{"FREE_CI_COUNT_DIFFERENCE"},set())
    assert "claimed=100; observed=1200" in msg and "claimed suite may differ" in msg
    assert "COMMENT, not approval" in msg
