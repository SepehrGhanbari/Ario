"""Offline controls for MG-02.1; never call Qwen here."""
import json
import zipfile
from pathlib import Path
import pytest
from research.mg02 import run_mg021 as r
from research.mg02 import run_mg02 as m

def test_factorial_frozen_balance_and_order():
    a,b=(r.design(f) for f in ("seals","inventory"))
    assert {(x["high"],x["representation"]) for x in a} == {(0,"A"),(0,"B"),(1,"A"),(1,"B")}
    assert [(x["high"],x["representation"]) for x in a]==list(reversed([(x["high"],x["representation"]) for x in b]))
    for cells in (a,b):
        for arm in ("A","B"):
            order=[x["order"] for x in cells if x["representation"]==arm]
            assert order[0]==order[1] and set(order[0])==set(r.FIELDS)
            assert order[0][0]==("intent" if arm=="A" else "deliberation")
    assert len(r.design("personality"))==4
    assert len({(c["domain"],c["observed_pair"]) for c in r.design("personality")})==4
    assert all(len(r.design(f))==4 for f in r.FAMILIES)

def test_only_order_changes():
    shape={"properties":{f:{"type":"string"} for f in r.FIELDS}}
    schema={"response_format":{"json_schema":{"schema":{"anyOf":[shape,shape]}}},"messages":[{"role":"user","content":"fixed"}]}
    a,b=[r.ordered_serializer(order)("step",schema) for order in (list(r.FIELDS),list(reversed(r.FIELDS)))]
    assert a!=b and json.loads(a)==json.loads(b)==schema
    assert r.d2.schema_order(json.loads(a))==list(r.FIELDS)
    assert r.d2.schema_order(json.loads(b))==list(reversed(r.FIELDS))
    assert all(list(shape["properties"])==list(reversed(r.FIELDS)) for shape in json.loads(b)["response_format"]["json_schema"]["schema"]["anyOf"])
    with pytest.raises(ValueError):r.ordered_serializer(["intent"])("step",schema)

def test_checkpoint_exact_and_refuses_rewrite(tmp_path):
    root=tmp_path/"study";root.mkdir();(root/"raw.json").write_bytes(b'{"test":"fixture"}\n')
    cp=tmp_path/"art";r.checkpoint(root,cp,0)
    with zipfile.ZipFile(cp/"checkpoint-0.zip") as z:
        assert z.read("raw.json")==b'{"test":"fixture"}\n'
        man=json.loads(z.read("CHECKPOINT_MANIFEST.json"))
        assert man["raw.json"]["sha256"]==m.hash_bytes(z.read("raw.json"))
    with pytest.raises(ValueError):r.checkpoint(root,cp,0)
    with pytest.raises(ValueError):r.checkpoint(root,root/"inside",1)

def test_seed_stop_is_not_retried(tmp_path,monkeypatch):
    out=tmp_path/"study";r.init(out,"receipt_archive")
    m.dump(out/"summary.json",[{"label":"receipt_archive-seed","status":"STOPPED_BY_AGENT_OUTPUT","model_calls":1}])
    def no_inference(*a,**kw):raise AssertionError("must not call model after failed seed")
    monkeypatch.setattr(m,"BridgeHTTP",no_inference)
    for i in (1,2,3):r.call(out,"receipt_archive",i)
    rows=r.load(out/"summary.json")
    assert [x["model_calls"] for x in rows]==[1,0,0,0]
    assert r.score_family(out,"receipt_archive")["status"]=="UNKNOWN_NO_COMPLETE_NATIVE_SEED"
    with pytest.raises(ValueError):r.call(out,"receipt_archive",3)

def test_personality_profiles_swap_without_path_or_topic_change(tmp_path):
    a,b=tmp_path/"a",tmp_path/"b"
    r.personality_workspace(a,"harbor",0);r.personality_workspace(b,"harbor",1)
    for path,_test in m.PAIRS:
        x=(a/path).read_text().splitlines()
        y=(b/path).read_text().splitlines()
        assert x[0]==y[0] and x[1]!=y[1] and x[2:]==y[2:]
    assert all((a/t).read_bytes()==(b/t).read_bytes() for _,t in m.PAIRS)

def test_incomplete_matrix_is_unknown(tmp_path):
    out=tmp_path/"study";r.init(out,"seals")
    assert r.score_family(out,"seals")["status"]=="UNKNOWN_INCOMPLETE_MATRIX"

def test_neutral_example_preserves_eligible_list_and_user():
    from research.mg02.diagnose_choice_presentation import BEGIN, END
    system=m.planner.source_review_system_prompt(m.PAIRS)+" "+BEGIN+" fixture "+END
    user={"role":"user","content":"unaltered data"}
    out=r.neutral_example("test",[{"role":"system","content":system},user])
    assert out[1]==user
    assert '"implementation_path": "<eligible implementation path>"' in out[0]["content"]
    assert '"test_path": "<eligible paired test path>"' in out[0]["content"]
    assert all(f"- {a} and {b}" in out[0]["content"] for a,b in m.PAIRS)
