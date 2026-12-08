# What source independence can be inferred from a supplied graph?

Public development experiment on main `1c31b11cc240b30f7d2b115bc5394eb2ef4aa261`. The target is shared versus distinct **information origin for two nominated artifacts in the modeled world**. Administrative independence, semantic truth and M0 admission are separate questions. No model generated summaries in this run. The tests vary their recorded derivation chains. All scenarios, labels and methods were visible to the author.

## Failure register addendum

This adds observations to the [W7 failure register](https://github.com/SepehrGhanbari/Ario/blob/33f193cdb68efdd7deff35b65db8c360378f87b5/research/consensus/W7_CLAIM_EVIDENCE_AND_FAILURE_REGISTER_2026-11-16.md) and the [claim cards](ARIO_CLAIM_CARD_LAB_V0_1_2026-11-15.md). No score here estimates population performance. Thirteen world rows include intentionally identical visible inputs. Eight world labels are dependent and five distinct.

| Method | Called / 13 | Correct among calls | False independence / 8 | Abstained on valid / 5 |
|---|---:|---:|---:|---:|
| Count two artifact IDs | 13 | 5/13 | 8 | 0 |
| Compare direct version identities | 10 | 5/10 | 5 | 2 |
| Trace reachable version ancestry | 10 | 8/10 | 2 | 2 |
| Always abstain | 0 | undefined | 0 | 5 |
| Ario TB-003 v0.1 | 9 | 6/9 | 3 | 3 |
| Ario source-version v0.2 | 9 | 7/9 | 2 | 3 |

All methods receive the same graph. The closure comparator uses eligible graph edges local to the nominated origins. It is a source-only comparator without the legacy custody preconditions. Zero false dependency calls occurred on this set. Row-level labels, observable digests and all six outputs are in [the measured fixture](../implementation/tests/fixtures/source_falsification_public.json).

* **False affirmation (material if used for admission).** A hidden shared parent with asserted completeness, and a shared origin whose recorded link was replaced with a distinct one, each yielded conditional distinctness in v0.2. One such observation falsifies unconditional dependence detection. A truly distinct world gives exactly the same observable graph and predictions. Additional reasoning over identical input cannot resolve that pair. These findings preserve the scope of the conditional graph contract.
* **Positive evidence withheld (availability cost).** Adding one disconnected, self-declared source node to a valid, complete distinct pair changes Ario's result to UNKNOWN. The nominated ancestry is unchanged; the closure comparator still calls it distinct. This falsifies locality under irrelevant graph additions. The other two abstentions on valid worlds followed missing completeness or self-declared graph origin. The test does not justify relaxing either protection.
* **Bounded improvement.** In the distributed alias case, v0.1 called distinct, while v0.2 and closure detected the common immutable version. Three layers of summaries and ten mirrored derivations stayed dependent in v0.2. Removing the source link gave UNKNOWN; known common origin survived an incomplete inventory.
* **Source bytes and meaning.** A same-length substitution in a synthetic page was detected by #507's retained LocalIntegrityBaseline. Deleting the source prevented new capture. The retained digest describes only the original captured bytes. M0's existing W1 tests separately exercised a three-wrapper unsupported claim, mutated reports, repeated labels, presence-only positive use and withheld independent support. No natural-language fidelity classifier or live HTTP status was tested.

## What the five merges settled

| Merged PR / merge | Bounded capability | Open boundary |
|---|---|---|
| #480 / 569e9461 | Opt-in immutable-version quotient catches distributed alias ancestry. | Undeclared or falsified ancestry. |
| #481 / f5369db8 | Snapshot-final custody for both witnesses with explicit exclusive-token and completeness assumptions. | Independent inventory and unopened custody holdout. |
| #482 / 8a98b1b4 | Separate incident/onset identities prevent inappropriate intersection of temporal bounds. | Origin of supplied incident bindings and external authority. |
| #507 / 134f6cdf | Byte integrity, supplied floor, receipt inspection and bounded ancestry diagnostics. | Truth, latest independent custody and semantic fidelity. |
| #508 / 1c31b11c | Conditional synthetic effect and destination receipt with lookup recovery. | Independent administration, joint rollback and semantic support for an arbitrary claim. |

## Issue decisions and finite gates

Issue discussions examined at the source snapshot: #75 (11 comments), #81 (41), #128 (14), #195 (3), #198 (7), #114 (1). The cross-referenced PRs include historical proposals, reviews and archived experiments. Their discussions supply provenance; counts of comments, reviews and green jobs do not enter the benchmark.

| Issue | Completed portion and related work | Decision and remaining acceptance test |
|---|---|---|
| [75](https://github.com/SepehrGhanbari/Ario/issues/75) | #80/#83/#404 and the W1 suite block tested ancestry laundering; a scoped record-description positive remains usable. | Negative guard ready for scoped closure if the positive clause is explicitly transferred to #81. Under its original combined wording keep open. Do not infer missing semantic ancestry. |
| [81](https://github.com/SepehrGhanbari/Ario/issues/81) | #83–88, #91, #257/#270, #507/#508 separate observation, bytes, custody and execution from authority. | Open. Require an independently grounded, scope-bound positive, self-authorization denial, revocation, recovery and appeal under a separately approved contract. |
| [128](https://github.com/SepehrGhanbari/Ario/issues/128) | #129/#197/#242 and #480 separate visible versions from hidden worlds. This comparison measures both error directions and abstention. | Open. Freeze at least three matched-information comparators; deliver 20 separately authored sealed cases, predictions before reveal, independent adjudication and complete counts. Rerunning these 13 cases cannot satisfy the gate. |
| [195](https://github.com/SepehrGhanbari/Ario/issues/195) | #207 claim cards and #242 failure register now have a source-only comparative addendum, including a stronger simple comparator. | Open. Broader claim inventory, critical review, archive-faithful short/long summaries and a repository-independent benchmark still require separate evidence. No general architectural superiority or philosophical inference. |
| [198](https://github.com/SepehrGhanbari/Ario/issues/198) | #199 historical runner exercised offline on all 18 public cases; clean positive output pinned in a CI regression. The 18 reference tuples and #481 holder/custody regressions were rerun. #482 handles the separate temporal issue. | Implementation portion complete. Keep independent validation open until 8 strata × 30 unseen cases, separated labels, fixed metrics and Wilson intervals. Resolve H_E/H_S information parity and the original fixed-B runner limit before comparing methods. Retain the confounded C07 and negative F1 records. |
| [114](https://github.com/SepehrGhanbari/Ario/issues/114) | Preserve the 2026-10-25 reported 410 and observer comment; original article bytes unavailable. Mirror and drift controls now have executable synthetic examples. | Open. Reuse the cited observer package after source verification. Append changes in status without overwriting history; distinguish 410, 403, 429, timeout and login; test alternate endpoints separately; retain rights, baseline and documented decision/appeal fields. A current reachability or intent finding was not made. |

## Reproduction and handoff

Run from implementation with repository research test dependencies:

```sh
python -m pytest -q tests/test_source_falsification.py tests/test_ario_source_version_semantics.py tests/test_ario_snapshot_final_custody.py tests/test_witness_eag_integration.py tests/test_review_regressions_2026_11_15.py tests/test_ario_compromise_incident_boundaries.py
```

For a separately administered **source-only** challenge the input is a JSON object keyed by randomized opaque IDs, each value a serialized ProvenanceCase (the same representation as dataclasses.asdict). Gold is a separate ID-to-distinct/dependent object. No evaluator receives the ID or gold. The steward records the Git tree, graph-file SHA-256, secret labels-file commitment, slot order, strata, exclusion rules and metrics before predictions. Use the existing [W1 independent-challenge protocol](https://github.com/SepehrGhanbari/Ario/blob/33f193cdb68efdd7deff35b65db8c360378f87b5/research/consensus/W1_BLIND_INDEPENDENT_CHALLENGE_PROTOCOL_V0_1.md) for independent authorship, labeling and custody. Freeze the prediction artifact digest externally before revealing labels. The local scorer checks equality against rerun predictions and the label hash; it cannot attest which artifact existed first. Separate the #128 source trial from the #198 custody trial.

```sh
python -m research.source_falsification graphs.json > predictions.json
python -m research.source_falsification graphs.json --score-labels labels.json --label-sha256 DIGEST --sealed-predictions predictions.json
```

Report both error directions, decided-case accuracy, coverage and abstentions by truth class. Retain every failed or excluded run. Independent steward and sealed cases delivered in this run: zero. No changes to evidence-admission rules.
