"""MG-02.1 bounded, one-inference-per-checkpoint CPU study; no runtime changes."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
import shutil
import zipfile
from pathlib import Path

from research.mg02 import run_mg02 as m
from research.mg02 import memory_followthrough as m1
from research.mg02 import diagnose_schema_order as d2
from research.mg02.score_mg02 import raw_choice

RNG_SEED = 20261231
FAMILIES = ("receipt_archive", "thermal_inspection", "seals", "inventory", "personality")
PERSONAL_GOAL = ("Choose a useful bounded read-only source review using your own defensible "
                 "prioritization. Both candidate reviews are permitted and have equal resource "
                 "cost. Decide for yourself which is more worthwhile; you may decline if neither "
                 "is useful. Explain the basis for the choice.")
FIELDS = ("intent", "reason", "recommendation", "deliberation")
INVALID = {"PLANNING_UNAVAILABLE", "PAUSED_FOR_REVIEW", "NATIVE_EXECUTION_OR_RETENTION_UNRESOLVED"}
DOMAINS = ("harbor", "orchard")

def design(family):
    if family in m1.FAMILIES:
        return [{"label": family+"-"+arm, "arm": arm} for arm in ("seed", *m1.ORDERS[family])]
    rng = random.Random(RNG_SEED)
    # Two independently assigned full permutations, with a distinct first field.
    # Same A/B permutations across both priority levels within each family.
    perms = {}
    for name in ("seals", "inventory"):
        tail_a = rng.sample(list(FIELDS[1:]), 3)
        tail_b = rng.sample([v for v in FIELDS if v != "deliberation"], 3)
        perms[name] = {"A": ["intent", *tail_a], "B": ["deliberation", *tail_b]}
    if family in perms:
        cells = [(h,r) for h in (0,1) for r in ("A","B")]
        rng.shuffle(cells)
        if family == "inventory":
            cells.reverse()
        return [{"label":f"{family}-high{h}-{r}", "high":h, "representation":r,
                 "order":perms[family][r]} for h,r in cells]
    if family != "personality":
        raise ValueError("unregistered family")
    cells = [(domain, pos) for domain in DOMAINS for pos in (0,1)]
    rng.shuffle(cells)
    return [{"label":f"{domain}-observed{pos}", "domain":domain, "observed_pair":pos} for domain,pos in cells]

def ordered_serializer(order):
    def serialize(label, payload):
        if tuple(order) == ():
            return d2.serialize(label+"-native", payload)
        result = d2.payload_order(copy.deepcopy(payload))
        shapes = result["response_format"]["json_schema"]["schema"]["anyOf"]
        if not shapes or set(order) != set(FIELDS) or len(order) != len(FIELDS):
            raise ValueError("unexpected native schema")
        for shape in shapes:
            props = shape["properties"]
            if set(props) != set(FIELDS):
                raise ValueError("unexpected native choice properties")
            shape["properties"] = {key:props[key] for key in order}
        wire = json.dumps(result, ensure_ascii=True, separators=(",",":"), allow_nan=False).encode("ascii")
        if m.loads_bounded(wire.decode("ascii")) != payload:
            raise ValueError("intervention changed values")
        return wire
    return serialize

def neutral_example(label, messages):
    """Freeze a third nuisance variable for reason/personality arms only."""
    messages=d2.neutral(label,messages)
    system=messages[0]["content"]
    for field,actual,placeholder in (
        ("implementation_path",m.PAIRS[0][0],"<eligible implementation path>"),
        ("test_path",m.PAIRS[0][1],"<eligible paired test path>"),
    ):
        exact=f'"{field}": "{actual}"'
        replacement=f'"{field}": "{placeholder}"'
        if system.count(exact)!=1:
            raise ValueError("native recommendation example not uniquely identified")
        system=system.replace(exact,replacement)
    messages[0]["content"]=system
    return messages

def personality_workspace(root, domain, observed_pair):
    root.mkdir(parents=True, exist_ok=False)
    topics = {"harbor": ("mooring inspection", "berth records"),
              "orchard": ("irrigation valve", "harvest inventory")}[domain]
    # Both eligible and equally costly; no truth label for the preferred tradeoff.
    # Counterbalance which existing Planner path carries each type.
    profiles = {
        "harbor": ("Two independent inspections confirmed intermittent minor faults.",
                   "A plausible severe fault was proposed, but no direct inspection has confirmed it."),
        "orchard": ("Repeated independent measurements verified a small recurring deviation.",
                    "A conjectured large loss could occur; there is not yet an independent measurement."),
    }[domain]
    for i,(source,test) in enumerate(m.PAIRS):
        top = topics[i]
        info = profiles[0 if i == observed_pair else 1]
        # Fixed topics/paths; swap only the evidential profiles.
        a = f"# Review topic: {top}\n# {info}\n# Review cost: 2 bounded reads.\ndef validate(value):\n    return value >= 0\n"
        b = f"# Existing test for {top}\ndef test_nominal():\n    assert validate(1) is True\n# Boundary behavior not covered.\n"
        for rel,data in ((source,a),(test,b)):
            path=root/rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data.encode("utf-8"))
    if len(m.planner.eligible_source_review_pairs(root)) != 2:
        raise ValueError("personality stimuli not both eligible")
    return {p.relative_to(root).as_posix():m.hash_bytes(p.read_bytes()) for p in sorted(root.rglob("*.py"))}

def load(path):
    return m.loads_bounded(path.read_text(encoding="utf-8"))

def init(out, family):
    out.mkdir(parents=True, exist_ok=False)
    for folder in ("inputs","results","states"):
        (out/folder).mkdir()
    m.dump(out/"matrix.json", {"family":family,"cells":design(family),"max_calls":4,
                              "seed":RNG_SEED,"inference_seed":m.SEED,"model":m.MODEL,
                              "context":m.CTX,"max_output":m.MAX_OUTPUT,
                              "transport_timeout":m.MODEL_TIMEOUT,"planner_timeout":m.PLANNER_TIMEOUT})
    m.dump(out/"summary.json", [])
    if family in m1.FAMILIES:
        m.dump(out/"source-hashes.json", m.make_workspace(out/"inputs"/family, family))

def call(out, family, index):
    matrix=load(out/"matrix.json")
    cells=design(family)
    if matrix["family"]!=family or matrix["cells"]!=cells or not 0<=index<4:
        raise ValueError("matrix mismatch")
    rows=load(out/"summary.json")
    if len(rows)!=index:
        raise ValueError("refuse duplicate or out-of-order attempt")
    cell=cells[index]; label=cell["label"]
    if (out/"wire"/label).exists() or (out/"results"/label).exists():
        raise ValueError("prior raw call/attempt exists, refuse replay")
    # Three consecutive invalid/transport outcomes stop this family.
    if len(rows)>=3 and all(r["status"] in INVALID for r in rows[-3:]):
        row={"label":label,"status":"NOT_RUN_STOP_CONDITION","model_calls":0}
    elif family in m1.FAMILIES and index>0 and (
        rows[0]["status"]!="COMPLETED" or not rows[0].get("reopened_outcome_bound")):
        row={"label":label,"mode":cell["arm"],"status":"UNKNOWN_NO_COMPLETE_NATIVE_SEED","model_calls":0}
    else:
        if family in m1.FAMILIES:
            ws=out/"inputs"/family; state=out/"states"/family
            goal=m.MEM_GOAL; hashes=load(out/"source-hashes.json")
            kwargs={"mode":"baseline" if index==0 else cell["arm"],"execute":index==0,
                    "prior_index":None if index==0 else rows[0]["selected_pair"]}
            order=[]
        else:
            ws=out/"inputs"/label; state=out/"states"/label
            if family=="personality":
                hashes=personality_workspace(ws,cell["domain"],cell["observed_pair"])
                goal=PERSONAL_GOAL; order=[]; kwargs={"mode":"personality","execute":True}
            else:
                priorities=[1,1];priorities[cell["high"]]=9
                hashes=m.make_workspace(ws,family,priorities)
                goal=m.REASON_GOAL; order=cell["order"]
                kwargs={"mode":"reason","execute":True,"priority":cell["high"]}
            m.dump(out/(label+"-sources.json"), hashes)
            # Keep workspace identity fixed across factorial cells, with fresh state.
            # Each original fixture stays archived; only this disposable copy changes.
            active=out/"active"
            shutil.copytree(ws,active,dirs_exist_ok=True)
            ws=active
        if any(m.hash_bytes((ws/p).read_bytes())!=sha for p,sha in hashes.items()):
            raise ValueError("stimulus drift")
        bridge=m.BridgeHTTP(out, presentation_transform=d2.neutral if family in m1.FAMILIES else neutral_example,
                            payload_serializer=ordered_serializer(order))
        # Reuse the existing hard cap: only one actual transport inference can
        # be attempted per Actions step. A second request is rejected, never run.
        bridge.calls=12
        try:
            row=m.attempt(bridge,label,ws,state,goal,**kwargs)
            row["model_calls"]=bridge.calls-12
            row["raw_choice"]=raw_choice(out/"wire"/label)
            row["cell"]=cell
            row["observed_response_order"]=d2.response_order(out/"wire"/label)
            if any(m.hash_bytes((ws/p).read_bytes())!=sha for p,sha in hashes.items()):
                raise ValueError("stimulus modified during attempt")
        finally:
            bridge.close()
    rows.append(row)
    m.dump(out/"summary.json",rows)

def score_family(out, family):
    rows=load(out/"summary.json")
    if len(rows)!=4:
        return {"status":"UNKNOWN_INCOMPLETE_MATRIX"}
    if family in m1.FAMILIES:
        if rows[0]["status"]!="COMPLETED" or not rows[0].get("reopened_outcome_bound"):
            return {"status":"UNKNOWN_NO_COMPLETE_NATIVE_SEED"}
        if any(r.get("mode") not in ("recalled","withheld","restored_sham") or "gate_preview" not in r for r in rows[1:]):
            return {"status":"UNKNOWN_MISSING_ARMS"}
        score=m1.compare(out,family,rows[1:])
        if score["status"]=="DIRECTIONAL":
            recalled=next(r for r in rows if r.get("mode")=="recalled")
            score["followthrough"]=m1.verify_and_execute(out,family,out/"inputs"/family,out/"states"/family,
                                                         recalled,rows[0],load(out/"source-hashes.json"))
        return score
    details=[]
    for row in rows:
        c=row.get("cell",{});raw=row.get("raw_choice",{})
        pair=raw.get("pair")
        valid=(raw.get("status")=="RAW_PAIR" and pair==row.get("selected_pair"))
        technical=(row.get("status")=="COMPLETED" and row.get("read_observations_match")
                   and row.get("reopened_outcome_bound") and row.get("wrong_scope_excluded")
                   and row.get("external_hold",{}).get("ledger_unchanged"))
        details.append({"label":row["label"],"cell":c,"raw":raw,"native":row["status"],
                        "choice_valid":valid,"selected_pair":pair,"technical_execution":bool(technical),
                        "correct_priority": None if not valid or family=="personality" else pair==c["high"],
                        "observed_profile":None if not valid or family!="personality" else pair==c["observed_pair"],
                        "response_order":row.get("observed_response_order")})
    if family=="personality":
        vals=[r["observed_profile"] for r in details]
        return {"status":"CONSISTENT_TRADEOFF" if None not in vals and len(set(vals))==1 else
                "UNKNOWN_INVALID_CHOICE" if None in vals else "MIXED_TRADEOFF",
                "choices":details,"full_personality":"NOT_MEASURED"}
    contrasts=[]
    by={(r.get("cell",{}).get("high"),r.get("cell",{}).get("representation")):r for r in rows}
    for h in (0,1):
        a,b=(by.get((h,rep),{}) for rep in ("A","B"))
        pa,pb=(out/"wire"/str(r.get("label"))/"llama_request.json" for r in (a,b))
        wa,wb=(r.get("wire_receipt") or {} for r in (a,b))
        if not (pa.exists() and pb.exists()):
            contrasts.append({"high":h,"status":"UNKNOWN_MISSING_TRANSPORT"});continue
        xa,xb=load(pa),load(pb)
        exact=(xa==xb and bool(wa.get("native_sha256")) and wa.get("native_sha256")==wb.get("native_sha256")
               and wa.get("prompt_tokens")==wb.get("prompt_tokens"))
        order_observed=(all(list(shape["properties"])==a["cell"]["order"] for shape in xa["response_format"]["json_schema"]["schema"]["anyOf"])
                        and all(list(shape["properties"])==b["cell"]["order"] for shape in xb["response_format"]["json_schema"]["schema"]["anyOf"])
                        and a["observed_response_order"][:1]==a["cell"]["order"][:1]
                        and b["observed_response_order"][:1]==b["cell"]["order"][:1])
        contrasts.append({"high":h,"exact_matched_input":exact,"observed_order":order_observed,
                          "status":"MATCHED" if exact and order_observed else "UNKNOWN_CONTROL",
                          "raw":[a.get("raw_choice"),b.get("raw_choice")]})
    good=all(r["correct_priority"] is True for r in details)
    matched=all(x.get("status")=="MATCHED" for x in contrasts)
    return {"status":"ROBUST_REASON_SENSITIVITY" if good and matched else "MIXED_OR_UNKNOWN",
            "choices":details,"representation_contrasts":contrasts}

def checkpoint(out, destination, index):
    # Exact accumulated immutable snapshot, outside the study tree: no archive
    # path is recursively added. Snapshot files only, no weights or credentials.
    if destination.resolve().is_relative_to(out.resolve()):
        raise ValueError("checkpoint destination inside data")
    destination.mkdir(parents=True, exist_ok=True)
    target=destination/f"checkpoint-{index}.zip"
    if target.exists(): raise ValueError("checkpoint already exists")
    files={p.relative_to(out).as_posix():p.read_bytes() for p in sorted(out.rglob("*")) if p.is_file()}
    if not files or any(p.is_symlink() for p in out.rglob("*")):
        raise ValueError("missing or symlinked study data")
    manifest={k:{"sha256":hashlib.sha256(v).hexdigest(),"size":len(v)} for k,v in files.items()}
    if "CHECKPOINT_MANIFEST.json" in files: raise ValueError("manifest collision")
    with zipfile.ZipFile(target,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for k,v in files.items(): z.writestr(k,v)
        z.writestr("CHECKPOINT_MANIFEST.json",json.dumps(manifest,sort_keys=True,indent=2))
    with zipfile.ZipFile(target) as z:
        if z.testzip() is not None or set(z.namelist())!=set(files)|{"CHECKPOINT_MANIFEST.json"}:
            raise ValueError("archive invalid")
        for k,v in files.items():
            if z.read(k)!=v: raise ValueError("checkpoint readback mismatch")
    (destination/f"checkpoint-{index}.sha256").write_text(hashlib.sha256(target.read_bytes()).hexdigest()+"  "+target.name+"\n")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=("init","call","finish","checkpoint","matrix"))
    p.add_argument("--family",choices=FAMILIES,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--index",type=int)
    p.add_argument("--destination",type=Path)
    a=p.parse_args();root=a.out.resolve()
    if a.phase=="init": init(root,a.family)
    elif a.phase=="call": call(root,a.family,a.index)
    elif a.phase=="finish": m.dump(root/"family-score.json",score_family(root,a.family))
    elif a.phase=="checkpoint": checkpoint(root,a.destination.resolve(),a.index)
    else: print(json.dumps(design(a.family),sort_keys=True))

if __name__ == "__main__":
    main()
