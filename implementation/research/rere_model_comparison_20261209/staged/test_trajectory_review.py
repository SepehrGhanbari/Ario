"""Opt-in trajectory reconstruction is source-bound and separates the two assessments."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import json
import copy
import pytest

_PATH = Path(__file__).resolve().parents[1] / "local_live_memory" / "ario_live_v09_1.py"
_SPEC = importlib.util.spec_from_file_location("trajectory_live", _PATH)
live = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(live)


def packet():
    return {"anchor": "a"*64, "scope": "b"*64, "paths": [],
            "coverage": {"external_interventions": "NOT_ATTACHED"},
            "observation": {"outcomes": [{"workflow_status": "STOPPED"}]},
            "historical_interpretation": {"old": "unique prior model story"}}


def test_staged_review_freezes_current_and_withholds_history():
    source = packet()
    memory = SimpleNamespace(read_trajectory=lambda anchor: copy.deepcopy(source))
    calls = []
    def chat(mod, question, records):
        data = records[0]["planner_trajectory"]
        calls.append((question, data))
        return "my independent assessment" if len(calls) == 1 else "my revised assessment"
    answer = live.review_planner_trajectory(None, memory, source["anchor"], "old story?", chat)
    assert len(calls) == 2
    assert calls[0][1]["phase"] == "INDEPENDENT_RECONSTRUCTION"
    assert "historical_interpretation" not in calls[0][1]
    assert "old story?" not in calls[0][0]
    assert calls[1][1]["historical_interpretation"] == source["historical_interpretation"]
    assert calls[1][1]["independent_current_assessment"]["text"] == "my independent assessment"
    assert calls[1][1]["independent_current_assessment"]["sha256"] == live.sha(b"my independent assessment")
    assert calls[0][1]["trajectory_sha256"] == calls[1][1]["trajectory_sha256"]
    assert "authority=NONE; claim_truth=UNKNOWN" in answer
    assert "my independent assessment" in answer and "my revised assessment" in answer


def test_changed_binding_aborts_before_second_call():
    source = packet()
    count = 0
    def read(anchor):
        nonlocal count
        count += 1
        data = copy.deepcopy(source)
        if count > 1:
            data["observation"]["outcomes"][0]["workflow_status"] = "COMPLETED"
        return data
    calls = []
    def chat(*args):
        calls.append(args)
        return "draft"
    with pytest.raises(ValueError, match="changed"):
        live.review_planner_trajectory(None, SimpleNamespace(read_trajectory=read), source["anchor"], "", chat)
    assert len(calls) == 1


def test_exact_wire_and_budget(monkeypatch):
    calls = []
    class Response:
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def readline(self,limit):
            if getattr(self,"done",False): return b""
            self.done=True
            return b'{"message":{"content":"draft"},"done":true,"done_reason":"stop"}\n'
    class Opener:
        def open(self,request,timeout):
            calls.append(json.loads(request.data))
            return Response()
    monkeypatch.setattr(live.urllib.request,"build_opener",lambda *args:Opener())
    mod=SimpleNamespace(OLLAMA_URL="http://127.0.0.1:11434",IDENTITY=None,PRINCIPLES=None,
                        MODEL="test",MAX_PREDICT=256,OLLAMA_TIMEOUT=5)
    p=packet(); del p["historical_interpretation"]; p["phase"]="INDEPENDENT_RECONSTRUCTION"
    assert live.local_chat(mod,"reconstruct",[{"planner_trajectory":p}])=="draft"
    assert json.loads(calls[0]["messages"][1]["content"]) == p
    assert calls[0]["messages"][2]["content"]=="reconstruct"
    assert calls[0]["options"]["num_ctx"]==16384
    p["observation"]["huge"]="x"*20000
    with pytest.raises(ValueError,match="context budget"):
        live.local_chat(mod,"reconstruct",[{"planner_trajectory":p}])
    assert len(calls)==1



def test_pinned_code_excerpt_and_tampered_digest(tmp_path):
    source = tmp_path / "fixture.py"
    raw = b"line one\nline two\nline three\n"
    source.write_bytes(raw)
    data = packet()
    data["observation"]["outcomes"][0]["outcome_sha256"] = data["anchor"]
    data["observation"]["nonexecution_choices"] = []
    pin = {"role": "EXPERIMENT_SOURCE", "path": source, "anchor": data["anchor"],
           "sha256": live.sha(raw), "lines": [2, 3]}
    result = live.planner_trajectory_sources(copy.deepcopy(data), [pin])
    row = result["observation"]["attached_sources"][0]
    assert row["source_excerpt"] == "line two\nline three\n"
    assert str(source) not in json.dumps(result)
    source.write_bytes(raw + b"tampered\n")
    with pytest.raises(ValueError, match="digest mismatch"):
        live.planner_trajectory_sources(copy.deepcopy(data), [pin])
    pin["anchor"] = "c"*64
    with pytest.raises(ValueError, match="selected outcome"):
        live.planner_trajectory_sources(copy.deepcopy(data), [pin])


def test_budget_blocks_both_calls(monkeypatch):
    data = packet()
    data["historical_interpretation"]["huge"] = "x"*30000
    memory = SimpleNamespace(read_trajectory=lambda anchor: copy.deepcopy(data))
    calls = []
    class Never:
        def open(self,*a,**kw):
            calls.append(a)
            raise AssertionError("no inference expected")
    monkeypatch.setattr(live.urllib.request,"build_opener",lambda *args:Never())
    mod=SimpleNamespace(OLLAMA_URL="http://127.0.0.1:11434",IDENTITY=None,PRINCIPLES=None,
                        MODEL="test",MAX_PREDICT=512,OLLAMA_TIMEOUT=5)
    with pytest.raises(ValueError, match="context budget"):
        live.review_planner_trajectory(mod,memory,data["anchor"],"question",live.local_chat)
    assert not calls


def test_output_cutoff_rejected(monkeypatch):
    class Response:
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def readline(self,limit):
            return b'{"message":{"content":"partial"},"done":true,"done_reason":"length"}\n'
    class Opener:
        def open(self,request,timeout): return Response()
    monkeypatch.setattr(live.urllib.request,"build_opener",lambda *args:Opener())
    mod=SimpleNamespace(OLLAMA_URL="http://127.0.0.1:11434",IDENTITY=None,PRINCIPLES=None,
                        MODEL="test",MAX_PREDICT=256,OLLAMA_TIMEOUT=5)
    p=packet(); p["phase"]="INDEPENDENT_RECONSTRUCTION"; del p["historical_interpretation"]
    with pytest.raises(RuntimeError,match="finish naturally"):
        live.local_chat(mod,"reconstruct",[{"planner_trajectory":p}])


def test_changed_binding_after_critique_rejects_result():
    data = packet()
    count = 0
    def read(anchor):
        nonlocal count
        count += 1
        result = copy.deepcopy(data)
        if count == 3:
            result["historical_interpretation"]["old"] = "altered"
        return result
    calls=[]
    def chat(*args):
        calls.append(args)
        return "assessment"
    with pytest.raises(ValueError,match="changed"):
        live.review_planner_trajectory(None,SimpleNamespace(read_trajectory=read),data["anchor"],"",chat)
    assert len(calls)==2
