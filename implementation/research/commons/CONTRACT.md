# Epistemic Commons and Future Historian — offline research contract v1

**Acceptance predicate fixed before implementation.** A receivable item is an exact row of a caller-pinned, synthetic Ario execution-history fixture, with a valid AEC envelope, the requested event scope and an unambiguous message identity. This is acceptance for inspection. Parent loss preserves the child's text with an explicit coverage gap. Delivery order cannot change the view. Repeated deliveries cannot add an observation. Distinct agents relaying the same declared source must never increase the number of independent confirmations.

| Input | Existing mechanism | Use |
|---|---|---|
| Ario STEP_OBSERVED JSONL rows | ledger_observation_adapter.observe_ledger / W38 bounded acquisition | Bind transmitted lines to the retained file and its line digests. Existing history remains read-only. |
| Sender, scope, observation, source and parents | #226 AEC interchange adapter; #228 comparison pilot | Preserve declarations and typed references. Missing parents stay visible. |
| Historical source versions | #507 byte-integrity distinction, #509 identical-observable counterexamples | Compare observed content digests only for the same declared source. Restricted, missing or unavailable bytes contribute no new digest. |
| Receiver acknowledgement | #508 distinction between a recorded action and a sender report | A matching row is evidence about bytes in this fixture. No destination execution receipt is claimed. |
| Public illustration | Existing bilingual #104 docs explainer | Add a switchable fictional history to both copies of the source demo and retain the strict CSP hash. |

**Threat model.** Sender names and source IDs are assertions. An intermediary may drop, repeat, reorder or alter messages. A receiver compares raw bytes against its retained pin before parsing the fictional content. A receiver with a partial delivery can detect gaps relative to that snapshot. Loss of both the source history and its external reference, a fabricated but consistently pinned history, or hidden common origins remain undetectable. Source availability is a dated observation and cannot establish intent. Replay detection covers one projection only. No live inputs, network acquisition, user text, keys or historical database. The operator supplies reviewed fictional fixtures; the format is not a privacy filter for arbitrary archives.

**Historian output.** One view per surviving participant statement: kind, sender limitation, parent links, event, observation, record and interpretation times, source version and access status. Display competing reports, critiques, corrections and open questions separately. Withheld and unavailable are distinct. A later interpretation cannot erase an earlier statement. Completeness stays UNKNOWN beyond the pinned snapshot.

**Before-run controls.** Valid originals, conflict, correction, unanswered question, replay, reordered transport, altered bytes, partial transport, drift, disappearance, denied access and return. Count false acceptance on invalid deliveries and false rejection on valid first deliveries. Missing ancestry is a reportable gap; replay suppression is a separate outcome. An intact but false declaration is a required negative finding. Synthetic results do not estimate field rates.

## Reproduce and interpret

From `implementation/`, run `python -m research.commons.historian` or add `--omit-line 1`. The same two projections are embedded in the mirrored explainer sources for offline interaction. Run `python -m pytest -q tests/test_commons_historian.py tests/test_aec_interchange.py tests/test_aec_benchmark_v0_1.py tests/test_ario_issue104_demo_static_contract.py`. The #104 headless browser workflow additionally switches delivery, record and language on both viewport sizes.

The fixed receipt predicate accepted 10/10 original rows (false rejection 0/10), rejected 4/4 altered, truncated or misaddressed rows (false acceptance 0/4), and suppressed 10/10 repeat deliveries. A separate wrong-scope control rejected all 10 originals for that receiver. Three fictional agents shared one incident; the relay preserved its common declared source. Omitting the first line left its relay readable with M1 unresolved. Interpret parent references against earlier received rows only; a forward reference does not establish prior support. Content change and return describe the sequence actually received. The historical #114 public 410 observation is a precedent for recording unavailability; it provides neither the missing original bytes nor an explanation for removal. No real source was contacted.

The pinned, falsely rewritten narrative passed byte checks when its reference was replaced as well. Truth and completeness remained UNKNOWN. Errors above concern transport eligibility only. Hidden dependence, independently judged field performance, sender authentication, rights to preserve third-party content and durable cross-session replay detection remain open.

| File or issue | Research disposition |
|---|---|
| #226 and #228 | Retain original adapter, twelve-case baseline, tests and historical execution-status note. The baseline's oracle root labels are separate from this historian's observations. |
| #218 | Review the local typed transfer slice. Authenticated federation, broader benchmarks and independent evaluation remain open. |
| #221 | Review the read-only, plural fictional reconstruction. Scope of past observation, lost context and archival completeness remain bounded. |
| #114 | Keep the documented disappearance and unknowns. Synthetic return and version drift do not recover the real source. |
| #104 | Review the new interaction in the synchronized source copies. Deployment is a separate decision. |
