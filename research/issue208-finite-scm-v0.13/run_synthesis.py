import json
from test_synthesis import joint,portfolio,two_do,revision_case
from experiment_synthesis import compare_observation
if __name__=="__main__":
    rows={}
    for name,fn in (("joint",joint),("portfolio",portfolio),("two_do",two_do),("revision",revision_case)):
        p=fn();r=p["selected"]
        rows[name]={"status":p["status"],"counts":p["counts"],"designs":r["designs"],
                    "worst_tv":r["worst_tv"],"best_single_worst_tv":r["best_single_worst_tv"],
                    "effects":r["effects"]}
    p=joint();rows["falsification"]=compare_observation(p,p["sha256"],(((0,1),),))
    print(json.dumps(rows,indent=2,sort_keys=True))
