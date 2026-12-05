import json
from test_revision_v11 import setup,events
from predictive_revision import validate
if __name__=="__main__":
    p=setup()
    r={"search":p["record"]["candidates_examined"],"training_scores":p["record"]["training_scores"],
       "edit":p["record"]["edit"],"frozen_sha256":p["sha256"],
       "fresh_positive":validate(p,p["sha256"],events((1,1,1,1),"v")),
       "fresh_reversal":validate(p,p["sha256"],events((0,0,0,0),"v"))}
    print(json.dumps(r,indent=2,sort_keys=True))
