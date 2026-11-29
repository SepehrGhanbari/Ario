"""Public step and separate post-reveal scoring commands."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.7","0.8"))
from blind_protocol import receipt,digest


def load(path):
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:
                raise ValueError("Duplicate JSON key")
            d[k]=v
        return d
    return json.loads(Path(path).read_text(encoding="utf-8"),object_pairs_hook=unique)


if __name__=="__main__":
    mode,*args=sys.argv[1:]
    if mode=="step" and len(args)==3:
        case,method,transcript=args
        out=receipt(load(case),method,load(transcript))
    elif mode=="commit" and len(args)==1:
        out={"sha256":digest(load(args[0]))}
    elif mode=="score" and len(args)==3:
        from private_scoring import score
        out=score(*(load(p) for p in args))
    elif mode=="aggregate" and len(args)>=1:
        from private_scoring import aggregate
        out=aggregate([load(p) for p in args])
    else:
        raise SystemExit("step CASE METHOD TRANSCRIPT | commit JSON | score CASE KEY RECEIPTS | aggregate SCORE ...")
    print(json.dumps(out,indent=2,sort_keys=True))
