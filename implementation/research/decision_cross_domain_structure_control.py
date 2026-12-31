"""Exploratory representation control, deliberately outside the primary scores."""
import argparse,json,tempfile
from pathlib import Path
import decision_cross_domain_transfer_probe as t
b=t.b

def run(path,port):
    primary=json.loads(path.read_text())
    assert primary["scope"]=="SHADOW_ONLY" and primary["workflows_executed"]==0
    rows=[]
    with tempfile.TemporaryDirectory(prefix="ario-cross-domain-structure-") as d:
       base=Path(d);root=base/"workspace";root.mkdir()
       exp=b.Experience(base/"history",root,base/"unexecuted.jsonl",t.SYS)
       try:
           for x in primary["cases"][:2]:
               target=x["arms"]["empty"]["prompt_tokens"]
               facts=json.dumps(x["controlled_fields"],separators=(",",":"))
               story=x["story"]+" Additional machine-readable description of the same problem (not a recommended action): "+facts
               base_count=t.r.tokenize(port,t.turns(story,["",""],""))
               for count in range(max(0,target-base_count-5),max(0,target-base_count)+7):
                   turns=t.turns(story,["",""]," x"*count)
                   if t.r.tokenize(port,turns)==target:break
               else:
                   rows.append({"case":x["case"],"status":"NOT_MATCHED","target":target});continue
               y=t.ask(turns,x["seed"],port)
               assert y["prompt_tokens"]==target
               outcome={"case":x["case"],"target":x["oracle"]["decision"],"response":y,
                        "same_budget_as_primary":True,"exploratory_post_primary":True}
               pin=exp.choice_only({"representation_control":outcome},"SHADOW_ONLY")
               rows.append({**outcome,"native_choice_record":pin})
           assert not exp.ledger.exists()
       finally:exp.close()
       exp=b.Experience(base/"history",root,base/"unexecuted.jsonl",t.SYS)
       try:
           assert {z["sha256"] for z in exp.rows}=={r["native_choice_record"] for r in rows if "native_choice_record" in r}
           assert not exp.ledger.exists()
       finally:exp.close()
    return {"scope":"SHADOW_ONLY","authority":"NONE","actions_executed":0,"rows":rows}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("receipt",type=Path);p.add_argument("--port",type=int,default=17882)
    a=p.parse_args();print(json.dumps(run(a.receipt,a.port),indent=2))
