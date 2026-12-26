"""Pinned finite-SCM witness ambiguity study; not part of the Planner runtime.

Provide the exact causal_scm.py from #460 at the head documented in the
working-memory API. Never download or import an unpinned replacement.
"""
import hashlib
import importlib.util
from pathlib import Path

def main():
    spec = importlib.util.find_spec("causal_scm")
    if spec is None or not spec.origin:
        raise SystemExit("provide the pinned causal_scm.py on PYTHONPATH")
    raw = Path(spec.origin).read_bytes()
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if blob != "d52cc43912e743ee3505bdacaeca488c91d78703":
        raise SystemExit("SCM source blob mismatch")
    from fractions import Fraction as F
    from itertools import product
    from causal_scm import FiniteSCM, StructuralEquation as E

    bits=(0,1)
    prior={0:F(3,4),1:F(1,4)}
    reporters=FiniteSCM(
     model_id="SEPARATE_ERRORS_GIVEN_PHENOMENON",
     endogenous_domains={x:bits for x in ("T","A","B")},
     exogenous_domains={x:bits for x in ("ET","EA","EB")},
     exogenous_distribution={(t,a,b):F(1,2)*prior[a]*prior[b] for t,a,b in product(bits,repeat=3)},
     equations={
      "T":E("T",("ET",),{(t,):t for t in bits}),
      "A":E("A",("T","EA"),{(t,e):t^e for t,e in product(bits,repeat=2)}),
      "B":E("B",("T","EB"),{(t,e):t^e for t,e in product(bits,repeat=2)}),
     })
    obs=reporters.distribution(("A","B"))
    shared=FiniteSCM(
     model_id="SHARED_UPSTREAM_SIGNAL",
     endogenous_domains={x:bits for x in ("T","A","B")},
     exogenous_domains={"ET":bits,"U":tuple(product(bits,repeat=2))},
     exogenous_distribution={(t,ab):F(1,2)*p for t in bits for ab,p in obs.items()},
     equations={
      "T":E("T",("ET",),{(t,):t for t in bits}),
      "A":E("A",("U",),{(ab,):ab[0] for ab in obs}),
      "B":E("B",("U",),{(ab,):ab[1] for ab in obs}),
     })
    assert shared.distribution(("A","B"))==obs
    print("identical observational report law", {str(k):str(v) for k,v in obs.items()})
    for model in (reporters,shared):
      low=model.distribution(("A","B"), intervention={"T":0})[(1,1)]
      high=model.distribution(("A","B"), intervention={"T":1})[(1,1)]
      print(model.model_id, str(low), str(high), str(high-low))
      assert high-low == (F(1,2) if model is reporters else 0)


if __name__ == "__main__":
    main()
