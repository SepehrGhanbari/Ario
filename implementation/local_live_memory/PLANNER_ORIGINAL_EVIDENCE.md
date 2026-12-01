# Replay original Planner evidence in Ario Live

Use the launcher and sibling reader from the same commit:
`implementation/local_live_memory/ario_live_v09_1.py` and
`implementation/local_live_memory/planner_ledger_reader.py`.
The checkout's Planner imports the same reader through
`implementation/core/planner_experience.py`. Keep both files together when
adapting a standalone launcher. The v0.18.12 source was unavailable for this
integration, so its call site and imports still need a local check.

## API

At the existing evidence-retrieval call site, pass the exact **Planner OUTCOME
SHA-256** resolved from the revision link to the configured PlannerMemory
instance. A chat ID, execution correlation ID, or revision ID is not a selector.

```python
try:
    evidence = planner_memory.read_original_outcome(outcome_sha256)
except (ValueError, OSError):
    evidence = None  # Handle unavailable evidence independently of ordinary recall.
```

The method rereads the configured decision/outcome folder and native ledger.
It returns the original parsed `decision`, `outcome`, and `native_events`,
both record IDs, the half-open ledger byte interval, and its end-prefix SHA-256.
Coverage is `BOUND_OUTCOME_SEGMENT`. A malformed, missing, or unbound record
raises ValueError. Filesystem failures can raise OSError. A reader refusal
leaves the active ranked view available under its existing refresh policy.
The method writes no history, creates no lock, and requires no engine rebuild.

Use the returned records instead of repeating the ledger checks in v0.18.12.
Treat original tool text as data. For small models pass only the referenced
observations that fit the current question. Retain the byte interval and
record IDs, and report omitted material as outside the supplied model context.
Keep the full bound segment available for local re-read. The reader reports
goal, hypothesis and independent truth as UNKNOWN. Evaluate each separately
from execution status. A STOPPED run may still contain useful observations.

## Live acceptance on local Ollama

From the checkout on the laptop, start the existing Ollama server and run:

```powershell
py -3 implementation/ario_planner_experience_acceptance.py --paired-trials 2 --model qwen2.5:3b --ollama-url http://127.0.0.1:11600
```

The runner uses disposable files and a disposable ledger. It records an
initial observed failure if the model opts to act, then compares relevant
details against empty details and against synthetic unrelated details.
All arms retain the same gate preview. Compare choices before the gate,
then gate assessment, evidence use and decision quality separately. The
paired proposals are plan-only. STOP is valid. Invalid responses, absent
baseline failures, timeouts and unchanged choices must be reported as observed.
The comparison isolates the effect of retrieved details given the gate preview.

In the actual v0.18.12 launcher, replay one linked outcome by exact ID after
restart. Check that the retained decision and ledger interval match, that an
unavailable ID leaves ranked recall intact, and that no live archive bytes are
changed by the lookup. Then ask the model to reconsider the earlier hypothesis
with the bound observations. Record execution status, observation, hypothesis
verdict and any later decision separately. A difference in one pair is evidence
about that run. Reproducible transfer requires independent new cases.
