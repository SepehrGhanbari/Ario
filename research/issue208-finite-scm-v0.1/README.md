# Ario Issue #208 — Finite SCM Lab v0.1

A small, standard-library-only, research prototype for one precise question:

**Can identical observational data be compatible with different intervention effects?**

The lab evaluates explicitly supplied finite discrete Structural Causal Models (SCMs), distinguishes conditioning from `do()` intervention, and checks whether the effect is unique *within a declared finite candidate model set*.

## Run

```bash
python -m unittest discover -s tests -v
python run_experiments.py
```

No third-party packages are required.

## Expected primary result

Three SCMs produce the same observational distribution:

- `P(X=0,Y=0) = 1/2`
- `P(X=1,Y=1) = 1/2`

Their causal risk differences for `X -> Y` are `1`, `0`, and `0`. The candidate-set evaluator must therefore return:

`NOT_IDENTIFIABLE_WITHIN_DECLARED_MODEL_SET`

A restricted single-model positive control returns `IDENTIFIED_WITHIN_DECLARED_MODEL_SET`, but `candidate_set_completeness` remains `UNVERIFIED`. This is intentionally not a global identification claim.

## Status and limits

`RESEARCH_ONLY / SYNTHETIC_ONLY / NOT_RUNTIME_INTEGRATED`

This is not a causal discovery engine, general do-calculus implementation, statistical estimator, source-authentication system, or production Ario subsystem. Candidate SCMs and their assumptions are supplied by the experimenter; they are not learned or validated from real-world data.

See [SPEC_V0_1.md](SPEC_V0_1.md) for the mathematical definition, assumptions, test cases, limitations, and stop condition.
