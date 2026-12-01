# v0.31 — semantic concept proposals and discriminating measurement plans

Research-only continuation of Issue #208 and v0.29. The v0.30 collective
negotiation work is preserved. This stage accepts semantic concepts beyond
v0.29's fixed trace-feature grammar, with a definition, rationale, measurement
unit, measurement procedure, limitations, competing explanations (including a
null rival), and proposed experiments. The proposal is untrusted structured
data, not executable code.

The freeze function first reuses v0.29 on the original training dataset and
requires nonzero residual impurity. It retains that plan and the training
IDs/digest. It checks the proposal shape and rejects exact case-insensitive
renaming of a known variable; this is not a semantic novelty detector.
Each experiment declares outcomes, model-specific predictive supports, a
measurement instrument, calibration procedure, cost, harm and feasibility.
Only explicitly permitted instruments with declared zero harm and declared
feasibility enter the budgeted selection. Exhaustive bounded subset selection
maximizes distinct rival pairs separated by disjoint predictive supports,
then minimizes cost, number of experiments and lexical IDs. It preserves
unseparated pairs and exclusions. No experiment is executed or authorized.

The digest-bound frozen plan is evaluated without refitting using fresh,
distinct evidence IDs and declared source references. Failed or unknown
calibration and incomplete coverage are retained without excluding a rival.
A supported-domain outcome outside a rival's predicted support contradicts
that declared rival. All rivals may be contradicted; the evaluator must not
invent a winner. An unresolved or incomplete result is explicit. The report
retains the actual contrary readings, not just the surviving explanation.

## Synthetic example

"Recovery debt" is a hypothetical concept of unfinished recovery work carried
across operation boundaries. The rivals are recovery debt, resource pressure,
and a null explanation. Two proposed measurement tests can separate all
three under the supplied predictions; one test under a smaller budget leaves
one pair unresolved. Reversed readings contradict the debt proposal; an
unexpected OTHER outcome can contradict every supplied rival.

## Verification and boundaries

- Unit tests are collected by the existing v0.15 directory discovery in
  the Issue 208 SCM Research Matrix. Same-author synthetic controls only.
- This is the semantic proposal/evaluation interface, not a connected live
  model or independent concept generator. The example is authored, not
  discovered by Ario from real observations. No unrestricted scientific
  invention, verified novelty, empirical calibration or causal discovery.
- Predictive supports are declared exact/zero-probability exclusions; no
  finite-sample statistical testing, probabilistic likelihoods or noisy
  measurement inference is claimed. A real statistical design needs those
  assumptions and external validation.
- Evidence IDs, source references, origin, measurement feasibility, permission,
  coverage and calibration are caller-declared. Digests do not prove external
  collection, pre-registration timing, independence, or authenticity.
- No persistent memory write, runtime integration, self-modification, main
  change, or action authority. The returned report can be retained by a
  research caller; it does not itself establish a learning feedback loop.
