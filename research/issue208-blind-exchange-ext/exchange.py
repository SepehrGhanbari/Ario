import json,hashlib,subprocess,sys,pathlib,collections
ROOT=pathlib.Path(__file__).resolve().parent
ENGINE=pathlib.Path(sys.argv[1]).resolve()
OUT=pathlib.Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True,exist_ok=True)
PIN="4f9a10deac4ef101ad51408df3fa7cc98bd6ed36"
ROSTER="ccaec24c1a23baf11cc0139afbe15814f77e9b6c7df783685a76d990ec30b97a"
def canon(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(x): return hashlib.sha256(canon(x)).hexdigest()
def save(p,x): p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n",encoding="utf-8")
assert subprocess.check_output(["git","-C",str(ENGINE),"rev-parse","HEAD"],text=True).strip()==PIN
cases=json.loads((ROOT/"public_cases.json").read_text())
assert len(cases)==len({c["case_id"] for c in cases})==28
assert digest(cases)==ROSTER
methods=("integrated","bounds_only","fixed_two","association")
answers=json.loads((ROOT/"reviewer_responses.json").read_text()) if (ROOT/"reviewer_responses.json").exists() else {}
requests=[]; records=[]; errors=[]; consumed=set()
for case in cases:
    cid=case["case_id"]
    folder=OUT/cid
    folder.mkdir(exist_ok=True)
    save(folder/"case.json",case)
    for m in methods:
        t=[]; steps=[]
        while True:
            save(folder/(m+"-transcript.json"),t)
            p=subprocess.run([sys.executable,"-B",str(ENGINE/"research/issue208-finite-scm-v0.9/cli.py"),"step",str(folder/"case.json"),m,str(folder/(m+"-transcript.json"))],capture_output=True,text=True)
            if p.returncode:
                errors.append({"case_id":cid,"method":m,"transcript":t,"error":p.stderr})
                break
            r=json.loads(p.stdout)
            assert digest(r["record"])==r["sha256"]
            assert r["record"]["case_digest"]==digest(case)
            steps.append(r)
            if r["record"]["status"]=="TERMINAL":
                break
            q=r["record"]["query"]
            key=cid+"|"+m+"|"+str(len(t))+"|"+q
            if key not in answers:
                requests.append({"case_id":cid,"method":m,"step":len(t),"query":q,"request_sha256":r["sha256"]})
                break
            entry=answers[key]
            assert set(entry)=={"request_sha256","p_y1"} and entry["request_sha256"]==r["sha256"]
            consumed.add(key)
            t.append({"query":q,"p_y1":entry["p_y1"]})
        save(folder/(m+"-steps.json"),steps)
        if steps:
            records.append({"case_id":cid,"method":m,"receipt":steps[-1]})
assert set(answers)==consumed, "Unrequested or stale answer supplied"
save(OUT/"requests.json",requests)
save(OUT/"latest_receipts.json",records)
save(OUT/"errors.json",errors)
counts=collections.Counter(r["receipt"]["record"]["status"] for r in records)
summary={"engine":PIN,"roster":ROSTER,"pairs":112,"terminal":counts["TERMINAL"],"pending":len(requests),"errors":len(errors),"records_digest":digest(records),"requests_digest":digest(requests),"requests":requests}
save(OUT/"summary.json",summary)
print("BLIND_EXCHANGE_SUMMARY="+json.dumps(summary,separators=(",",":")))
if errors: print("BLIND_EXCHANGE_ERRORS="+json.dumps(errors,separators=(",",":")))
