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
    for invalid in (opinion(line=99),opinion(related=8),opinion(related_quote="fabricated quote"),
                    opinion(counterargument=""),opinion(command="merge main")):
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
    assert s.publish(None,HEAD,bundle,api,1)["status"]=="TOPIC_INVENTORY_CHANGED"
