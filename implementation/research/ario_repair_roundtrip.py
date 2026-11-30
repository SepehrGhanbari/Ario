"""One controlled, retained live repair roundtrip; never proposes a main merge."""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import urllib.error
from pathlib import Path

from research import ario_auto_repair as r
from research import ario_proactive_audit as p
from research import ario_review_source as source

BASE_SHA = "3bc1a6c25409050779899c37f2a66d0bd2c575b1"
MARK = "<!-- ARIO-REPAIR-ROUNDTRIP-0.1 "


def verify(api, number, base, patch, run):
    row = api.get(f"/pulls/{number}")
    head = row["head"]["sha"]
    expected_ref = "ario-repair-probe/fix-" + base[:12] + "-" + p.sha256(
        (r.PROBE_PATH + "\0" + patch["new_sha256"]).encode())[:16]
    if (not p.bot(row) or row["number"] != number or row["draft"] is not True
            or row["base"]["ref"] != r.PROBE_BASE or row["base"]["sha"] != base
            or row["head"]["ref"] != expected_ref
            or row["head"]["repo"]["full_name"] != p.REPO
            or row["changed_files"] != 1 or not p.audit.SHA.fullmatch(head)):
        raise ValueError("unexpected repair PR identity")
    commit = api.get("/git/commits/" + head)
    if commit["sha"] != head or [x["sha"] for x in commit["parents"]] != [base]:
        raise ValueError("candidate parent differs")
    files = api.get(f"/pulls/{number}/files?per_page=100")
    if (not isinstance(files, list) or len(files) != 1
            or files[0]["filename"] != r.PROBE_PATH or files[0]["status"] != "modified"
            or files[0]["additions"] != 0 or files[0]["deletions"] != 1):
        raise ValueError("unexpected repair diff")
    blob = files[0]["sha"]
    actual = source.source_bytes(api.get("/git/blobs/" + blob), blob)
    before = source.check_python(r.PROBE_SOURCE, range(1, 100))
    after = source.check_python(actual, range(1, 100))
    if (actual != patch["bytes"] or (r.RULE, patch["line"]) not in before
            or any(code == r.RULE for code, _ in after)
            or r.repair(actual) is not None):
        raise ValueError("repair reassessment failed")
    # No execution of the candidate. Recompute literal equality and compile
    # using the trusted repair rule; compare exact remote bytes above.
    marker = MARK + head + " -->"
    for comment in api.comments(number):
        if p.bot(comment) and (comment.get("body") or "").startswith(marker):
            return {"status":"REASSESSMENT_ALREADY_PUBLISHED","number":number,"head":head}
    if row["state"] != "open":
        return {"status":"VERIFIED_CLOSED_PROBE","number":number,"head":head}
    current = api.get(f"/pulls/{number}")
    def identity(value):
        return (value["number"], value["state"], value["draft"], value["head"]["sha"],
                value["head"]["ref"], value["head"]["repo"]["full_name"],
                value["base"]["sha"], value["base"]["ref"], value["changed_files"])
    if identity(current) != identity(row):
        return {"status":"STALE_PROBE"}
    body = "\n".join([marker, "### Ario repair reassessment — synthetic probe",
        "Automated advisory only; not an independent review or merge approval.",
        f"Exact PR head: {head}; isolated base: {base}",
        f"Source: {r.PROBE_PATH}; remote blob: {blob}",
        f"Before SHA-256: {patch['old_sha256']}",
        f"After SHA-256: {patch['new_sha256']}",
        "Observed before: duplicate dictionary key. Observed after: no duplicate under this rule.",
        "Remote diff: exactly one deletion in the intended file; candidate bytes equal the mechanically verified patch.",
        "Reapplying the repair yields no candidate. No candidate execution or full runtime validation asserted.",
        f"Evidence: https://github.com/{p.REPO}/actions/runs/{run}",
        "DO NOT MERGE. This PR exists only to test the publication and reassessment path."])
    return {"status":"REASSESSMENT_PUBLISHED","number":number,"head":head,
            "comment_id":api.comment(number,body)}


def main():
    api = r.PatchAPI(os.environ["ARIO_REPAIR_TOKEN"])
    run = int(os.environ["GITHUB_RUN_ID"])
    try:
        if api.existing_ref(r.PROBE_BASE) != BASE_SHA:
            raise ValueError("fixed probe base missing or changed")
        # Fetch only the fixed public probe branch in a disposable directory.
        # Import the trusted workflow checkout, never the fixture checkout.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "probe"
            subprocess.run(["git","clone","--depth=1","--single-branch","--branch",
                r.PROBE_BASE,"https://github.com/"+p.REPO+".git",str(root)],
                check=True,timeout=180)
            if p.git(root,"rev-parse","HEAD").strip().decode() != BASE_SHA:
                raise ValueError("wrong probe checkout")
            patch = r.choose(root,BASE_SHA,r.PROBE_PATH)
            if patch is None:
                raise ValueError("probe not detected")
            result = r.publish(root,BASE_SHA,api,run,base=r.PROBE_BASE)
            print(json.dumps(result),flush=True)
            if result["status"] not in ("DRAFT_PR_CREATED","PR_ALREADY_EXISTS","RELATED_PR_EXISTS"):
                return 1
            review = verify(api,result["number"],BASE_SHA,patch,run)
            print(json.dumps(review),flush=True)
            return 0 if review["status"] in ("REASSESSMENT_PUBLISHED",
                "REASSESSMENT_ALREADY_PUBLISHED","VERIFIED_CLOSED_PROBE") else 1
    except urllib.error.HTTPError as exc:
        print(json.dumps({"status":"GITHUB_API_REJECTED","http_status":exc.code}),flush=True)
        return 1


if __name__=="__main__":
    raise SystemExit(main())
