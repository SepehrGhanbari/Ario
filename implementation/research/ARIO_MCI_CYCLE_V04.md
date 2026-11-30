# ARIO-MCI v0.4 — retained evidence-to-revision research cycle

RESEARCH_ONLY. One explicit invocation at a time. No live archive, main,
signer or independent #460 changes. Reuses the existing native Planner,
Experience, workflow executor, P0 native review slice and pinned public SCM.

## How to exercise
1. Choose a pinned original snapshot containing explicit synthetic population
   evidence; consult with ario_mci_causal_bridge.consult (bounds_only default).
2. Retain the complete consultation in a separate report stream and nominate
   its exact SourceRef and report snapshot.
3. ario_mci_cycle.run_step accepts the explicit report and source pins,
   native goal/workspace/ledger/experience directory. It opens fresh
   Experience, builds the P0 advisory from selected bound native recall,
   sends optional causal advice through the existing Planner, and records
   choice, actual prepared request digest, received response digest if any,
   and the consultation reference. STOP is recorded as CHOICE.
4. Before executing, recheck the native report and nominated original
   consultation. Apply existing same-condition failure checks. Only the
   existing validated read-only source-review workflow can execute. Persist
   DECISION first, bind OUTCOME to exact native finish and prefix. An
   interrupted attempt stays unresolved; no automatic retries.
5. Later, explicitly nominate a bound previous outcome; fresh recall
   prioritizes that report within the four-chunk context. With revise=True
   require a concrete prior failed review, apply the shared native
   disjoint-pair/CORRECTION checks, and record the prior outcome ID in the
   new decision. A second recorded research-cycle revision of that same
   outcome is refused. A completed prior can be reconsidered with a normal
   invocation, not a forced repair.

No native workflow observation is turned into an exact interventional law.
New causal measurements must be independently supplied synthetic fixture
records. No automatic experiment or ACT execution. Consultation is optional.
The research-cycle entry point, not the ordinary CLI, orchestrates these
operations; no change to default CLI behavior. Prior claims and advice are
attributed reports; model-use, verified benefit, repair and causal effect
on Planner behavior remain UNKNOWN. A prepared request or received response
is transport evidence only. This is not a complete archived P0 live worker
or migration from the local runtime.

## Acceptance
tests/test_ario_mci_cycle.py exercises a real native source-read failure,
restart with same conditions (blocked), explicitly supplied fresh causal
measurements, one grounded alternate review, a later STOP, preserved old
bytes and exact receipt links. Also tests stale report, missing prior and
interrupted execution. Model response transport is mocked. Dedicated
cross-PR CI runs the same acceptance with the real v0.9 public causal CLI
pinned at 4f9a10deac4ef101ad51408df3fa7cc98bd6ed36 on Linux and Windows.
The ordinary regression uses a labelled transport stub; it must not be
confused with real-engine or real-model acceptance. No independent external
benchmark claim.

Limits: explicit caller pins, cooperative local file access, bounded existing
Experience reader (not yet a migrated segmented runtime), no cross-store
transaction or automatic orphan recovery. One-revision limit applies to
recorded revisions through this research cycle; no global coordination with
separate invocations of the ordinary Planner. No automatic response to
external archive updates. See v0.1–v0.3 contracts for archive and engine
limits.

## Subject-free critique recall and uncertainty-aware choices

When a pinned critique archive and snapshot are supplied without a critique subject,
the cycle builds a bounded retrieval query from the current goal and Planner
planning-context excerpts. It scans and validates original critique records,
ranks lexical BM25 candidates, loads at most two opinions in full, and reports
candidate summaries, omissions, gaps and parse errors. A lexical no-match is
not authoritative; ranking does not infer contradiction or truth. The caller
can still use the explicit subject path. The query and selected context are
rechecked before execution.

Every deliberate choice now carries a validated decision_context. It records
evidence sufficiency/conflict, estimated inaction cost, reversibility, impact,
current evidence references, competing opinion identities and a trigger for
reconsideration. Incomplete evidence can support a provisional read-only
review when the native review itself is reversible; the trigger is retained
for a later reassessment. target_impact and target_reversibility describe the
underlying requested change, not the read-only review. High-impact or
irreversible target changes may justify more evidence-gathering and do not
automatically force STOP. A CONTINUE requires a reconsideration trigger and
exact references from both selected implementation and test files; the review is marked ELEVATED_READ_ONLY. The model cannot
execute or authorize the underlying target change. HIGH inaction cost requires
an explicit rationale and trigger. Conflicting
evidence requires at least two distinct current references or two retained
opinion IDs. Evidence sufficiency, target risk and inaction cost are model-reported,
not independently verified; exact quotes bind to sent context but do not
prove claims. Elevated review intensity derives from reported target risk,
not verified risk. None grants authority.

Acceptance tests cover subject-free recall, stable ranking, explicit omitted
candidate count, non-authoritative negative results, archive gaps, automatic
cycle handoff, provisional continuation, high-impact read-only review, conflicting
evidence, inaction cost, and STOP without action authority. Transport remains
mocked; these tests establish the bounded data path and policy gate, not real
model behavior or learning.
