# Ario–VE Read-Only Technical Review v0.3.1

**Review date:** 2026-12-17  
**Ario baseline inspected:** `SepehrGhanbari/Ario` `main` at `00fbddf289f395a41d219377ffc746f971f6d188`  
**Preparation:** Prepared for Ario under Sepehr Ghanbari’s project direction; AI-assisted technical review, not independent human approval.  
**Reviewed package:** VE Engine 0.4.0  
**Reviewed paper:** VE / Veritas Enuntiationis, English public edition 1.1.1 (AI-assisted translation of Chinese source text 1.0.4)  
**Review posture:** `READ_ONLY` · `RESEARCH_ONLY` · `NO_VE_CODE_CHANGES` · `NO_ARIO_CODE_CHANGES` · `NO_CODE_INTEGRATION` · `NO_PRODUCTION_AUTHORITY`

## 1. Executive assessment

**Overall disposition: `USEFUL_RESEARCH_PROTOTYPE_WITH_OPEN_SPEC_AND_SEMANTIC_GAPS`.**

The supplied Engine 0.4.0 package is a small, deliberately scoped Chinese-language research prototype, not an implementation of the full VE architecture described in the whitepaper. Its README explicitly says that only partial determination paths are implemented, that it cannot reliably decompose arbitrary compound claims, authenticate all evidence, or establish independence between publications, and that no shared truth repository or running truth hypergraph is included.

The package contains useful engineering safeguards: bounded claim inputs, a loopback-only local interface, constrained source hosts, timestamped source traces and content digests, explicit treatment of missing evidence, separate handling of private first-person experience, and a model path that proposes candidate parses rather than issuing verdicts. The most important remaining issues are not reasons to dismiss the prototype; they define what must be clarified before any broader evaluation or integration.

The most useful Ario contribution is likely a **bounded crosswalk/adapter** between VE's proposition and evidence objects and Ario's existing claim, history, lineage, retrieval, evidence, assessment, and audit structures. Ario already has substantial related design work; this review does not justify creating a second generic claim/provenance schema. A digest or distinct URL must not be treated as proof of source independence.

## 2. Materials and verification

### 2.1 Supplied files

- `VE-Engine-0.4.0.zip` — 15 archive entries: license files, package README, seven Python modules, two test modules, the local HTML workbench, a Windows launcher, and root README.
- `VE-v1.1.1-en.pdf` — 108-page English public edition. Its cover identifies it as an **AI-assisted translation** and labels the Chinese source text as 1.0.4 and the public edition as 1.1.1.

The supplied PDF pages were rendered and visually inspected in bounded page ranges. This is a layout/text inspection, not independent validation of the English translation. Some terminology and wording are visibly awkward; a theory-level dispute should be checked against the Chinese source before being treated as a settled authorial contradiction.

### 2.2 Package identity

The uploaded Engine ZIP SHA-256 is:

`e6bcb64270f406fda095964053837be5cc45351b42408023fab6b19a20c3bfe2`

It matches the release-manifest digest previously supplied for VE Engine 0.4.0. This verifies that the uploaded ZIP bytes match that published digest. It does **not** establish the scientific correctness of the framework, the truth of source records, or the authenticity of the entire repository history.

The PDF SHA-256 in this review environment is:

`29b0e968770922744f3eb27cb718e93275a55227443984c4b3ab08c23377cbef`

### 2.3 Test execution

Tests were run from the extracted package in a Linux/POSIX environment using the package's documented command:

`python -m unittest discover -s tests -v`

Result: **33 passed, 5 failed, 38 total**.

All 18 tests in `test_auto.py` passed. Fifteen of the 20 tests in `test_meaning.py` passed; five failed:

- `test_generalization`
- `test_inverted`
- `test_negation`
- `test_no_song_result`
- `test_subject_relation_object`

The failure mechanism is traceable to `lexicon.convert()`: platform-specific Traditional/Simplified Chinese conversion is implemented through `ctypes.windll.kernel32.LCMapStringEx` only when `os.name == 'nt'`. On non-Windows platforms the function returns the original string unchanged. Test dictionary fixtures contain Traditional Chinese definitions, while the rule patterns classify Simplified Chinese text. As a result, some semantic types are not recognized and downstream judgments remain undecidable.

As a diagnostic only, an in-memory conversion shim covering the supplied test fixture strings was substituted without editing package files. Under that shim, **all 38 tests passed**, including all 20 semantic tests. This supports the diagnosis that the observed Linux failures are due to missing cross-platform script conversion for these fixtures. It is **not** a Windows run and must not be reported as one. The package's Python modules also passed `compileall`.

### 2.4 Ario-side overlap check

The Ario `main` baseline inspected for this comparison already contains relevant architecture and research records:

- `implementation/M0_STRUCTURAL_CORE_DESIGN_V1.md` separates Claim identity, historical state, lineage edge, retrieval event, Evidence, Assessment, and Audit Result. It explicitly says that caller-supplied provenance or an admissibility label does not authenticate a source or establish independence.
- `implementation/IMPLEMENTATION_READINESS_CONTRACT_V1.md` requires explicit lineage, provenance/version metadata, failure states and reproducible fixtures, while keeping unrestricted natural-language semantic validation out of the first implementation milestone.
- `experiments/IRG-03/README.md` prohibits evidence inflation, unsupported lineage interpolation, and treating one underlying observation as multiple independent origins.
- `experiments/IRG-04/README.md` separates source artifact, retrieval event, retrieved representation and transformation.
- Issues [#81](https://github.com/SepehrGhanbari/Ario/issues/81) and [#128](https://github.com/SepehrGhanbari/Ario/issues/128) already track evidence admission/independence and a provenance-dependence benchmark, respectively.

Therefore, this VE comparison should be treated as a **cross-framework mapping and gap analysis**, not as authority to create a parallel Ario schema or duplicate those issues. The smallest useful next artifact is a field-by-field crosswalk into existing Ario structures, with unresolved mappings explicitly marked `UNKNOWN`.

## 3. What Engine 0.4.0 does well

### 3.1 It does not equate missing search results with absence

`engine.evaluate()` explicitly states that a failed search does not establish exclusion over the full domain. Missing observations return `不可判定` rather than a negative verdict. A verified positive instance can refute a negative-existence claim within the matching scope and period. The tests `test_zero_inventory_not_false` and `test_missing_and_wrong_time` exercise relevant safeguards.

This is a meaningful improvement over the earlier concern about a direct `FALSE` branch for nonexistence. In the supplied 0.4.0 path, a zero production figure is also not treated as proof that no items exist, because stock, imports, or uncounted individuals may remain.

### 3.2 It records useful source traces

For retrieved material, the engine stores a URL, retrieval timestamp, content SHA-256, and retrieval mode. It also records locators, fact snippets, time windows, and methods for the evidence objects it constructs. Market-monitoring data is explicitly separated as a hint rather than treated as direct proof of production or stock.

### 3.3 It separates candidate language analysis from judgment

The optional local Ollama path asks the model to propose candidate atomic assertions and explicitly forbids it from assigning truth values. The UI labels such output for review. The README says the model is optional and does not download model weights automatically.

### 3.4 It has useful local-interface boundaries

The web app binds to `127.0.0.1`, uses a random route token, checks Host and Origin, limits request size and claim length, caps concurrent judgment requests, suppresses routine request logs, and applies restrictive response headers. Dynamic report fields are escaped before insertion into the HTML workbench.

### 3.5 It acknowledges its limits

The README states that the prototype cannot reliably decompose arbitrary compound claims, authenticate all evidence, or establish that different publications represent independent observations. It also says that the shared truth repository and running truth hypergraph are not implemented. This explicit boundary should be preserved in any collaboration description.

## 4. Findings requiring clarification or work

### FINDING STATE-MAP-01 — Five appendix outputs do not match the §7.5/§7.6 final-state description

**Severity:** High · **Status:** Open · **Source:** Whitepaper §§4.2, 7.5, 7.6 and Appendix A.5.

The paper defines five mutually exclusive ordinary outcomes in §4.2 and Appendix A.5:

1. True / witnessed truth.
2. False.
3. Undetermined due to failed anchoring.
4. Outside the adjudication channel (`NotEntered`): anchoring and existence are established, observation is incomplete, and no validated-Li inference chain is available.
5. Suspended judgment: anchoring and existence are established, observation is incomplete, but a validated-Li inference chain is available (`HasChain`).

However, §7.5 says that the final procedure produces four official states, omitting suspended judgment. The §7.6 decision table maps anchored + exists + observation unmet to Outside the adjudication channel without splitting on `HasChain`. It separately lists `Logically invalid`, which is described elsewhere as a pre-check/gate rather than one of Appendix A.5's five outcomes.

**Required clarification:** publish one canonical transition table that distinguishes (a) the anti-circularity gate, (b) intermediate anchoring/existence outputs, and (c) final per-domain outputs. The table must explicitly include the `HasChain` branch and specify where `Logically invalid` sits relative to the five ordinary outputs. Appendix C's seven-step procedure should match the same table.

### FINDING SEMANTIC-01 — The engine gathers multiple senses but classifies from the first sense only

**Severity:** High for semantic grounding · **Status:** Open · **Code:** `lexicon.py`, especially lines 24–38 and 46–78; `workbench.html`, function `term()`.

`entry()` can retrieve and retain up to four dictionary senses. The workbench displays the first sense by default and places the others in an expandable detail section. But `classification()` reads only `left['senses'][0]` and `right['senses'][0]`; the type classifier also derives the term type from the first sense. There is no visible user choice that binds the judgment to a selected alternative sense, nor is there a separate result branch for each plausible sense.

This means that a relevant second or third sense can be visible in the UI while not participating in the actual classification. For polysemous expressions, the first dictionary entry is therefore functioning as an implicit disambiguation rule.

**Required improvement:** do not silently select the first sense. Preserve candidate interpretations separately; either (1) request an explicit contextual selection, (2) evaluate each defensible reading independently, or (3) return an ambiguity/`UNKNOWN` status when the available context cannot select among them. A model-generated parse must remain a candidate and retain its provenance; it must not become the winning parse merely because it is the only generated candidate.

### FINDING PROVENANCE-01 — Content hashes and distinct URLs do not establish source independence

**Severity:** High for evidence claims · **Status:** Open by design and acknowledged in README · **Code:** `sources.py` lines 28–37, 77–117; README lines 28, 41–43.

The source trace has a URL, fetch time, SHA-256 and mode. The digest is useful for detecting content changes relative to a stored digest. It is not proof that the publisher is authentic, that the content is accurate, or that two publications arose from independent observations. The implementation does not encode source ancestry (`derived_from`), common underlying datasets, press-release/wire-service dependencies, observer identity, collection method identity, or an evaluated independence status.

Two URLs may reproduce one press release or dataset. Conversely, two records from the same institution may represent genuinely separate observations. URL count and hash count are therefore not independence metrics.

**Required improvement:** add a separate provenance-lineage record. Keep at least these concepts distinct:

- source identity and publisher;
- retrieved artifact identity and integrity digest;
- original observation/event/dataset identity;
- derivation and republication links;
- collection method and observer/instrument where applicable;
- relevance to the specific atomic claim;
- independence state: `ESTABLISHED`, `DEPENDENT`, or `UNKNOWN`, with a reason and reviewer.

Default independence must remain `UNKNOWN` until supported. The evidence store should preserve raw sources without promoting their content directly into a validated anchor.

### FINDING NEGATIVE-01 — The specification still needs an operational test for established absence

**Severity:** High · **Status:** Partly addressed in code; open in general specification.

The whitepaper says that established absence makes a proposition false. The Engine 0.4.0 implementation correctly avoids treating an unsuccessful search or zero inventory as absence. But the general paper does not yet provide a sufficiently operational, domain-independent protocol for when absence has actually been established.

**Required improvement:** define the negative-test object before assigning `False`: exact target identity, domain, spatial and temporal boundary, detection method, expected detectability, coverage/completeness, known blind spots, exclusion criteria, underlying records, and independent repeatability. Where the domain is open-world or coverage is incomplete, the result should remain `UNKNOWN` rather than being forced to `False`.

### FINDING CYCLE-01 — The external-anchor pass rule needs a claim-relevance condition

**Severity:** Medium–High · **Status:** Open in theory; not implemented in Engine 0.4.0 · **Source:** Whitepaper §4.3.2 and §7.1.

The paper detects a dependency cycle and allows it through pre-screening if at least one node in the cycle has a valid, unexpired anchoring record in the Entity or Symbolic domain. It also says that this stage does not judge proposition content or screen source reliability.

What remains unclear is whether the existing anchor must support the particular proposition, relation, scope and time under review. A node could be externally anchored in some unrelated respect without grounding the dependency that matters to the claim.

**Required improvement:** specify a relevance test linking the external anchor to the exact dependency edge, relation, domain and time. Add a negative control: a cycle containing a valid but irrelevant external anchor must not pass as though that anchor supports the cycle's claim. Keep this graph-cycle check separate from evidence-source independence.

### FINDING ENTITY-01 — The French King example is partly clarified but still needs an explicit role/instance parse

**Severity:** Medium · **Status:** Partly clarified; request author confirmation.

§4.2 labels “The present King of France is bald” False, while §13.5 uses “The French king today is bald” as an example of failed anchoring. Appendix A.5 adds a useful distinction: the theoretical entity/role “King of France” may be anchored through historical kings, while existence is tested in the specified time window; absence in that window yields False.

That addition reduces the apparent contradiction, but the operational representation still needs to distinguish (a) the historically grounded office/role or concept, (b) a presently existing office-holder as an individual, and (c) the predicate “is bald.” The report should identify which entity is anchored and which time-bounded existence test is being performed.

### FINDING PORTABILITY-01 — Semantic test suite depends on Windows-only Chinese conversion

**Severity:** Medium · **Status:** Reproduced on Linux; Windows not directly tested.

Five semantic tests fail in the Linux run because `convert()` leaves Traditional Chinese test definitions unchanged off Windows. A fixture-only in-memory conversion shim made all 20 semantic tests pass, but this does not substitute for a real Windows run.

**Required improvement:** use a documented, deterministic, platform-independent conversion dependency or ship a tested fallback mapping with explicit coverage. Run the same 38-test suite in Windows and Linux CI and report both. The semantic tests should not silently depend on one host's locale API.

### FINDING SCOPE-01 — The theoretical repository/hypergraph are not implemented in Engine 0.4.0

**Severity:** Scope clarification · **Status:** Explicitly disclosed.

The paper proposes a truth repository, truth hypergraph, hyperedges, meta-mappers and distributed nodes. The supplied engine implements a handful of data and semantic test paths; no shared truth repository, active hypergraph or general graph-cycle engine is present in this 0.4.0 package. This is not a hidden defect because the README explicitly discloses it. It does mean that the whitepaper's architecture must not be described as implemented or runtime-verified by this engine.

### FINDING SOURCE-REDIRECT-01 — The optional urllib fallback checks redirects only after following them

**Severity:** Low / defense-in-depth · **Status:** Open.

When `requests` is installed, redirects are disabled. If it is absent, the `urllib` fallback follows redirects by default and only then compares the final URL to the requested URL. This can contact the redirect target before rejecting the result. The current README limits queries to public terms and the host allowlist, so this is not a demonstrated data-exfiltration issue; nevertheless, redirects should be rejected before following or validated at each hop.

## 5. Whitepaper strengths and remaining implementation boundary

The whitepaper's central distinction between the truth repository (recording anchored entities/relations) and the truth hypergraph (mapping relationships between already anchored nodes) is coherent as a proposed architecture. It correctly states that a hyperedge requires anchored nodes, a defined relation template, a traceable anchoring path, compatible time windows and anti-circularity checks. This is a useful constraint against building relations from the mere co-existence of entities.

The paper also says external databases contain raw materials and are not themselves root nodes or validated Li. It describes add-only updates, historical versions, optional node updates and retained disagreements rather than overwriting conflicting local judgments. This is compatible with Ario's audit and non-destructive revision principles.

These remain theoretical requirements in the whitepaper. They should not be conflated with the actual scope of Engine 0.4.0.

## 6. Proposed Ario contribution: a bounded crosswalk into existing Ario structures

Ario should not create a second generic schema for concepts that its M0 and IRG design already covers. The useful task is to map VE outputs into existing Ario objects while preserving the distinction between **what the sentence could mean**, **what each interpretation refers to**, **what was observed**, **where evidence came from**, and **what a determination concludes**. The following is a crosswalk checklist, not a new schema or a frozen field contract:

### A. Original proposition → Ario Claim / historical reference

- Exact original text, language, submission time and submitter/source.
- Context window and surrounding quotation or discourse.
- Immutable reference to the original wording.

### B. Candidate parses → reviewable interpretation candidates

- One or more alternative interpretations, never silently collapsed into one.
- For each parse: parser type (`human`, `rule`, `LLM`), parser/version, timestamp, and any prompt or rule-set identifier.
- Explicit ambiguity state and the reason a parse was selected, rejected or left unresolved.

### C. Atomic assertion → scoped Claim/Assessment inputs

- Subject and object/argument roles, with candidate entity identities.
- Predicate/relation and relation arity.
- Quantifiers, polarity and negation scope.
- Modality, tense/aspect, temporal interval, spatial boundary and relevant domain.
- Presuppositions, conditions and dependencies.
- What evidence would support the atom, what would refute it, and what would not count either way.

### D. Grounding record → typed target and lineage references

- Candidate entity or relationship reference.
- Mapping from the text to that entity/relation and its domain.
- Time window and anchoring path.
- Unresolved identity/scope questions.
- Distinguish dictionary meaning or symbolic definition from Entity-domain anchoring.

### E. Evidence lineage → IRG-03 / IRG-04 records

- Raw artifact reference, publisher/observer, retrieval time, URI and digest.
- Original observation/event/dataset where known.
- `derived_from` and common-origin relationships.
- Method, instrument and coverage/limitations.
- Relevance to the exact atomic claim.
- Independence status and rationale; default `UNKNOWN`.

### F. Adjudication and revision → versioned Assessment / Audit Result

- The rule/specification version, domain and time window used.
- Intermediate results kept separate from final outputs.
- Reviewer and execution identity.
- Append-only revision history; prior outcomes remain inspectable.
- Explicit `UNKNOWN`, `HOLD` or not-applicable values rather than fabricated certainty.

Do not implement this crosswalk yet. First identify which VE concepts map exactly, which only partially map, and which have no Ario counterpart. In particular, `HasChain` / validated-Li inference must remain distinct from an admissible observation or source-independent Evidence item. No VE output status should be collapsed into one Ario verdict without an explicit, reviewed mapping. This approach avoids duplicating Ario's existing M0/IRG architecture.

## 7. Candidate controlled cases for a later frozen evaluation

Do not freeze these now. First settle the state mapping, the definition of a relevant external anchor, and the proposition-representation worksheet. After that, create and hash a small packet whose cases and expected adjudication rationales are sealed before either system evaluates them.

Recommended coverage:

1. A single clear positive physical observation with a bounded time and place.
2. A negative-existence claim with an explicitly exhaustive, bounded detection protocol.
3. An unsuccessful or incomplete search for an entity that must remain `UNKNOWN`.
4. A polysemous term where two plausible senses lead to different atomic claims.
5. A relation or metaphor that must not be inferred merely because both constituent entities exist.
6. A quoted or screen-displayed report that is not equivalent to the underlying real-world event.
7. Two publications derived from one original source, contrasted with genuinely independent observations.
8. A cycle with a relevant external anchor and a cycle with an unrelated external anchor.
9. A historical claim where existence time, observation time and judgment time differ.
10. An anchored claim with incomplete observation but a validated-Li chain, to test `Suspended` versus `Outside`.
11. A current role/office claim that distinguishes the role from a present individual occupying it.
12. A conflicting record set with different provenance lineages and time windows.

Author-supplied exploratory examples communicated separately should remain outside the frozen evaluation packet unless both sides agree on their exact wording, interpretations and expected criteria beforehand. This public review does not reproduce private correspondence.

## 8. Questions to return to Ping

1. Will he publish one canonical state-transition table that reconciles §4.2, §§7.5–7.6, Appendix A.5 and Appendix C, including `HasChain` and the status of `Logically invalid`?
2. In the engine, should all plausible dictionary senses be evaluated separately, or should a human explicitly select the intended sense before classification?
3. What makes an external anchor relevant to the specific dependency edge and claim, rather than merely an anchored node somewhere in the detected cycle?
4. What is the minimum operational protocol for an established negative-existence result, and how is incomplete coverage represented?
5. Can the Chinese source text confirm whether the English edition's terminology and apparent state-table inconsistency are present in the original, and can Ping identify the authoritative source revision/hash for the English translation?
6. Can a Windows test run or CI result be provided for the five semantic cases that currently fail on non-Windows?

## 9. Licensing and collaboration boundary

The Engine package states `AGPL-3.0-only`; the whitepaper identifies `CC BY-SA 4.0`. These are separate works and separate license conditions. Ario should not copy, vendor, modify, or integrate Engine code into its repository until the intended distribution/network-use model and license compatibility have been reviewed. A read-only conceptual comparison does not require code integration.

## 10. Recommended next sequence

1. Obtain Ping's answers to the six questions above and confirm the English/Chinese version-control metadata.
2. Build a field-by-field crosswalk from VE decomposition, anchors, source traces and statuses into existing Ario M0 / IRG-03 / IRG-04 structures; do not create a parallel generic schema.
3. Keep any author-supplied exploratory cases separate from the frozen comparison set.
4. Resolve provenance-lineage and independence semantics against existing Ario Issues #81 and #128 rather than duplicating their scope.
5. Only then freeze, hash and independently evaluate a small cross-framework test packet.
6. Re-run Engine 0.4.0 on Windows and Linux after a portable language-conversion fix, and report behavior by platform.

## 11. Final status

- `PACKAGE_HASH_MATCH`: PASS
- `PYTHON_COMPILE`: PASS
- `ENGINE_TESTS_LINUX`: 33 PASS / 5 FAIL
- `ENGINE_TESTS_LINUX_WITH_FIXTURE_CONVERSION_SHIM`: 38 PASS / 0 FAIL (diagnostic only; not a Windows run)
- `WHITEPAPER_LAYOUT_REVIEW`: PASS (visual scan; translation/theory not thereby validated)
- `STATE_MAPPING`: HOLD
- `SEMANTIC_DISAMBIGUATION`: HOLD
- `SOURCE_INDEPENDENCE`: UNKNOWN / NOT IMPLEMENTED
- `GENERAL_NEGATIVE_EXISTENCE_PROTOCOL`: HOLD
- `CYCLE_ANCHOR_RELEVANCE`: HOLD
- `ENGINE_HYPERGRAPH_IMPLEMENTATION`: NOT IMPLEMENTED IN 0.4.0
- `VE_SOURCE_OR_RUNTIME_CHANGES`: NONE
- `ARIO_SOURCE_OR_SCHEMA_CHANGES`: NONE
- `CODE_INTEGRATION`: NONE
- `GITHUB_DELIVERY_SCOPE`: DOCUMENTATION_ONLY_DRAFT_PR
- `TRUST_ACTIVATION`: NO_GO
- `PRODUCTION`: NO_GO
- `IMPLEMENTATION_AUTHORIZATION`: NOT GRANTED

This review is a read-only research assessment of the two supplied artifacts, prepared against the stated Ario baseline. The only proposed repository publication is this documentation artifact on a separate review branch; no Ario code, schema, architecture, governance, trust, or production path is changed. It is not a certification of VE, a reproduction of all claims in the whitepaper, or permission to implement or integrate the engine.