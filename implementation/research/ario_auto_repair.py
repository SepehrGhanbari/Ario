"""Automatic draft patch PRs for redundant adjacent immutable literal dict entries."""
from __future__ import annotations

import ast
import json
import os
import re
import urllib.error
import urllib.parse
from pathlib import Path

from research import ario_proactive_audit as p
from research import ario_review_source as source

RULE = "PY_DUPLICATE_DICT_KEY"
PROBE_BASE = "ario-repair-probe/base-v1"
PROBE_PATH = "implementation/research/ario_repair_live_probe.py"
PROBE_SOURCE = b"\x23 Synthetic repair probe; never deployed.\nPROBE = {\n    'ario_probe': 42,\n    'ario_probe': 42,\n}\n"
LINE = re.compile(rb"""[ \t]+(?:"[A-Za-z0-9_-]+"|'[A-Za-z0-9_-]+'):[ \t]*(?:None|True|False|[0-9]+|"[A-Za-z0-9 _.-]*"|'[A-Za-z0-9 _.-]*'),[ \t]*\r?\n\Z""")


def repair(raw):
    """Remove one byte-identical adjacent entry only if normalized AST agrees.

    No evaluation of expressions, mutable values, comments or arbitrary
    model-generated patches. Preserve every other source byte.
    """
    if type(raw) is not bytes or len(raw) > source.MAX_SOURCE:
        return None
    try:
        raw.decode("utf-8")
        tree = ast.parse(raw)
        lines = raw.splitlines(keepends=True)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Dict):
                continue
            for i in range(1,len(node.keys)):
                a,b = node.keys[i-1:i+1]
                av,bv = node.values[i-1:i+1]
                if not all(isinstance(x,ast.Constant) for x in (a,b,av,bv)):
                    continue
                if (type(a.value) is not str or type(b.value) is not str or a.value != b.value
                        or type(av.value) is not type(bv.value)
                        or type(av.value) not in (type(None), bool, int, str)
                        or av.value != bv.value
                        or a.lineno != av.lineno or b.lineno != bv.lineno or b.lineno != a.lineno+1
                        or not 1 <= a.lineno < b.lineno <= len(lines)):
                    continue
                first,second = lines[a.lineno-1],lines[b.lineno-1]
                if first != second or not LINE.fullmatch(second):
                    continue
                patched = b"".join(lines[:b.lineno-1]+lines[b.lineno:])
                del node.keys[i]
                del node.values[i]
                # Exact normalized AST of the whole module after removing this
                # one redundant literal pair; compilation is syntax-only.
                if ast.dump(ast.parse(patched)) != ast.dump(tree):
                    return None
                compile(patched,"<ario-auto-repair>","exec")
                return {"line":b.lineno,"bytes":patched,"old_sha256":p.sha256(raw),
                        "new_sha256":p.sha256(patched)}
    except (SyntaxError,UnicodeError,ValueError,RecursionError,OverflowError):
        return None
    return None


def choose(root,head,only_path=None):
    report = p.scan(root,head)
    for row in report["files"]:
        if only_path is not None and row["path"] != only_path:
            continue
        if not row["publishable"] or row["status"]!="SCANNED":
            continue
        if not any(x["code"]==RULE for x in row["findings"]):
            continue
        raw=p.git(root,"cat-file","blob",row["blob"])
        patch=repair(raw)
        if patch is not None:
            return dict(patch,path=row["path"],blob=row["blob"])
    return None


class PatchAPI(p.API):
    def get(self,suffix):
        value,more=self._request(suffix)
        if more:
            raise ValueError("incomplete API response")
        return value

    def post(self,suffix,payload):
        value,more=self._request(suffix,payload)
        if more or not isinstance(value,dict):
            raise ValueError("unconfirmed mutation")
        return value

    def existing_ref(self,branch):
        try:
            return self.get("/git/ref/heads/"+branch)["object"]["sha"]
        except urllib.error.HTTPError as exc:
            if exc.code==404:
                return None
            raise


def publish(root,head,api,run_id,*,base="main"):
    if base not in ("main", PROBE_BASE):
        raise ValueError("unsupported repair base")
    probe = base == PROBE_BASE
    def current():
        return api.existing_ref(PROBE_BASE) if probe else api.head()
    if current()!=head:
        return {"status":"STALE_BASE" if probe else "STALE_MAIN"}
    if probe:
        if p.git(root,"show",head+":"+PROBE_PATH)!=PROBE_SOURCE:
            raise ValueError("unexpected probe source")
    patch=choose(root,head,PROBE_PATH) if probe else choose(root,head)
    if patch is None:
        return {"status":"NO_MECHANICALLY_JUSTIFIED_PATCH"}
    path=patch["path"]
    if not source.safe_path(path) or not p.publishable(path):
        raise ValueError("invalid repair path")
    target,reason=p.route(api.issues(),path,RULE)
    if reason=="AMBIGUOUS":
        return {"status":"AMBIGUOUS_RELATED_TOPIC"}
    if target is not None and target.get("pull_request") and target["state"]=="open":
        return {"status":"RELATED_PR_EXISTS","number":target["number"]}
    identifier=p.sha256((path+"\0"+patch["new_sha256"]).encode())
    branch=("ario-repair-probe/fix-" if probe else "ario-auto-fix/")+head[:12]+"-"+identifier[:16]
    link=f"https://github.com/{p.REPO}/blob/{head}/{path}#L{patch['line']}"
    body=("\n".join(["Automated Ario repair candidate (draft; no merge authority).",
        "SYNTHETIC PROBE ONLY — never merge into main." if probe else "Production source repair candidate.",
        f"Source: [{path}:{patch['line']}]({link})",f"Base: {head}",
        f"Before SHA-256: {patch['old_sha256']}",f"After SHA-256: {patch['new_sha256']}",
        "One identical adjacent dictionary entry removed; simple string key and immutable literal value (None, bool, int, or restricted string) only.",
        "Validation: whole-module normalized AST equivalence after removing exactly the redundant pair; syntax compilation succeeded.",
        "Full runtime regression not asserted. Review and normal CI remain required.",
        f"Run: https://github.com/{p.REPO}/actions/runs/{run_id}"])
        + (f"\nRelated: #{target['number']}" if target is not None else ""))
    return publish_candidate(api, head, base, current, branch, path,
        next(x.split()[0] for x in p.git(root,"ls-tree",head,"--",path).decode().splitlines()),
        patch["bytes"], "Ario: remove redundant identical dictionary entry",
        "[DO NOT MERGE] [Ario auto-fix] Synthetic roundtrip" if probe else "[Ario auto-fix] Remove redundant dictionary entry", body)


def publish_candidate(api, head, base, current, branch, path, mode, data, message, title, body):
    """Shared exact-parent, single-file, idempotent draft publication."""
    if mode not in ("100644","100755") or not source.safe_path(path) or current()!=head:
        return {"status":"STALE_OR_INVALID_BASE"}
    query=urllib.parse.urlencode({"head":"SepehrGhanbari:"+branch,"state":"all","per_page":10})
    prior=api.get("/pulls?"+query)
    if not isinstance(prior,list):
        raise ValueError("invalid PR inventory")
    if prior:
        return {"status":"PR_ALREADY_EXISTS","number":prior[0]["number"]}
    parent=api.get("/git/commits/"+head)
    base_tree=parent["tree"]["sha"]
    if parent["sha"]!=head or not p.audit.SHA.fullmatch(base_tree):
        raise ValueError("wrong parent")
    tree=api.post("/git/trees",{"base_tree":base_tree,"tree":[
        {"path":path,"mode":mode,"type":"blob","content":data.decode("utf-8")}]})
    tree_sha=tree["sha"]
    if not p.audit.SHA.fullmatch(tree_sha) or tree_sha==base_tree:
        raise ValueError("invalid tree")
    old=api.existing_ref(branch)
    if current()!=head:
        return {"status":"STALE_MAIN"}
    if old is None:
        commit=api.post("/git/commits",{"message":message,
                                        "tree":tree_sha,"parents":[head]})
        old=commit["sha"]
        if not p.audit.SHA.fullmatch(old):
            raise ValueError("invalid commit")
        ref=api.post("/git/refs",{"ref":"refs/heads/"+branch,"sha":old})
        if ref.get("ref")!="refs/heads/"+branch or ref["object"]["sha"]!=old:
            raise ValueError("unconfirmed branch")
    check=api.get("/git/commits/"+old)
    if check["tree"]["sha"]!=tree_sha or [x["sha"] for x in check["parents"]]!=[head]:
        raise ValueError("existing branch is not the exact candidate")
    if current()!=head:
        return {"status":"STALE_MAIN_BRANCH_RETAINED"}
    pr=api.post("/pulls",{"title":title,
                          "head":branch,"base":base,"draft":True,"body":body})
    if (pr.get("draft") is not True or pr["head"]["sha"]!=old
            or pr["base"]["ref"]!=base or type(pr.get("number")) is not int):
        raise ValueError("PR creation unconfirmed")
    return {"status":"DRAFT_PR_CREATED","number":pr["number"],"head":old}


def main():
    root=Path.cwd().parent
    head=os.environ["ARIO_SOURCE_SHA"]
    if p.git(root,"rev-parse","HEAD").strip().decode()!=head:
        raise ValueError("wrong checkout")
    try:
        result=publish(root,head,PatchAPI(os.environ["ARIO_REPAIR_TOKEN"]),int(os.environ["GITHUB_RUN_ID"]))
        print(json.dumps(result,sort_keys=True))
    except urllib.error.HTTPError as exc:
        # No blind POST retry; preserve candidate branch if creation was denied.
        print(json.dumps({"status":"GITHUB_API_REJECTED","http_status":exc.code}))
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
