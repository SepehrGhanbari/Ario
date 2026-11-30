# Statistical SCM Planner integration (v0.10 / v0.11)

Existing `--scm-simulation` accepts profile `ARIO-SCM-STATISTICAL-STUDY-0.1`.
The fixed diagnostic schedule is declared before observations, with 2–4
incumbents, up to 8 one-unit training batches and 8 one-unit holdout batches,
up to 8 declared designs, and the existing finite-lab resource bounds.
Run through the same native `scm_simulate` Workflow/Execution Ledger and
Planner Experience. No new ledger or inference engine. The statistical
route is distinct from the two-step structural/adaptive route.

The study splits total alpha equally between the anytime monitor and the
single frozen holdout comparison. Both cost and harm budgets remain
cumulative. After a class rejection, train one candidate using only training
samples. Retain the full frozen forecast and digest before holdout; validate
once against the declared fresh schedule, never refit on holdout. On failure
do not promote the candidate or silently restore excluded incumbents.
A new study requires new evidence and an explicitly managed error budget.

A class that is not rejected defaults to simple bounds. A proposed adaptive
follow-up requires no statistically excluded model and a strictly positive
v0.10 declared net utility advantage after overhead under updated conditional
weights and remaining cost/harm. The proposal is not a new execution or
empirical superiority claim. See the [negative 28-case v0.9 result](https://github.com/SepehrGhanbari/Ario/pull/460#issuecomment-7283517100).
The exact comparison, excluded models, nonpromoted models, monitor, candidate,
validation result and native observations are retained. Resume reconstructs
the study from original declarations and verifies prior native ledger ranges
and retained decisions/outcomes; a finished study does not rerun experiments.

```sh
python implementation/ario_planner.py --scm-simulation study.json --execute --workspace . --ledger State/native.jsonl --experience-dir State/experience
```
Use `--scm-max-new-steps N` (0–16 for statistical; 0–2 for adaptive) to
interrupt/resume. The exact JSON declaration and synthetic fixtures can be
seen in `implementation/tests/test_scm_statistical_integration.py`.

**Limits:** simulation quantiles are explicit deterministic fixture inputs;
unit freshness/IID, calibration, observational authenticity, external
preregistration, empirical predictive performance and causal truth are not
established. The one-attempt and alpha budget apply to one retained study;
cross-study error allocation and independent unit identity require separate
external evidence controls before real-world use. No automatic physical
experiments, external acquisition, main activation, or action authorization.
A proposed adaptive follow-up and conditional model preference are retained
research choices, not execution of a new study. Historical projections label
statistical reports as not independently replayed. This integration does not
alter the frozen v0.9 policy or revive the unscored 24-case roster.
