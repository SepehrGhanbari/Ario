import json
from test_expansion import run,simple_run,probe,events
from expand_space import validate
if __name__=="__main__":
    p=run();s=simple_run();r=p["record"]
    print(json.dumps({"edit":r["edit"],"search":r["expansion_search"],"family_scores":r["mechanism_search"]["best_training_by_family"],
        "fresh_positive":validate(p,p["sha256"],events(4,"v")),"fresh_negative":validate(p,p["sha256"],events(4,"v",(0,0))),
        "simple":validate(s,s["sha256"],events(4,"v")),
        "probes":[{k:v for k,v in x.items() if k!="counterfactual_design"} for x in probe()["proposals"]]},indent=2,sort_keys=True))
