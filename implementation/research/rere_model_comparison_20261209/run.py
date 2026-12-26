import hashlib, json, os, pathlib, sys, time, urllib.request

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def main():
    root = pathlib.Path(__file__).parent
    phase = sys.argv[2] if len(sys.argv) > 2 else "original"
    assert phase in ("original", "trajectory")
    raw = (root / ("cases.json" if phase == "original" else "trajectory_cases.json")).read_bytes()
    spec = json.loads(raw)
    cases = spec["cases"]
    if phase == "original":
        assert [x["id"] for x in cases] == ["H_gate","H_neutral","R2","R3","A","B"]
        assert cases[0]["messages"][1:] == cases[1]["messages"][1:]
        a, b = cases[-2:]
        aa, bb = [json.loads(x["messages"][1]["content"].split("\n",1)[1]) for x in (a,b)]
        del bb["original_archived_interpretation_not_proof"]
        assert aa == bb and a["messages"][0] == b["messages"][0] and a["messages"][2] == b["messages"][2]
    else:
        assert [x["id"] for x in cases] == ["T_outcomes","T_choices","T_provenance"]
        a,b,c = cases
        aa,bb,cc = [json.loads(x["messages"][1]["content"].split("\n",1)[1]) for x in cases]
        assert {k:v for k,v in bb.items() if k!="related_nonexecution_choices"} == aa
        assert {k:v for k,v in cc.items() if k!="experiment_provenance"} == bb
        assert all({k:v for k,v in x.items() if k not in ("id","messages")} == {k:v for k,v in a.items() if k not in ("id","messages")} and x["messages"][0]==a["messages"][0] and x["messages"][2]==a["messages"][2] for x in cases)
    label = sys.argv[1]
    assert label in ("7b", "14b")
    assert phase != "trajectory" or label == "14b"
    result = pathlib.Path(os.environ["RUNNER_TEMP"]) / ("rere-comparison-" + label)
    result.mkdir(exist_ok=False)
    (result / "cases.json").write_bytes(raw)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    errors = 0
    for case in cases:
        name = case["id"]
        payload = {k:v for k,v in case.items() if k != "id"}
        payload.update(model="ario-compare", stream=False)
        req = json.dumps(payload, ensure_ascii=False, separators=(",",":")).encode()
        (result / (name + ".request.json")).write_bytes(req)
        start = time.monotonic()
        row = {"case":name,"model":label,"fixture_sha256":digest(raw),"request_sha256":digest(req)}
        try:
            request = urllib.request.Request("http://127.0.0.1:18080/v1/chat/completions",data=req,headers={"Content-Type":"application/json"})
            with opener.open(request,timeout=1200) as response:
                response_bytes = response.read(4*1024*1024+1)
            assert len(response_bytes)<=4*1024*1024
            (result / (name + ".response.json")).write_bytes(response_bytes)
            obj=json.loads(response_bytes)
            choice=obj["choices"][0]
            answer=choice["message"]["content"]
            assert isinstance(answer,str) and answer.strip()
            row.update(status="COMPLETE_UNSCORED",answer=answer,answer_sha256=digest(answer.encode()),finish_reason=choice["finish_reason"],usage=obj.get("usage"))
        except Exception as exc:
            errors+=1
            row.update(status="FAILED",error_type=type(exc).__name__,error=str(exc)[:500])
        row["seconds"]=time.monotonic()-start
        with (result/"results.jsonl").open("a",encoding="utf8") as out:
            out.write(json.dumps(row,ensure_ascii=False)+"\n")
        print(json.dumps(row,ensure_ascii=False),flush=True)
    return int(errors>0)

if __name__=="__main__":
    raise SystemExit(main())
