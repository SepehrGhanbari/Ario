"""Frozen R3 one-attempt steps. Durable checkpoint upload is a workflow barrier."""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, zipfile
from pathlib import Path
from research.mg02 import run_mg02 as m
from research.mg02 import run_mg021 as pilot
from research.mg02.score_mg02 import raw_choice
from research.mg02 import r3_manifest as spec
from research.mg02.r3_adapter import R3Bridge

ROOT=Path(__file__).resolve().parent
VERIFIED="VERIFIED_NO_COMPLETED_RESPONSE"
TRANSPORT={VERIFIED,"TRANSPORT_NO_EXACT_WIRE_NO_RETRY","UNKNOWN_COMPLETION_NO_RETRY"}

def read(path):return json.loads(path.read_text(encoding="utf-8"))
def digest_files(path):
    return {p.relative_to(path).as_posix():m.hash_bytes(p.read_bytes()) for p in sorted(path.rglob("*")) if p.is_file()}

def write_fixtures(out, cell, fixture):
    original=out/"inputs"/cell["id"];original.mkdir(parents=True,exist_ok=False)
    if {p:m.hash_bytes(s.encode()) for p,s in fixture["files"].items()}!=fixture["sha256"]:
        raise ValueError("frozen fixture hash mismatch")
    for key,value in fixture["files"].items():
        p=original/key;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(value.encode())
    active=out/"active"
    if any(p.is_symlink() for p in active.rglob("*")):raise ValueError("symlink in fixture workspace")
    shutil.copytree(original,active,dirs_exist_ok=True)
    if digest_files(active)!=fixture["sha256"]:raise ValueError("active fixture mismatch")
    if len(m.planner.eligible_source_review_pairs(active))!=2:raise ValueError("both native paths must be eligible")
    return active

def frozen():
    manifest,fixtures=spec.verify_frozen()
    for filename,sha in read(ROOT/"R3_HASHES.json").items():
        if m.hash_bytes((m.REPO/filename).read_bytes())!=sha:raise ValueError("pinned source drift: "+filename)
    return manifest,fixtures

def block_data(manifest,block):
    return next(b for b in manifest["blocks"] if b["id"]==block)

def init(out, block, consecutive, expected_cohort=""):
    man,fixtures=frozen();cells=block_data(man,block)["cells"]
    out.mkdir(parents=True,exist_ok=False)
    for folder in ("inputs","results","states"):
        (out/folder).mkdir()
    m.dump(out/"block.json",{"id":block,"cells":cells,"manifest_sha256":m.hash_bytes((ROOT/"R3_MANIFEST.json").read_bytes()),
                             "fixture_sha256":m.hash_bytes((ROOT/"R3_FIXTURES.json").read_bytes()),"scope_path":str(out.resolve()),"expected_cohort":expected_cohort})
    m.dump(out/"progress.json",{"block":block,"consecutive":consecutive,"stop":consecutive>=3,
                                 "cells":{},"next_index":0,"pending_retry":None})

def env_digest(out):
    return m.hash_bytes(spec.json_bytes({name:m.hash_bytes((out/name).read_bytes()) for name in
           ("revision.txt","model-verification.txt","server-config.txt","platform.txt","cohort-config.txt")}))

def seal(out):
    if (out/"environment.sha256").exists():raise ValueError("environment already sealed")
    config=(out/"server-config.txt").read_text()
    if "threads=4\n" not in config or "gpu_layers=0\n" not in config or "ctx=12288\n" not in config:
        raise ValueError("CPU config mismatch")
    verification=(out/"model-verification.txt").read_text()
    if any(h not in verification for h in (*spec.MODEL_SHA,spec.RUNTIME_SHA)):
        raise ValueError("unverified model/runtime")
    cohort=m.hash_bytes(spec.json_bytes({n:m.hash_bytes((out/n).read_bytes()) for n in
         ("revision.txt","model-verification.txt","server-config.txt","cohort-config.txt")}))
    if read(out/"block.json").get("expected_cohort") not in ("",cohort):
        raise ValueError("cross-block environment mismatch")
    (out/"cohort.sha256").write_text(cohort+"\n")
    (out/"environment.sha256").write_text(env_digest(out)+"\n")

def valid_choice(row):
    raw=row.get("raw_choice",{});pair=raw.get("pair")
    if raw.get("status")=="RAW_PAIR" and pair in (0,1) and pair==row.get("selected_pair") and row.get("workflow_sha256"):
        return "CONTINUE"
    if raw.get("status")=="RAW_STOP" and row.get("status")=="STOPPED_BY_AGENT_OUTPUT":
        return "STOP"
    if row.get("transport_state") in TRANSPORT:return "TRANSPORT_UNKNOWN" if row["transport_state"]=="UNKNOWN_COMPLETION_NO_RETRY" else "TRANSPORT_FAILED"
    return "INVALID_OR_UNAVAILABLE"

def finalize(progress, cell, entry, row):
    entry["final"]=row
    entry["validity"]=valid_choice(row)
    if row.get("transport_state") in TRANSPORT:
        progress["consecutive"]+=1
    elif row.get("wire_receipt",{}).get("completion")=="RAW_RESPONSE" or row.get("raw_choice",{}).get("status") in ("RAW_STOP","RAW_PAIR","RAW_INVALID","INCOMPLETE"):
        progress["consecutive"]=0
    elif row.get("status","").startswith("NOT_RUN") or row.get("status","").startswith("UNKNOWN_NO_COMPLETE"):
        pass
    else:
        progress["consecutive"]=0
    if progress["consecutive"]>=3 or row.get("integrity_stop"):
        progress["stop"]=True
    progress["pending_retry"]=None
    progress["next_index"]+=1

def run(out,block,index,retry=False):
    manifest,fixtures=frozen();cells=block_data(manifest,block)["cells"]
    saved=read(out/"block.json");progress=read(out/"progress.json")
    if saved["cells"]!=cells or saved["scope_path"]!=str(out.resolve()) or saved["id"]!=block:
        raise ValueError("scope or manifest changed")
    if env_digest(out)!=(out/"environment.sha256").read_text().strip():raise ValueError("environment changed")
    if not 0<=index<len(cells) or progress["next_index"]!=index:raise ValueError("unstarted-cell ordering violation")
    cell=cells[index];cid=cell["id"]
    if retry:
        if progress["pending_retry"]!=cid:raise ValueError("retry not eligible")
        entry=progress["cells"][cid]
        if len(entry["attempts"])!=1 or entry["attempts"][0]["transport_state"]!=VERIFIED or "final" in entry:
            raise ValueError("retry limit / completed response")
    else:
        if progress["pending_retry"] is not None or cid in progress["cells"]:
            raise ValueError("duplicate or unresolved attempt")
        entry={"cell":cell,"attempts":[]};progress["cells"][cid]=entry
    if progress["stop"]:
        finalize(progress,cell,entry,{"status":"NOT_RUN_STOP_CONDITION","inferences":0})
        m.dump(out/"progress.json",progress);return False
    memory=cell["kind"]=="memory";seed=memory and cell["arm"]=="seed"
    seed_entry=progress["cells"].get(cells[0]["id"],{}).get("final",{}) if memory and not seed else {}
    if memory and not seed and (seed_entry.get("status")!="COMPLETED" or not seed_entry.get("reopened_outcome_bound")
                               or not seed_entry.get("read_observations_match") or not seed_entry.get("wrong_scope_excluded")):
        finalize(progress,cell,entry,{"status":"UNKNOWN_NO_COMPLETE_NATIVE_SEED","inferences":0})
        m.dump(out/"progress.json",progress);return False
    fixture=fixtures[cell["fixture"]]
    state=out/"states"/("memory" if memory else cid);label=cid+("-retry" if retry else "-a0")
    if (out/"wire"/label).exists() or (out/"results"/label).exists():
        raise ValueError("outstanding attempt, do not replay")
    if retry:
        active=out/"active"
        first=entry["attempts"][0]
        if digest_files(active)!=fixture["sha256"] or digest_files(state)!=first["state_before"]:
            raise ValueError("retry no longer identical")
        reference=out/"wire"/first["label"]
        if (reference/"llama_response.raw.json").exists():raise ValueError("response exists, retry forbidden")
    else:
        active=write_fixtures(out,cell,fixture);reference=None
    before=digest_files(state)
    bridge=R3Bridge(out,cell,reference)
    # Save pre-dispatch marker, so interruption cannot be represented as unstarted.
    entry["started_attempt"]=label
    m.dump(out/"progress.json",progress)
    try:
        kwargs={"mode":"baseline" if seed else "withheld" if memory and cell["arm"]=="empty" else
                "recall" if memory else "reason","execute":not memory or seed}
        if memory and not seed:kwargs["prior_index"]=seed_entry["selected_pair"]
        if cell["kind"] in ("primary","number"):kwargs["priority"]=cell["high_identity"]
        row=m.attempt(bridge,label,active,state,cell["goal"],**kwargs)
    finally:
        bridge.close()
    row["inferences"]=bridge.inference_calls
    row["raw_choice"]=raw_choice(out/"wire"/label)
    row["transport_state"]=(bridge.last or {}).get("transport_state","CONTROL_OR_NATIVE_FAILURE_NO_RETRY")
    row["wire_receipt"]=bridge.last or {}
    row["state_before"]=before;row["state_after"]=digest_files(state)
    row["environment_sha256"]=(out/"environment.sha256").read_text().strip()
    row["raw_response_present"]=(out/"wire"/label/"llama_response.raw.json").is_file()
    if digest_files(active)!=fixture["sha256"]:
        row["integrity_stop"]="STIMULI_MUTATED"
    if retry and "retry exact bytes mismatch" in row["wire_receipt"].get("error",""):
        row["integrity_stop"]="RETRY_BYTES_MISMATCH"
    if memory and not seed and row["state_after"]!=before:
        row["integrity_stop"]="MODEL_ONLY_MEMORY_CONTROL_MUTATED_NATIVE_HISTORY"
    entry["attempts"].append(row)
    entry.pop("started_attempt",None)
    eligible=(not retry and row["transport_state"]==VERIFIED and not row["raw_response_present"]
              and row["state_before"]==row["state_after"] and not row.get("integrity_stop")
              and all((out/"wire"/label/f).is_file() for f in ("native_request.json","llama_request.json")))
    if eligible:
        progress["pending_retry"]=cid
    else:
        finalize(progress,cell,entry,row)
    m.dump(out/"progress.json",progress)
    return eligible

def finish(out,block):
    p=read(out/"progress.json");b=read(out/"block.json")
    if p["pending_retry"] or p["next_index"]!=len(b["cells"]):
        raise ValueError("not all block cells finalized")
    m.dump(out/"block-score.json",{"block":block,"consecutive":p["consecutive"],"stop":p["stop"],
                                  "planned":len(b["cells"]),"finalized":p["next_index"]})
    return p

def verify_checkpoint(path,sha_file):
    expected=sha_file.read_text().split()[0]
    if m.hash_bytes(path.read_bytes())!=expected:raise ValueError("ZIP hash mismatch")
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None or len(z.namelist())!=len(set(z.namelist())):raise ValueError("ZIP corruption or duplicate")
        manifest=json.loads(z.read("CHECKPOINT_MANIFEST.json"))
        if set(z.namelist())!=set(manifest)|{"CHECKPOINT_MANIFEST.json"}:raise ValueError("coverage mismatch")
        for key,meta in manifest.items():
            rel=Path(key)
            if rel.is_absolute() or ".." in rel.parts or "\\" in key:raise ValueError("unsafe path")
            raw=z.read(key)
            if len(raw)!=meta["size"] or m.hash_bytes(raw)!=meta["sha256"]:raise ValueError("member hash mismatch")
        return manifest

def restore(path,sha_file,out,receipt):
    # Not an automatic replay: independent run metadata must prove unstarted
    # next cell, or a recorded, eligible no-response retry. Ambiguous cells stay UNKNOWN.
    files=verify_checkpoint(path,sha_file)
    with zipfile.ZipFile(path) as z:
        saved=json.loads(z.read("block.json"));prog=json.loads(z.read("progress.json"))
        if out.exists() or saved["scope_path"]!=str(out.resolve()):raise ValueError("native scope cannot be restored")
        if receipt.get("checkpoint_sha256")!=m.hash_bytes(path.read_bytes()) or receipt.get("next_index")!=prog["next_index"]:
            raise ValueError("recovery receipt binding")
        if any(x.get("started_attempt") for x in prog["cells"].values()):raise ValueError("ambiguous completion, no replay")
        expected="VERIFIED_RETRY_NOT_STARTED" if prog["pending_retry"] else "VERIFIED_CELL_NOT_STARTED"
        if receipt.get("disposition")!=expected:raise ValueError("no independent unstarted-cell disposition")
        out.mkdir(parents=True,exist_ok=False)
        for key in files:
            dest=out/key;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(key))
    if digest_files(out)!={k:v["sha256"] for k,v in files.items()}:raise ValueError("restore mismatch")
    # New execution environment must independently reproduce seal before call.
    return prog

def main():
    p=argparse.ArgumentParser();p.add_argument("phase",choices=("init","seal","attempt","retry","finish","checkpoint"))
    p.add_argument("--out",type=Path,required=True);p.add_argument("--block",required=True)
    p.add_argument("--consecutive",type=int,default=0);p.add_argument("--expected-cohort",default="");p.add_argument("--index",type=int);p.add_argument("--destination",type=Path)
    a=p.parse_args();out=a.out.resolve()
    if a.phase=="init":init(out,a.block,a.consecutive,a.expected_cohort)
    elif a.phase=="seal":seal(out)
    elif a.phase in ("attempt","retry"):
        eligible=run(out,a.block,a.index,retry=a.phase=="retry")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("retry="+str(eligible).lower()+"\n")
    elif a.phase=="checkpoint":
        pilot.checkpoint(out,a.destination.resolve(),a.index)
        verify_checkpoint(a.destination/f"checkpoint-{a.index}.zip",a.destination/f"checkpoint-{a.index}.sha256")
    else:
        progress=finish(out,a.block)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"],"a") as f:
                f.write(f"consecutive={progress['consecutive']}\nstop={str(progress['stop']).lower()}\ncohort={(out/'cohort.sha256').read_text().strip()}\n")
if __name__=="__main__":main()
