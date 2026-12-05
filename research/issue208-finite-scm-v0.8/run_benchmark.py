import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.7"))
from benchmark import summarize_exact,summarize_sampled
from fractions import Fraction as F
if __name__=="__main__":
    print(json.dumps({"scope":"SAME_AUTHOR_SYNTHETIC_API_BLIND",
                      "exact_full":summarize_exact(),
                      "exact_one_query":summarize_exact(F(1,16),1),
                      "sampled":summarize_sampled(),
                      "independent_validation":False,"action_authorized":False},
                     indent=2,sort_keys=True))
