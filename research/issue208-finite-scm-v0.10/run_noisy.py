import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6"))
from fixtures_v10 import run
if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
