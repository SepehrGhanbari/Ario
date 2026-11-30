import ast
from research import ario_auto_repair as r
from research import ario_semantic_critique as s

HEAD="a"*40
CONTEXT={"head":HEAD,"path":"principles/README.md","start":1,"source_hash":"c"*64,
         "lines":[{"line":2,"text":"Memory is not truth."}]}
OFFERED=[{"number":7,"text":"Knowledge and memory: distinguish belief from truth.","state":"open"}]

def opinion(**kw):
    return dict({"decision":"CRITIQUE","kind":"PHILOSOPHICAL","line":2,
         "argument":"Memory alone cannot establish justified belief.",
         "counterargument":"The distinction prevents epistemic laundering.",
         "proposal":"Distinguish first-hand observation from stored testimony.",
         "related":7,"relation":"Both address belief and the truth of memory.",
         "related_quote":"distinguish belief from truth"},**kw)

def test_abstract_critique_and_counterargument():
    assert s.validate(opinion(),CONTEXT,OFFERED)["kind"]=="PHILOSOPHICAL"
    body=s.render(CONTEXT,opinion(),1)
    assert "Counterargument" in body and "#L2" in body and "fallible" in body

def test_no_forced_criticism_and_no_model_authority():
    import pytest
    assert s.validate({"decision":"NO_FINDING"},CONTEXT,OFFERED)=={"decision":"NO_FINDING"}
    for invalid in (opinion(line=99),opinion(counterargument=""),opinion(command="merge main")):
        with pytest.raises(ValueError):
            s.validate(invalid,CONTEXT,OFFERED)
    assert "＠owner" in s.plain("@owner <script>")

def test_safe_repair_only_exact_redundant_singleton():
    original=b"d = {\n    'x': True,\n    'x': True,\n    'y': False,\n}\n"
    candidate=r.repair(original)
    assert candidate["line"]==3
    assert candidate["bytes"]==b"d = {\n    'x': True,\n    'y': False,\n}\n"
    assert r.repair(candidate["bytes"]) is None
    assert ast.literal_eval(ast.parse(original).body[0].value)==ast.literal_eval(ast.parse(candidate["bytes"]).body[0].value)

def test_context_dependent_changes_never_autofixed():
    for data in (b"d={\n 'x': True,\n 'x': False,\n}\n",
                 b"d={\n 'x': call(),\n 'x': call(),\n}\n",
                 b"d={\n 'x': [],\n 'x': [],\n}\n",
                 b"d={\n 'x': True, # retain\n 'x': True, # retain\n}\n",
                 b"d={'x': True, 'x': True}\n"):
        assert r.repair(data) is None

def test_semantic_candidate_selection_not_exact_path_only():
    rows=[{"number":1,"state":"open","title":"Memory and truth","body":"Belief and epistemic knowledge"},
          {"number":2,"state":"open","title":"Unrelated compiler bug","body":"Stack allocation"}]
    assert s.candidates(rows,CONTEXT)[0]["number"]==1

def test_semantic_publication_and_dedup(monkeypatch):
    from research import ario_proactive_audit as p
    rows=[{"number":7,"state":"open","title":"Knowledge and memory: distinguish belief from truth.","body":""}]
    offered=s.candidates(rows,CONTEXT)
    bundle={"context":{k:v for k,v in CONTEXT.items() if k!="lines"},
            "candidates":offered,"result":opinion()}
    monkeypatch.setattr(s,"excerpt",lambda *a: CONTEXT)
    class API:
        history=[]
        def head(self): return HEAD
        def issues(self): return rows
        def comments(self,n): return self.history
        def comment(self,n,body):
            self.history.append({"body":body,"user":{"id":p.BOT_ID,"login":"github-actions[bot]"}})
            return 10
    api=API()
    assert s.publish(None,HEAD,bundle,api,1)["status"]=="COMMENT_PUBLISHED"
    assert s.publish(None,HEAD,bundle,api,1)["status"]=="ALREADY_PUBLISHED"
    rows[0]["body"]="changed"
    assert s.publish(None,HEAD,bundle,api,1)["status"]=="ALREADY_PUBLISHED"


def test_route_failure_preserves_valid_opinion():
    for raw in (opinion(related=8), opinion(related_quote="fabricated quote"),
                opinion(related="7"), opinion(relation=None),
                {k:v for k,v in opinion().items() if k not in ("related","relation","related_quote")}):
        accepted=s.validate(raw,CONTEXT,OFFERED)
        assert accepted["argument"]==opinion()["argument"]
        route=s.resolve_route(accepted,OFFERED)
        assert route["status"]=="RELATED_UNVERIFIED" and route["number"]==0
    assert s.resolve_route(opinion(),OFFERED)["number"]==7
    assert s.resolve_route(opinion(related=0,related_quote=""),OFFERED)["status"]=="NO_TOPIC_SELECTED"


def test_invalid_route_publishes_opinion_without_false_link(monkeypatch):
    from research import ario_proactive_audit as p
    rows=[{"number":7,"state":"open","title":"Knowledge and memory: distinguish belief from truth.","body":""}]
    offered=s.candidates(rows,CONTEXT)
    monkeypatch.setattr(s,"excerpt",lambda *a: CONTEXT)
    class API:
        def head(self): return HEAD
        def issues(self): return rows
        def comments(self,n): return []
        def comment(self,n,body): raise AssertionError("unverified route must not comment")
        def create(self,title,body):
            rows.append({"number":12,"state":"open","title":title,"body":body,
                         "user":{"id":p.BOT_ID,"login":"github-actions[bot]"}})
            return 12
    bundle={"context":{k:v for k,v in CONTEXT.items() if k!="lines"},
            "candidates":offered,"result":opinion(related_quote="invented quote")}
    api=API()
    result=s.publish(None,HEAD,bundle,api,1)
    assert result=={"status":"ISSUE_CREATED","number":12,"routing":"RELATED_UNVERIFIED"}
    assert opinion()["argument"] in rows[-1]["body"]
    assert "invented quote" not in rows[-1]["body"]
    assert "RELATED_UNVERIFIED" in rows[-1]["body"]
    assert s.publish(None,HEAD,bundle,api,1)["status"]=="ALREADY_PUBLISHED"


def test_changed_topic_creates_fallback_without_discarding(monkeypatch):
    rows=[{"number":7,"state":"open","title":"Knowledge and memory: distinguish belief from truth.","body":""}]
    offered=s.candidates(rows,CONTEXT)
    monkeypatch.setattr(s,"excerpt",lambda *a: CONTEXT)
    class API:
        def head(self): return HEAD
        def issues(self): return rows
        def comments(self,n): return []
        def comment(self,n,body): raise AssertionError("changed topic must not be used")
        def create(self,title,body):
            assert "TOPIC_CHANGED_UNVERIFIED" in body
            assert opinion()["argument"] in body
            return 13
    bundle={"context":{k:v for k,v in CONTEXT.items() if k!="lines"},
            "candidates":offered,"result":opinion()}
    rows[0]["body"]="changed"
    assert s.publish(None,HEAD,bundle,API(),1)=={"status":"ISSUE_CREATED","number":13,"routing":"TOPIC_CHANGED_UNVERIFIED"}


def test_prepare_does_not_retry_valid_opinion_with_bad_route(monkeypatch):
    monkeypatch.setattr(s,"choose",lambda *a: CONTEXT)
    calls=[]
    def infer(context,offered,prior=None):
        calls.append(1)
        return s.validate(opinion(related_quote="fabricated quote"),context,offered)
    monkeypatch.setattr(s,"infer",infer)
    class API:
        def issues(self): return []
    bundle=s.prepare(None,HEAD,API(),1,False)
    assert len(calls)==1
    assert bundle["result"]["argument"]==opinion()["argument"]


def test_distinct_opinion_appends_to_existing_issue_and_prior_is_recalled(monkeypatch):
    from research import ario_proactive_audit as p
    rows=[]
    history=[]
    bot={"id":p.BOT_ID,"login":"github-actions[bot]"}
    monkeypatch.setattr(s,"excerpt",lambda *a: CONTEXT)
    class API:
        def head(self): return HEAD
        def issues(self): return rows
        def comments(self,n): return history
        def create(self,title,body):
            rows.append({"number":12,"state":"open","title":title,"body":body,"user":bot})
            return 12
        def comment(self,n,body):
            assert n==12
            history.append({"body":body,"user":bot})
            return 20
    api=API()
    first=opinion(related=0,related_quote="")
    bundle={"context":{k:v for k,v in CONTEXT.items() if k!="lines"},
            "candidates":[],"result":first}
    assert s.publish(None,HEAD,bundle,api,1)["status"]=="ISSUE_CREATED"
    second=opinion(related=0,related_quote="",argument="Memory can be defeasible evidence even without certainty.")
    bundle["result"]=second
    assert s.publish(None,HEAD,bundle,api,2)["status"]=="COMMENT_PUBLISHED"
    assert first["argument"] in rows[0]["body"] and second["argument"] in history[0]["body"]
    assert s.publish(None,HEAD,bundle,api,3)["status"]=="ALREADY_PUBLISHED"
    prior=s.prior_opinions(api,rows,[],CONTEXT)
    assert len(prior)==2 and second["argument"] in prior[-1]


def test_fingerprint_ignores_routing_and_line_shift_but_not_changed_argument():
    result=opinion()
    shifted=dict(CONTEXT,lines=[{"line":9,"text":"Memory is not truth."}])
    assert s.fingerprint(CONTEXT,result)==s.fingerprint(shifted,opinion(line=9,related=0,related_quote=""))
    assert s.fingerprint(CONTEXT,result)!=s.fingerprint(CONTEXT,opinion(argument="A genuinely different line of reasoning."))


def test_legacy_marker_remains_a_thread_not_a_permanent_rejection():
    from research import ario_proactive_audit as p
    row={"number":9,"body":"<!-- ARIO-SEMANTIC-CRITIQUE-0.1 "+s.marker_key(CONTEXT)+" -->",
         "user":{"id":p.BOT_ID,"login":"github-actions[bot]"}}
    assert s.record_marker(row,s.marker_key(CONTEXT))==("LEGACY",None)
    assert s.history_threads([row],[],CONTEXT)==([row],[9])


def test_topic_rotation_covers_six_domains_even_on_push(monkeypatch):
    paths=["architecture/README.md","implementation/core/working_memory.py",
           "papers/creation-without-sovereignty/paper.md","docs/research/causal.md",
           "principles/README.md","implementation/ario_planner.py"]
    def git(root,*args):
        if args[0]=="ls-tree":
            return ("\0".join(paths)+"\0").encode()
        return b"Substantive source text.\n"
    monkeypatch.setattr(s.p,"git",git)
    chosen=[s.choose(None,HEAD,i,True)["path"] for i in range(6)]
    assert [s.topic_domain(path) for path in chosen]==list(s.DOMAINS)
    assert len(set(chosen))==6
    assert s.choose(None,HEAD,0,True)==s.choose(None,HEAD,0,False)


def test_rotation_skips_blank_file_and_preserves_later_windows(monkeypatch):
    paths=["architecture/a.md","architecture/b.md"]
    def git(root,*args):
        if args[0]=="ls-tree":
            return ("\0".join(paths)+"\0").encode()
        return b"\n" if args[-1].endswith("a.md") else b"content\n"*130
    monkeypatch.setattr(s.p,"git",git)
    assert s.choose(None,HEAD,0,True)["path"]=="architecture/b.md"
    assert s.choose(None,HEAD,2)["start"]==66


def test_pr_claim_publisher_has_pr_write_only():
    from pathlib import Path
    workflow=(Path(__file__).resolve().parents[2]/".github/workflows/ario-semantic-critique.yml").read_text()
    section=workflow.split("  publish-pr-claims:\n",1)[1].split("    steps:\n",1)[0]
    assert "pull-requests: write" in section and "contents: read" in section
    assert "issues: write" not in section and "contents: write" not in section


def test_repair_identical_immutable_literal_values():
    for value in ("0", "42", "'memory'", '"source evidence"'):
        original=("d = {\n    'x': "+value+",\n    'x': "+value+",\n}\n").encode()
        fixed=r.repair(original)
        assert fixed is not None and fixed["line"]==3
        assert ast.literal_eval(ast.parse(original).body[0].value)==ast.literal_eval(ast.parse(fixed["bytes"]).body[0].value)
        assert r.repair(fixed["bytes"]) is None


def test_repair_does_not_extend_to_distinct_or_dynamic_literals():
    for raw in (b"d={\n 'x': True,\n 'x': 1,\n}\n",
                b"d={\n 'x': 1,\n 'x': 2,\n}\n",
                b"d={\n 'x': 'a'+'b',\n 'x': 'a'+'b',\n}\n",
                b"d={\n 'x': 1.0,\n 'x': 1.0,\n}\n"):
        assert r.repair(raw) is None


def test_semantic_scope_includes_non_python_code_and_workflows():
    for path in ("implementation/core/worker.go","implementation/research/bridge.js",
                 ".github/workflows/regression.yml","website/index.html",
                 "experiments/measurement.json","RUN_INTEGRITY_GATE.cmd"):
        assert s.eligible_path(path) and s.supported_text_source(path)
    for path in ("../escape.py","implementation/data.zip","releases/archive.py"):
        assert not s.eligible_path(path)
