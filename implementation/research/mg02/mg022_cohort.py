"""Research-only cohort orchestration, no executable inference entry point.

A separately approved future runner must provide transport and a verified
off-runner publication callback. The readiness workflow never imports this
module except for synthetic tests. No recovery may retransmit a started cell.
"""
from pathlib import Path
import os
from research.mg02 import mg022_live_gate as gate, mg022_native_preflight as a
from research.mg02 import mg022_future_cell as f, mg022_v02 as spec, run_mg02 as m

# The readiness commit has no approved execution authorization. A future
# founder-authorized commit must supply a separate, exact cohort authorization.
AUTHORIZATION = None

def entries(out,cid):
    paths = [out/"markers"/(cid+".json")]
    for root in (out/"wire"/cid,out/"results"/cid,out/"states"/cid,out/"inputs"/cid):
        if root.exists():
            paths.extend(sorted(p for p in root.rglob("*") if p.is_file()))
    result={}
    for path in paths:
        gate.require(path.is_file() and not path.is_symlink(), "missing/unsafe cell evidence")
        # Persist every host artifact (including native ledger and Experience)
        # before handing the checkpoint to the external publisher.
        with path.open("rb") as fp: os.fsync(fp.fileno())
        d=os.open(path.parent,os.O_RDONLY)
        try: os.fsync(d)
        finally: os.close(d)
        result[path.relative_to(out).as_posix()]=gate.sha(path.read_bytes())
    return result

class Cohort:
    """One outstanding attempt and one durable external receipt at a time.

    Scope is a new isolated root. Verified prior cells are skipped, not
    rerun. A partially attempted or unacknowledged cell stops until its
    evidence can be reconciled without retransmission.
    """
    def __init__(self,out,manifest,rows,data,authorization,live_receipt,transport,publish,verify_publication,
                 *,probe=gate.measure):
        self.out=Path(out);self.manifest=manifest;self.rows=rows;self.data=data
        self.transport=transport;self.publish=publish;self.verify_publication=verify_publication;self.probe=probe
        gate.require(AUTHORIZATION is not None and authorization==AUTHORIZATION, "cohort inference not authorized")
        gate.require(manifest["execution_authorized"] is False and gate.sha((spec.js(manifest)+"\n").encode())==gate.FROZEN_SHA, "frozen manifest altered")
        gate.require(len(rows)==len(manifest["cells"])==240,"incomplete frozen cohort")
        for r, cell in zip(rows,manifest["cells"]):
            gate.require(all(r.get(k)==cell[k] for k in ("id","arm","factors","baseline")) and
                         gate.sha(spec.js(r["fixture"],True).encode())==cell["fixture_sha256"] and
                         gate.sha(spec.js(r["wire"]).encode())==cell["request_template_sha256"],"fixture identity drift")
        gate.require(live_receipt["status"]==gate.BLOCKED and live_receipt["manifest_sha256"]==gate.FROZEN_SHA
                     and live_receipt["inference_calls"]==0 and live_receipt["matched"]==len(rows)==len(manifest["cells"]),
                     "live readiness receipt mismatch")
        gate.require([r["id"] for r in live_receipt["receipts"]]==[r["id"] for r in rows]==[c["id"] for c in manifest["cells"]], "cohort order")
        for r,c in zip(live_receipt["receipts"],manifest["cells"]):
            gate.require(all(c["token_receipt"][k]==v for k,v in r.items()) and
                         set(r)==set(c["token_receipt"])-{"measurement"}, "live receipt drift")
        binding={"manifest_sha256":gate.FROZEN_SHA,"authorization":authorization,"readiness_sha256":gate.sha(spec.js(live_receipt).encode())}
        if not self.out.exists():
            a.init(self.out);(self.out/"published").mkdir()
            a.dump(self.out/"cohort.json",binding)
        else:
            gate.require(gate.read(self.out/"cohort.json")==binding,"changed cohort identity")
        self.live_receipt=live_receipt

    def next_index(self):
        gate.require(not (self.out/"blocked.json").exists(), "ambiguous blocked cell; never replay")
        gap=False; n=0
        for row in self.rows:
            cid=row["id"]
            receipt=self.out/"published"/(cid+".json")
            paths=[self.out/"markers"/(cid+".json")]+[self.out/d/cid for d in ("wire","results","states","inputs")]
            if receipt.exists():
                gate.require(not gap, "non-prefix publication")
                old=gate.read(receipt)
                gate.require(old["id"]==cid and old["files"]==entries(self.out,cid), "published evidence changed")
                gate.require(self.verify_publication(old["publication"],old["digest"]), "external publication not verified")
                gate.require(old["digest"]==gate.sha(spec.js(old["files"],True).encode()), "checkpoint digest drift")
                n+=1
            else:
                gap=True
                gate.require(not any(p.exists() for p in paths), "ambiguous started/unpublished cell; never replay")
        return n

    def advance(self):
        # Exclusive lock also prevents competing processes sharing the same
        # checkpoint root. A stale lock signals ambiguous interruption.
        lock=self.out/"advance.lock"
        a.persist(lock,b"active\n")
        started=None
        try:
            index=self.next_index()
            if index==len(self.rows):return None
            row=self.rows[index];cell=self.manifest["cells"][index];cid=row["id"]
            native,wire=gate.wires(self.data,cid)
            gate.require(gate.sha(native)==cell["native_request_sha256"] and gate.sha(wire)==cell["model_request_sha256"], "frozen dispatch drift")
            receipt=self.probe(cell,wire)
            gate.require(receipt==self.live_receipt["receipts"][index],"per-cell live token receipt drift")
            bridge=a.CaptureBridge(self.out)
            started=cid
            try:
                result=a.run_cell(self.out,bridge,row,provider=f.provider("READY_APPROVED_FOR_THIS_CELL",receipt,native,wire,self.transport))
            finally:bridge.close()
            w=self.out/"wire"/cid
            raw_path=w/"llama_response.raw.json"
            # Missing raw/usage or a mismatch is a fail-closed ambiguous cell.
            # Retain markers, raw bytes and native result; do not silently
            # reclassify into an unstarted cell or reissue the transport.
            gate.require(raw_path.is_file(),"raw response missing; completion unknown")
            raw=raw_path.read_bytes()
            gate.require(spec.strict(raw.decode()).get("usage",{}).get("prompt_tokens")==receipt["prompt_tokens"],"actual prompt count unknown/mismatch")
            if result.get("execution_started"):
                gate.require(result["read_observations_match"] and result["provenance"]["valid"]=="LOCAL_BYTES_AND_NATIVE_REPLAY" and
                             result.get("decision_id") and result.get("outcome_id") and result["reopened_outcome_bound"] and
                             result["wrong_scope_excluded"], "native execution provenance failed")
            else:
                gate.require(result["ledger_unchanged"], "nonexecution changed ledger")
            files=entries(self.out,cid)
            digest=gate.sha(spec.js(files,True).encode())
            publication=self.publish(self.out,cid,files,digest)
            gate.require(self.verify_publication(publication,digest),"external checkpoint not confirmed")
            a.dump(self.out/"published"/(cid+".json"),{"id":cid,"files":files,"digest":digest,"publication":publication})
            return result
        except Exception as exc:
            # Preserve a failed attempt separately. This does not authorize the
            # next cell, even if publication succeeds. Runner loss before this
            # callback cannot be repaired by retransmitting: the started marker
            # or external run record remains an unresolved interruption.
            if started is not None and (self.out/"markers"/(started+".json")).exists():
                try:
                    files=entries(self.out,started);digest=gate.sha(spec.js(files,True).encode())
                    a.dump(self.out/"blocked.json",{"id":started,"error":type(exc).__name__+": "+str(exc),"files":files,"digest":digest})
                except Exception:
                    pass
            raise
        finally:
            lock.unlink()
