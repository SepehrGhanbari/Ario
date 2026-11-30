import json
from test_concept import concept,target
if __name__=="__main__":
    rows={"concept":concept(),"heldout":target()[1],"counterexample":target(True)[1],"budget":target(budget=1)[1]}
    print(json.dumps(rows,sort_keys=True,indent=2))
