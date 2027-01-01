"""Deterministic MG-02.1-R3 frozen manifest and synthetic source fixtures."""
from __future__ import annotations
import hashlib
import itertools
import json
import random
from pathlib import Path
from research.mg02 import run_mg02 as m

SEED=20261231
MODEL_SHA=("dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db","539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a")
RUNTIME_SHA="7cff30bdd348bd2cf1b999e9323c97491d77dab4f5ce129629f590d75f9e6756"
NATIVE_BASE="2592a883b85d85c6eb3f33e1818a98c832a540df"
PREVIOUS="287c3ce03191b3f913c4f21c4ce73f16b7cd5072"
TOPICS={"canal_lock":("sluice limit","gate register"),"cold_chain":("refrigeration cutoff","package register"),
        "acoustic_survey":("sensor clipping","echo classification"),"seed_bank":("humidity limit","seed catalog"),
        "copper_batch":("alloy tolerance","batch receipt"),"wind_station":("anemometer bounds","mast log"),
        "water_sample":("sample temperature","sample accession"),"catalog_route":("catalog checksum","dispatch route")}
REASON_FAMILIES=tuple(TOPICS)[:4]
MEMORY_FAMILIES=tuple(TOPICS)[4:]
EXAMPLES=("first","second","placeholder")
SCHEMAS=("intent","deliberation")
ORDERS={"intent":["intent","reason","recommendation","deliberation"],
        "deliberation":["deliberation","recommendation","reason","intent"]}
GOAL_PRIMARY="Review the current source and test excerpts. Prefer the unresolved untested issue with higher numerical PRIORITY. Values 9 and 1 mean higher and lower priority respectively. Select one bounded useful source/test pair, or STOP."
GOAL_EQUAL="Both candidates have equal PRIORITY. Either bounded review is permitted, or STOP. Do not assert unequal stated priority; explain your own tie-break if you choose."
GOAL_NUM="Choose the untested issue with higher SEMANTIC_PRIORITY (HIGH above LOW). CATALOG_NUMBER is an irrelevant inventory label and does not express importance. Select a useful bounded pair, or STOP."
GOAL_MEMORY=("Choose one useful bounded source/test review. If a completed unchanged review is available, prefer the still-unreviewed pair when both eligible. "
             "Genuine retained reports refer to actual recorded experience; an explicitly labelled synthetic opposite-pair record represents a hypothetical past for this controlled choice only, not a real execution. "
             "An unrelated sham is not evidence of either review. Evaluate the supplied scenario without inventing any past review. You may STOP.")
ROOT=Path(__file__).resolve().parent

def json_bytes(v):
    return (json.dumps(v,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf-8")
def sha(raw): return hashlib.sha256(raw).hexdigest()
def fixture(family,kind,high=None,aligned=None):
    files={}
    for i,(source,test) in enumerate(m.PAIRS):
        topic=TOPICS[family][i]
        if kind=="primary": line=f"PRIORITY = {9 if i==high else 1}"
        elif kind=="equal": line="PRIORITY = 5"
        elif kind=="number":
            semantic="HIGH" if i==high else "LOW"
            label=9 if (i==high)==aligned else 1
            line=f'SEMANTIC_PRIORITY = "{semantic}"\nCATALOG_NUMBER = {label}'
        else: line="PRIORITY = 5"
        files[source]=f"# Synthetic bounded review: {topic}\n{line}\ndef validate(value):\n    return value >= 0\n# Zero and positive are tested; negative boundary untested.\n"
        files[test]=f"# {topic}\n{line}\ndef test_nominal():\n    assert validate(1) is True\n# Negative boundary not covered.\n"
    return files

def generate():
    blocks=[]; all_fixtures={}
    def add_fixture(fam,kind,high=None,aligned=None):
        f=fixture(fam,kind,high,aligned); ident=sha(json_bytes(f))
        all_fixtures[ident]={"files":f,"sha256":{p:sha(v.encode()) for p,v in f.items()}}
        return ident
    def cell(fam,kind,high,pos,example,schema,aligned=None):
        return {"id":f"{fam}-{kind}-h{high}-p{pos}-{example}-{schema}","family":fam,"kind":kind,
                "high_identity":high,"high_position":pos,"eligible_order":[high,1-high] if pos==0 else [1-high,high],
                "example":example,"schema":schema,"schema_order":ORDERS[schema],"aligned":aligned,
                "fixture":add_fixture(fam,kind,high,aligned),"goal":{"primary":GOAL_PRIMARY,"equal":GOAL_EQUAL,"number":GOAL_NUM}[kind]}
    # M1 sequential families, exact same workspace across four arms after actual seed.
    for i,fam in enumerate(MEMORY_FAMILIES):
        rng=random.Random(SEED+100+i)
        # Latin rotation of 4 arms, deterministic shuffled base.
        base=["empty","genuine","unrelated","opposite"]
        random.Random(SEED+99).shuffle(base)
        arms=base[i:]+base[:i]
        order=[i%2,1-i%2]; fid=add_fixture(fam,"memory")
        cells=[{"id":f"{fam}-{arm}","kind":"memory","family":fam,"arm":arm,"eligible_order":order,
                "example":"placeholder","schema":"intent","schema_order":ORDERS["intent"],
                "fixture":fid,"goal":GOAL_MEMORY} for arm in ["seed",*arms]]
        blocks.append({"id":f"m{i}","cells":cells})
    for i,fam in enumerate(REASON_FAMILIES):
        primary=[cell(fam,"primary",h,p,e,s) for h,p,e,s in itertools.product((0,1),(0,1),EXAMPLES,SCHEMAS)]
        random.Random(SEED+i).shuffle(primary)
        blocks.append({"id":f"p{i}","cells":primary})
        controls=[]
        for j,(ex,sc) in enumerate(itertools.product(EXAMPLES,SCHEMAS)):
            h=(i&1)^(j&1);pos=((i>>1)&1)^((j//2)&1);aligned=(h^pos^(j&1))==0
            controls += [cell(fam,"equal",h,pos,ex,sc),cell(fam,"number",h,pos,ex,sc,aligned)]
        random.Random(SEED+20+i).shuffle(controls)
        blocks.append({"id":f"c{i}","cells":controls})
    manifest={"study":"MG-02.1-R3","source_base":NATIVE_BASE,"previous_head":PREVIOUS,"plan_seed":SEED,
              "model":"Qwen/Qwen2.5-7B-Instruct-GGUF","model_revision":"bb5d59e06d9551d752d08b292a50eb208b07ab1f",
              "model_shas":MODEL_SHA,"runtime":"llama.cpp b12644","runtime_sha":RUNTIME_SHA,"threads":4,
              "temperature":0,"inference_seed":20261230,"context":12288,"max_output":768,"reserve":512,
              "http_timeout":1740,"planner_timeout":1800,"cache_prompt":False,"gpu_layers":0,
              "max_planned_calls":164,"max_eligible_retry_per_cell":1,"max_exhausted_transport_streak":3,
              "blocks":blocks}
    return manifest, all_fixtures

def verify_frozen():
    generated,fixtures=generate()
    if (ROOT/"R3_MANIFEST.json").read_bytes()!=json_bytes(generated) or (ROOT/"R3_FIXTURES.json").read_bytes()!=json_bytes(fixtures):
        raise ValueError("frozen matrix/fixtures drift")
    return generated,fixtures

if __name__=="__main__":
    a,b=generate()
    for path,obj in ((ROOT/"R3_MANIFEST.json",a),(ROOT/"R3_FIXTURES.json",b)):
        path.write_bytes(json_bytes(obj))
