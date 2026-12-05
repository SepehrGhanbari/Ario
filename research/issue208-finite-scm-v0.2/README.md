# Ario finite SCM lab v0.2

Research-only synthetic extension for Issue #208. It adds hidden-variable counterexamples, a limited back-door adjustment checker, binary ATE bounds, stochastic policy interventions, and an encouragement/noncompliance IV example.

## Run

From this directory:

```bash
python -B -m unittest discover -s . -p 'test_*.py' -v
python -B run_experiments.py
```

Python standard library only. The v0.2 tests import the versioned v0.1 evaluator from the adjacent `issue208-finite-scm-v0.1` folder.

## Validation

- Local synthetic suite: 19/19 PASS on CPython 3.13.5 (using an API-compatible local harness for the v0.1 evaluator).
- Repository CI: Linux and Windows, CPython 3.11–3.14; tests both v0.1 and v0.2 and reproduces the committed JSON outputs.

## Disposition

`RESEARCH_ONLY / SYNTHETIC_ONLY / NOT_RUNTIME_INTEGRATED`.

This is not general do-calculus, the general ID algorithm, causal discovery, or an empirical causal claim. See `SPEC_V0_2.md` and `SOURCES.md`.
