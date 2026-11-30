"""Reproduce v0.5 synthetic metrics; no experiment execution."""
import sys
import json
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3"))
from design_fixtures import run

def encode(x):
    if isinstance(x,Fraction):
        return str(x)
    if isinstance(x,dict):
        return {k:encode(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):
        return [encode(v) for v in x]
    return x

if __name__=="__main__":
    print(json.dumps(encode(run()),indent=2,sort_keys=True))
