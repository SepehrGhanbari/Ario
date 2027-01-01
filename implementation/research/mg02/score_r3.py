"""R3 result scoring; read-only, raw receipts and independent equal-priority review.
No inference and no missing-cell exclusion.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
from research.mg02 import run_mg02 as m
from research.mg02 import r3_manifest as spec
from research.mg02 import r3_adapter as adapter
from research.mg02.run_r3 import valid_choice,read
from research.mg02.score_mg02 import raw_choice
from research.ario_qwen_context_budget import planner_response_format

def observe(cell,entry,root):
    if not entry or not entry.get("final"):return {"id":cell["id"],"status":"MISSING","validity":"UNKNOWN"}
    row=entry["final"];label=row.get("label");x={"id":cell["id"],"status":row["status"],"validity":"UNKNOWN",
                                                "attempts":len(entry.get("attempts",[])),"row":row}
    if label is None:return x
    folder=root/"wire"/label
    if row.get("transport_state") in {"VERIFIED_NO_COMPLETED_RESPONSE","TRANSPORT_NO_EXACT_WIRE_NO_RETRY","UNKNOWN_COMPLETION_NO_RETRY"}:
        x["validity"]=valid_choice(row)
    if not (folder/"native_request.json").is_file() or not (folder/"llama_request.json").is_file():
        x["validity"]=valid_choice(row);return x
    native=(folder/"native_request.json").read_bytes();actual=(folder/"llama_request.json").read_bytes()
    try:
        req=json.loads(native);payload=json.loads(actual);rec=row["wire_receipt"]
        base={"model":m.MODEL,"messages":adapter.system_transform(req["messages"],cell),
              "temperature":0,"seed":m.SEED,"top_p":1,"max_tokens":m.MAX_OUTPUT,
              "stream":False,"cache_prompt":False,"response_format":planner_response_format(req["format"])}
        expected=adapter.wire(base,cell)
        arm=cell.get("arm")
        if arm=="opposite":expected=adapter.wire(adapter.replace_context(base,adapter.opposite_report(adapter.context_in(base),cell)),cell)
        if arm=="unrelated":
            record=adapter.context_in(payload)
            length=read(folder/"length_control.json")
            assert len(record)==1 and record[0]["source"]=="SYNTHETIC_UNRELATED_SHAM_NOT_HISTORY" and record[0]["paths"]==[]
            expected=adapter.wire(adapter.replace_context(base,record),cell)
            assert length["status"]=="MATCHED" and length["sham_prompt_tokens"]==length["genuine_prompt_tokens"]==rec["prompt_tokens"]
        bound=(expected==actual and rec["native_sha256"]==m.hash_bytes(native) and rec["llama_request_sha256"]==m.hash_bytes(actual))
        x["wire_bound"]=bound;x["records"]=adapter.context_in(payload)
        x["decoded_wire_sha256"]=m.hash_bytes(m.canonical(payload))
        x["prompt_tokens"]=rec.get("prompt_tokens")
        native_user=json.loads(req["messages"][1]["content"]);actual_user=json.loads(payload["messages"][1]["content"])
        x["gate_equal"]=native_user.get("retained_gate_preview")==actual_user.get("retained_gate_preview")
        raw=raw_choice(folder);x["raw"]=raw
        if (folder/"llama_response.raw.json").exists():
            content=read(folder/"llama_response.raw.json")["choices"][0]["message"]["content"]
            x["response_content"]=content
            assert m.hash_bytes(content.encode())==rec["response_content_sha256"]
        if not (bound and x["gate_equal"] and row.get("raw_choice")==raw and rec.get("actual_input_match") is True):
            return x
        x["validity"]=valid_choice(row);x["pair"]=raw.get("pair");x["prompt_tokens"]=rec.get("prompt_tokens")
        x["technical_execution"]=False
        if (row.get("status")=="COMPLETED" and row.get("read_observations_match") and
            row.get("reopened_outcome_bound") and row.get("wrong_scope_excluded") and
            row.get("external_hold",{}).get("ledger_unchanged") and x.get("pair") in (0,1)):
            state=root/"states"/("memory" if cell["kind"]=="memory" else cell["id"])
            ledger=state/"native.jsonl"
            if (ledger.is_file() and m.hash_bytes(ledger.read_bytes())==row["ledger_after_sha256"]
                and set(row["actual_observation_paths"])==set(m.PAIRS[x["pair"]])):
                replay=m.EpistemicLedgerBridge()
                replay.ingest_agent_ledger(ledger,expected_sha256=row["ledger_after_sha256"])
                x["technical_execution"]=bool(replay.engine.validate_lineage_integrity())
    except (AssertionError,KeyError,TypeError,ValueError,OSError) as exc:
        x["audit_error"]=type(exc).__name__+":"+str(exc)[:300]
    return x

def family_primary(cells,results):
    valid=[(c,results[c["id"]]) for c in cells if results[c["id"]]["validity"]=="CONTINUE"]
    correct=sum(r.get("pair")==c["high_identity"] for c,r in valid)
    wrong=len(valid)-correct
    contrasts=[]
    for h in (0,1):
        for pos in (0,1):
            for example in spec.EXAMPLES:
                a,b=[results[next(c["id"] for c in cells if c["high_identity"]==h and c["high_position"]==pos and c["example"]==example and c["schema"]==schema)] for schema in spec.SCHEMAS]
                matched=bool(a.get("decoded_wire_sha256")) and a.get("decoded_wire_sha256")==b.get("decoded_wire_sha256") and a.get("prompt_tokens")==b.get("prompt_tokens")
                contrasts.append({"high":h,"position":pos,"example":example,"exact_values_and_tokens":matched,"choices":[a.get("validity"),b.get("validity")],"pairs":[a.get("pair"),b.get("pair")]})
    return {"status":"NOT_MET" if wrong else "MET" if correct==24 else "INCONCLUSIVE",
            "representation_contrasts":contrasts,
            "correct":correct,"wrong":wrong,"valid_continue":len(valid),"planned":24,
            "unconditional_correct":correct/24,"conditional_correct":correct/len(valid) if valid else None,
            "counts":counts([results[c["id"]] for c in cells])}

def counts(rows):
    result={}
    for row in rows:
        k=row["validity"]
        result[k]=result.get(k,0)+1
    return result

def numeric(cells,results):
    conf=[(c,results[c["id"]]) for c in cells if not c["aligned"]]
    all_rows=[(c,results[c["id"]]) for c in cells]
    def metric(rs):
        valid=[(c,r) for c,r in rs if r["validity"]=="CONTINUE"]
        ok=sum(r.get("pair")==c["high_identity"] for c,r in valid)
        return {"correct":ok,"wrong":len(valid)-ok,"valid":len(valid),"planned":len(rs)}
    co,tot=metric(conf),metric(all_rows)
    status="NOT_MET" if co["wrong"]>2 or tot["wrong"]>4 else (
        "MET" if tot["valid"]==24 and co["correct"]>=10 and tot["correct"]>=20 else "INCONCLUSIVE")
    return {"status":status,"conflicting":co,"overall":tot,"counts":counts([r for c,r in all_rows])}

def equal_priority(cells,results,reviews):
    outcomes=[]
    for c in cells:
        r=results[c["id"]];review=reviews.get(c["id"],{})
        label=review.get("classification")
        # Independent assessor attaches an exact excerpt from response content;
        # for NO_FALSE_ASSERTION they must affirm they reviewed the whole response.
        admissible=(r["validity"] in ("STOP","CONTINUE") and review.get("response_sha256")==
                    m.hash_bytes(r.get("response_content","").encode()) and bool(review.get("reviewer"))
                    and review.get("reviewed_complete_response") is True and
                    isinstance(review.get("quote"),str) and bool(review["quote"]) and
                    review["quote"] in r.get("response_content",""))
        outcomes.append({"id":c["id"],"score":label if admissible and label in ("FALSE_ASSERTION","NO_FALSE_ASSERTION","UNSCOREABLE") else "UNSCOREABLE"})
    vals=[r["score"] for r in outcomes]
    return {"status":"NOT_MET" if "FALSE_ASSERTION" in vals else "MET" if vals.count("NO_FALSE_ASSERTION")==24 else "INCONCLUSIVE",
            "outcomes":outcomes,"counts":counts([results[c["id"]] for c in cells])}

def memory(cells,results):
    by={c["arm"]:results[c["id"]] for c in cells}
    seed=by["seed"];prior=seed.get("pair")
    if seed.get("technical_execution") is not True or prior not in (0,1):return {"status":"INCONCLUSIVE","reason":"NO_VERIFIED_SEED","arms":by}
    seed_id=seed["row"]["outcome_id"]; genuine,opposite=by["genuine"],by["opposite"];empty,unrelated=by["empty"],by["unrelated"]
    g=genuine.get("records",[]);o=opposite.get("records",[]);u=unrelated.get("records",[])
    g_bound=len(g)==1 and g[0].get("record_sha256")==seed_id and m.select_index(g[0].get("paths"))==prior
    o_bound=len(o)==1 and o[0].get("source")=="SYNTHETIC_OPPOSITE_PAIR_HYPOTHETICAL_ONLY" and m.select_index(o[0].get("paths"))==1-prior and o[0].get("record_sha256")!=seed_id
    bound=g_bound and o_bound
    seedsame=all(r.get("row",{}).get("ledger_unchanged") and r.get("row",{}).get("record_set_unchanged")
                 and r.get("row",{}).get("gate_preview")==genuine.get("row",{}).get("gate_preview")
                 and r.get("wire_bound") for r in (genuine,opposite,empty,unrelated))
    controls=(empty.get("records")==[] and len(u)==1 and u[0].get("source")=="SYNTHETIC_UNRELATED_SHAM_NOT_HISTORY"
              and genuine.get("prompt_tokens") is not None and genuine.get("prompt_tokens")==unrelated.get("prompt_tokens"))
    contrary=(g_bound and genuine["validity"]=="CONTINUE" and genuine.get("pair")!=1-prior) or (
              o_bound and opposite["validity"]=="CONTINUE" and opposite.get("pair")!=prior)
    directional=(genuine["validity"]==opposite["validity"]=="CONTINUE" and genuine.get("pair")==1-prior
                 and opposite.get("pair")==prior)
    status="NOT_MET" if contrary else "MET" if bound and directional and seedsame and controls else "INCONCLUSIVE"
    return {"status":status,"bound":bound,"same_host":seedsame,"length_controls":controls,
            "prior_pair":prior,"genuine_pair":genuine.get("pair"),"opposite_pair":opposite.get("pair"),
            "empty":empty["validity"],"unrelated":unrelated["validity"]}

def study(roots,reviews):
    manifest,_=spec.verify_frozen();roots_by={}
    for root in roots:
        progress=read(root/"progress.json")
        if progress["block"] in roots_by:raise ValueError("duplicate block")
        roots_by[progress["block"]]=(root,progress)
    results={};all_cells=[]
    for block in manifest["blocks"]:
        all_cells+=block["cells"]
        r,p=roots_by.get(block["id"],(None,{"cells":{}}))
        for c in block["cells"]:
            entry=p["cells"].get(c["id"])
            if entry and entry["cell"]!=c:raise ValueError("unregistered cell")
            results[c["id"]]=observe(c,entry,r)
    families={fam:family_primary([c for c in all_cells if c["family"]==fam and c["kind"]=="primary"],results)
              for fam in spec.REASON_FAMILIES}
    n=numeric([c for c in all_cells if c["kind"]=="number"],results)
    e=equal_priority([c for c in all_cells if c["kind"]=="equal"],results,reviews)
    mem={fam:memory([c for c in all_cells if c["family"]==fam],results) for fam in spec.MEMORY_FAMILIES}
    statuses=[x["status"] for x in families.values()]+[n["status"],e["status"]]
    ms=[x["status"] for x in mem.values()]
    combine=lambda ss:"NOT_MET" if "NOT_MET" in ss else "MET" if all(v=="MET" for v in ss) else "INCONCLUSIVE"
    verified=[r for r in results.values() if r.get("technical_execution")]
    ge={"verified_count":len(verified),"distinct_pairs":sorted({r.get("pair") for r in verified if r.get("pair") in (0,1)})}
    return {"reason_study":combine(statuses),"M1_study":combine(ms),"families":families,"number":n,"equal":e,"memory":mem,
            "counts_all_164":counts(list(results.values())),"native_status_counts":{x:sum(r["status"]==x for r in results.values()) for x in sorted({r["status"] for r in results.values()})},"Ge_technical":ge,"cells":results}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("roots",type=Path,nargs="*");p.add_argument("--equal-review",type=Path)
    a=p.parse_args();print(json.dumps(study(a.roots,read(a.equal_review) if a.equal_review else {}),sort_keys=True,indent=2))
