# SCM task routing in existing Planner

On #460, add an explicit data-only mode to implementation/ario_planner.py.
The original engineering planning modes are unchanged. Use a local retained
record from ario_scm_adaptive_record.plan() as input; JSON shape is
{"record": <record>} or {"record": <record>, "observation":
{"design_id": "...", "outcome": [[...]], "evidence_ref": "..."}}.

python -B implementation/ario_planner.py --scm-request request.json --workspace . --ledger ledger.jsonl

The CLI replays the record using the shipped pinned lab modules, then selects
a typed next task: propose the selected experiment (full declared design),
stop research (conditional terminal preference), or review model set (retained
unexpected observation and next research goal). It returns the new record and
parent binding for the next invocation. No Ollama or execution ledger mutation.
--execute is not supported for this mode: no empirical experiment executor is
defined by this research interface. No action authorization or independent
observation authentication; hashes/replay establish internal consistency only.
Local trusted records, bounded input and preflight Cartesian-product limits.
No new causal algorithm. Branch remains a research integration candidate; main
and local installations are not activated by this commit.

Tests invoke the actual Planner CLI in fresh subprocesses, changing the supplied
observation while retaining the same initial record. Original v0.6 routing
fixture chooses L or H based on observation of R; marker fixture distinguishes
stop, continue, and review. Negative tests reject forged results, invalid
observations, execution flags and oversized model products.
