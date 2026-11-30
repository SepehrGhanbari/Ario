import subprocess

from research import ario_proactive_audit as p

HEAD = "a" * 40
PATH = "implementation/core/example.py"
CODE = "PY_MUTABLE_DEFAULT"
BOT = {"id": p.BOT_ID, "login": "github-actions[bot]"}
FINDING = {"code": CODE, "lines": [1], "evidence": "b" * 64}


def record(findings=None, status="SCANNED", path=PATH, publishable=True):
    return {"path": path, "blob": "c" * 40, "status": status,
            "publishable": publishable, "findings": [FINDING] if findings is None else findings}


class FakeAPI:
    def __init__(self, rows=()):
        self.rows = list(rows)
        self.history = {}
        self.writes = []
        self.current = HEAD

    def head(self):
        return self.current

    def issues(self):
        return list(self.rows)

    def comments(self, number):
        return self.history.get(number, [])

    def create(self, title, body):
        n = 100 + len(self.rows)
        self.rows.append({"number": n, "state": "open", "title": title,
                          "body": body, "user": BOT})
        self.writes.append(("create", n, body))
        return n

    def comment(self, number, body):
        self.history.setdefault(number, []).append({"body": body, "user": BOT})
        self.writes.append(("comment", number, body))
        return len(self.writes)


def publish(api, *files):
    return p.publish({"head": HEAD, "files": list(files)}, api, 1)


def test_new_then_dedup_then_clear_then_recurrence():
    api = FakeAPI()
    assert publish(api, record())[0]["status"] == "ISSUE_CREATED"
    assert publish(api, record())[0]["status"] == "NO_NEW_EVIDENCE"
    assert publish(api, record([]))[0]["status"] == "COMMENT_PUBLISHED"
    assert "Reassessment" in api.writes[-1][2]
    assert publish(api, record([]))[0]["status"] == "NO_NEW_EVIDENCE"
    assert publish(api, record())[0]["status"] == "COMMENT_PUBLISHED"
    assert len(api.rows) == 1
    assert len(api.writes) == 3


def test_existing_pr_or_issue_gets_comment_not_new_issue():
    for extra in ({}, {"pull_request": {}}):
        row = {"number": 17, "state": "open", "title": "Fix mutable default",
               "body": PATH, "user": {"id": 1}, **extra}
        api = FakeAPI([row])
        assert publish(api, record())[0]["number"] == 17
        assert api.writes[0][0] == "comment"
        assert publish(api, record())[0]["status"] == "NO_NEW_EVIDENCE"


def test_ambiguous_existing_items_are_not_duplicated():
    api = FakeAPI([{"number": n, "state": "open", "title": CODE, "body": PATH}
                   for n in (1, 2)])
    assert publish(api, record())[0]["status"] == "AMBIGUOUS"
    assert not api.writes


def test_human_marker_not_authoritative_and_path_exact():
    body, _ = p.message(HEAD, record(), CODE, FINDING, 1)
    row = {"number": 1, "state": "open", "title": CODE, "body": body,
           "user": {"id": 1, "login": "not-a-bot"}}
    assert p.marker(row, p.key_for(PATH, CODE)) is None
    api = FakeAPI([row])
    assert publish(api, record())[0]["status"] == "COMMENT_PUBLISHED"
    assert not p.exact_match({"title": CODE, "body": PATH + ".bak"}, PATH, CODE)
    assert not p.exact_match({"title": CODE, "body": PATH.upper()}, PATH, CODE)


def test_unknown_report_only_and_stale_main_never_write():
    api = FakeAPI()
    publish(api, record(status="UNKNOWN"), record(publishable=False))
    assert not api.writes
    api.current = "d" * 40
    assert publish(api, record())[0]["status"] == "STALE_MAIN"
    assert not api.writes


def test_budget_and_fresh_main_recheck():
    api = FakeAPI()
    files = [record(path=f"implementation/core/f{i}.py") for i in range(5)]
    actions = publish(api, *files)
    assert len(api.writes) == p.MAX_WRITES
    assert actions[-1]["status"] == "PUBLICATION_BUDGET_REACHED"

    class Stale(FakeAPI):
        def __init__(self):
            super().__init__()
            self.n = 0
        def head(self):
            self.n += 1
            return HEAD if self.n == 1 else "d" * 40
    stale = Stale()
    assert publish(stale, record())[-1]["status"] == "STALE_MAIN"
    assert not stale.writes


def test_exact_git_tree_scan_and_report_only_fixtures(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args])
    git("init")
    git("config", "user.email", "audit@example.invalid")
    git("config", "user.name", "Audit fixture")
    for relative in (PATH, "implementation/tests/test_deliberate.py"):
        file = tmp_path / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("def f(x=[]):\n    return x\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-m", "fixture")
    head = git("rev-parse", "HEAD").strip().decode()
    # Working-tree edit must not change the pinned audit.
    (tmp_path / PATH).write_text("def f(x=None):\n    return x\n", encoding="utf-8")
    report = p.scan(tmp_path, head)
    assert report["python_files"] == report["scanned"] == 2
    rows = {r["path"]: r for r in report["files"]}
    assert rows[PATH]["findings"][0]["code"] == CODE
    assert rows[PATH]["publishable"]
    assert not rows["implementation/tests/test_deliberate.py"]["publishable"]


def test_line_shift_does_not_duplicate_evidence(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args])
    git("init")
    git("config", "user.email", "audit@example.invalid")
    git("config", "user.name", "Audit fixture")
    file = tmp_path / PATH
    file.parent.mkdir(parents=True)
    def commit(text):
        file.write_text(text, encoding="utf-8")
        git("add", ".")
        git("commit", "-m", "fixture")
        return p.scan(tmp_path, git("rev-parse", "HEAD").strip().decode())["files"][0]["findings"][0]
    a = commit("def f(x=[]):\n    return x\n")
    b = commit("\n# unrelated edit\n\ndef f(x=[]):\n    return x\n")
    assert a["lines"] != b["lines"]
    assert a["evidence"] == b["evidence"]
