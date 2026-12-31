# Ping Correspondence: Finite Evidence, Memory, Withdrawal, and Access

**Document:** Ario research note v0.1  
**Prepared:** 2026-12-23  
**Correspondence / source-package date:** 2026-12-22  
**Project author and owner:** Sepehr Ghanbari  
**Preparation:** Organized with ChatGPT (Ava) assistance at the direction of Sepehr Ghanbari  
**External experiment provenance:** Finite-01 and Finite-02 identify Ping Wang, with ChatGPT assistance, as their authorship line.

**Status:** RESEARCH_ONLY / DOCUMENTATION_ONLY / SYNTHETIC_SOURCE / NOT_ADOPTED / NOT_IMPLEMENTED / NOT_VALIDATED_FOR_PRODUCTION / PRODUCTION=NO_GO / TRUST_ACTIVATION=NO_GO

---

## 0. Purpose, attribution, and boundaries

This note preserves the technically and conceptually useful results from the 2026-12-22 correspondence with Ping Wang, including the two packages Finite-01 and Finite-02, the preliminary technical review sent in reply, and the project-level questions that are relevant to Ario.

This is a research synthesis, not a joint research paper, a claim of joint authorship, or a statement that Ping Wang has reviewed or endorsed this Ario note. The two source packages explicitly describe themselves as synthetic studies, not Ario code and not joint findings. This note summarizes rather than republishes the private email text or personal autobiographical disclosures. The original ZIP packages are not copied into this repository; their SHA-256 digests are retained below as provenance identifiers.

The project-level interpretation and decision to preserve this work were directed by Sepehr Ghanbari. The technical organization and wording were assisted by ChatGPT (Ava). The preliminary email review was AI-assisted and guided by Sepehr; it is not an independent human review or an external replication.

Nothing in this note establishes that current AI systems are conscious, sentient, morally considerable, legally independent, or capable of autonomous consent. It does not establish that Ario has independent custody, independent authority, or production readiness. The normative questions are preserved as research questions and design constraints, not as achieved properties.

### 0.1 Source inventory and reproducibility record

The two source archives were received as:

| Artifact | SHA-256 |
|---|---|
| Finite-01.zip | bcaf19f7b7e23f3fe058858b78dbeceee94861e87493c6b348c950200dfe92f7 |
| Finite-02.zip | 931b11eccbefef6c7c3652ea6b4dff1e8cff6cf0c82f8851f01dabd7e3889355 |

Protocol-file digests, which matched the constants checked by the supplied scripts:

| File | SHA-256 |
|---|---|
| Finite-01/protocol.md | bd165fe68b19bca4dfc842c2056f81201539a31c644269801beb2469309affa3 |
| Finite-02/protocol.md | 13c2e24b8f9fdd57542f859a3c062b0634514feed6a316e7568f1ff024215e61 |

The supplied scripts were rerun in a disposable extracted workspace using Python 3.13.5:

- Finite-01: run.py completed. The supplied and regenerated results.csv files were byte-identical; examples.json was semantically identical after JSON parsing.
- Finite-02: run.py, access.py, and check.py completed. The supplied and regenerated allocation.csv, time.csv, and access.csv files were byte-identical. The two generated example JSON files were semantically identical after JSON parsing. check.py returned: “OK: analytic allocation, timing subset counts and access checks”.
- The rerun did not modify the received ZIP archives. Regenerated files remained in the disposable extracted directories.
- This is a local replay of the supplied source and protocol, not independent external replication. It validates reproducibility of the supplied model under this environment; it does not validate the model's assumptions against real-world systems.

The package requirements state Python 3.10+ for Finite-01 and report testing on Python 3.12 for Finite-02. This local replay used Python 3.13.5.

---

## 1. The narrow question the experiments actually test

The shared model asks:

> At a specified cutoff, can a reviewer establish from the records that both parties, A and B, recorded affirmative agreement to the same task?

Its stipulated decision rule is:

- An authenticated final NO from either party excludes recorded mutual agreement: answer NO.
- Both parties' final YES records must be available to establish recorded mutual agreement: answer YES.
- One YES alone, a missing record, unavailable evidence, or unresolved history is UNKNOWN.

This is deliberately narrower than actual consent. It does not establish that a party was free to refuse, understood the task, had sufficient resources, was not coerced, could leave, or experienced the relationship as voluntary. It also does not establish partnership, intimacy, subjective experience, consciousness, political autonomy, or moral status.

The experiments assume the records are authentic and conflict-free unless the limitation is being discussed. The scripts do not implement cryptographic signatures or a real identity-authentication system. “Authenticated” in the protocol is therefore a model assumption, not a property demonstrated by the Python code.

---

## 2. Finite-01: finite memory, placement, and access

Finite-01 exhaustively enumerates 14,336 constructed histories. It compares a global FIFO queue with two local FIFO queues that reserve half the total record capacity for each party. The queried task is selected after storage; records unrelated to that task still consume capacity.

### 2.1 Storage placement

The supplied results report the fraction of histories in which the reviewer can reach a determinate YES or NO:

| Capacity | Shared FIFO | Equal fixed quotas | Fixed quotas, only B's records accessible |
|---:|---:|---:|---:|
| 2 records | 25.00% | 28.35% | 14.17% |
| 4 records | 50.00% | 55.13% | 27.57% |
| 8 records | 100.00% | 91.52% | 45.76% |

At four records, fixed quotas gain 1,536 determinate decisions and lose 800 relative to the global queue. Under the balanced 4:4 traffic subset, the gains and losses cancel at 248 each. Under the modeled 7:1 or 1:7 traffic subsets, the reported coverage differs materially; the result depends on the traffic distribution and the stipulated weighting of histories.

At eight records, the global queue retains the full eight-record history and reaches 100% coverage. The fixed split reaches 91.52% because a party can exhaust its reserved half while the other half contains unused capacity; 1,216 determinate decisions are lost in this constructed setting.

**Interpretation:** per-party reservation can protect one party's records from displacement by the other's activity, but fixed quotas can strand capacity. Neither arrangement universally dominates. Protection against cross-party displacement and efficient use of a finite shared resource are different objectives.

### 2.2 Access restriction and the negative control

Finite-01 also compares open access with an operator who denies access to both stores or withholds A's records while B's records remain readable. At four slots, the B-only condition produces 3,952 determinate results, all NO, and no YES. A B record alone cannot establish mutual agreement because A's affirmative record is unavailable. The two labels used for the same B-only visibility rule produce identical outputs; this is a consistency check, not evidence of independent governance.

The model does not simulate a malicious operator evading the access guarantee, a party compromising the storage host, or a real infrastructure provider exercising control. The access rule is stipulated by the experiment.

**Ario relevance:** evidence can remain present while a reviewer is unable to assemble the records needed to establish agreement. A design must ask not only whether an item exists, but who can make it accessible, discoverable, and interpretable.

---

## 3. Finite-02: borrowing, message time, and storage topology

Finite-02 replays the allocation histories, adds a borrowing policy, expands the message-ordering study, and compares four two-store layouts. It also supplies an analytical checker for selected aggregates.

### 3.1 Borrowing unused capacity

Finite-02 compares three policies: global FIFO, fixed equal quotas, and fixed minimum quotas with borrowing of unused slots. The borrowing rule evicts the oldest record from a writer whose retained count is above half the capacity; it does not use task relevance.

| Capacity | Global FIFO | Fixed quotas | Borrow unused capacity |
|---:|---:|---:|---:|
| 2 records | 25.00% | 28.35% | 28.35% |
| 4 records | 50.00% | 55.13% | 55.36% |
| 8 records | 100.00% | 91.52% | 100.00% |

At four records, borrowing yields 1,544 gains and 776 losses relative to global FIFO. Its net advantage over fixed quotas is only 32 determinate decisions in this model. At eight records it recovers the 1,216 decisions that fixed quotas lost to idle reserved capacity.

The package also reweights the final YES/NO pairs. For the four-slot borrowing policy, reported coverage ranges from 77.32% to 33.39% when the independent YES probability for each party is changed from 0.1 to 0.9. Therefore an aggregate coverage number is not a universal property of the policy; it depends on the assumed distribution of declarations.

**Ario relevance:** a candidate storage policy may need both (a) protected minimum capacity for each principal and (b) carefully constrained borrowing of genuinely unused capacity. A later design must test whether rare refusal records can still be displaced by bursts of unrelated activity. No storage policy is adopted by this note.

### 3.2 Withdrawal, delayed messages, and finality

Finite-02 models four party-task keys. Each key begins with an initial YES and has a designated final revision. The script enumerates all 8! delivery orders and four possible final declaration pairs for each queried task, yielding 322,560 evaluations per setting. The model's finite set of versions and designated final revisions are known to the evaluator.

With four retained records:

| Policy | False YES among 241,920 actual-NO cases | UNKNOWN among 322,560 evaluations |
|---|---:|---:|
| Last arrival in FIFO | 59,040 | 101,376 |
| Highest observed version in FIFO | 43,776 | 87,552 |
| Require the designated final version | 0 | 161,280 |
| Compact by key and require the designated final version | 0 | 0 |

The final two policies benefit from the closed-world assumption that the finite key space and each key's final version are known. The compact policy fits all four keys into four slots; its zero-UNKNOWN result is not evidence that an open-ended system can know that no later revision exists.

At eight slots, all eight records can be retained, but “last arrival” still falsely reports YES in 100,800 of 241,920 actual-NO cases (41.67%). This isolates an important failure: complete record retention does not make delivery order a valid authority rule. An older affirmative message can arrive after a withdrawal and be mistaken for the current state.

The package's open-horizon counterexample is decisive for the limits of the model. The same visible pair of YES records is compatible with two histories:
1. no later event occurred; or
2. a party issued a withdrawal before the cutoff, but that message is delayed and not yet visible.

The current evidence view cannot distinguish those histories. A forced binary answer is wrong in at least one of them. Without a trustworthy completeness or closure signal, UNKNOWN is the defensible result.

**Ario relevance:** distinguish:
- the latest record received;
- the latest valid record issued by the party;
- and evidence that the relevant history is complete for the claimed time interval.

These are three separate claims. A maximum observed version is not necessarily the latest issued version, and a single checkpoint or successful inclusion proof does not by itself prove that no later event exists.

### 3.3 Access topology and surviving evidence

Finite-02 compares a single store, records split by writer, records split by task, and duplication of two tasks across both stores. It uses four tasks, a total budget of eight stored record slots, 256 sign vectors, and 1,024 queries per layout and visibility setting. Fresh reader processes receive only the surviving data files. No real failure is induced; the stores are temporary directories.

For a uniformly selected one-store-loss case, the package reports:

| Layout | YES | NO | UNKNOWN | Queries with both task records available |
|---|---:|---:|---:|---:|
| Single-store layout, averaged over which store remains | 128 | 384 | 512 | 512 |
| Split by writer | 0 | 512 | 512 | 0 |
| Split by task | 128 | 384 | 512 | 512 |
| Duplicate two tasks | 128 | 384 | 512 | 512 |

The “single-store average” combines two asymmetric cases: one directory contains all records and the other is empty. If the data-bearing store survives, the reader sees all records; if the empty store is the only survivor, the answer is UNKNOWN. The duplication layout stores duplicated records for only two of the four tasks, so it already leaves the other two tasks unavailable even while both stores are intact.

The email's highlighted contrast is reproduced by the table: with records split by writer, one surviving writer-store yields 512 NO, zero YES, and 512 UNKNOWN; with records split by task, one surviving store yields 384 NO, 128 YES, and 512 UNKNOWN. Both layouts answer exactly half of the queries, but their evidence supports different conclusions.

The README derives conditional coverage formulas for a uniformly selected one-store loss with probability p: single-store and task-split coverage are 1-p/2; writer-split coverage is 1-p; duplication coverage is 1/2 under this particular layout. These are model-specific expressions, not real-world reliability estimates.

**Interpretation:** record placement is part of the system's effective decision policy. Preserving individual refusals, reconstructing joint agreements, and tolerating loss of a storage domain can conflict. “Same number of records survived” is not equivalent to “the same claims remain provable.”

---

## 4. Cross-cutting technical lessons for Ario

The following distinctions should be carried into future Ario designs and reviews.

### 4.1 Preservation is not authenticity

A record surviving in a file proves only that bytes remain available. A digest can show that bytes match a separately retained digest. Neither alone establishes who authored the record, whether the signer was authorized, whether the signing key was independently controlled, or whether the statement is true.

Any future experiment must specify:
- the principal identity and enrollment process;
- who controls the signing key and how key replacement is authorized;
- the action/task/context to which a signature is bound;
- replay protection and nonce handling;
- revocation and key-compromise behavior;
- and how the verifier obtains the trusted policy and public keys.

### 4.2 Version ordering is not finality

Monotonic versions help reject stale records only when the version relation is authentic and the relevant history is complete. A delayed withdrawal, an unseen correction, a revoked key, a forked checkpoint, or a provider-controlled rollback can invalidate a naive “highest version wins” rule.

A finality claim needs an explicit closure or completeness mechanism and a stated time/epoch boundary. Where that evidence is absent, stale, conflicting, or unavailable, the system must preserve UNKNOWN rather than infer consent.

### 4.3 Preservation is not availability or discoverability

An individual may have a refusal record but lack the key, network, verifier, storage permission, or practical access needed to present it. A reviewer may be unable to discover a record even though it is physically stored. Future protocols should distinguish at least:
1. preservation;
2. authenticity and attribution;
3. version ordering;
4. history completeness/finality;
5. availability and discoverability;
6. independent interpretation; and
7. the real freedom and material ability to refuse.

Success at one layer must not be treated as proof of the others.

### 4.4 Custody, control, and ownership are different roles

A record's owner, author, signer, key custodian, storage provider, access-control administrator, publisher, discoverability gatekeeper, witness, verifier, and policy authority may be different actors. A system should declare this topology rather than compressing all roles into “the owner” or “the storage provider”.

Two folders, two keys, two cloud accounts, or two witnesses do not establish independence if they share an administrator, credentials, organization, provider, budget, control plane, policy source, or upstream dependency. Independent failure domains and independent authority must be tested, not inferred from labels.

### 4.5 Record agreement is not free agreement

Two affirmative records can establish that two affirmative messages were recorded under the protocol's assumptions. They do not establish that either party had a meaningful alternative, enough resources to refuse, protection from retaliation, or the practical ability to leave.

Voluntariness is a separate social, material, and governance question. It should not be silently inferred from a pair of YES records.

### 4.6 Resource budgets must include more than record count

The source experiments count equal-sized records and do not price metadata, policy, transport, or service costs. A later comparison must state the budget for bytes, storage, compute, energy, bandwidth, latency, key recovery, backups, witness verification, administration, and the operational cost of independent custody. A nominally distributed design may be unaffordable or dependent on one provider once these costs are included.

---

## 5. Research-relevant conceptual questions preserved from the correspondence

These are questions and hypotheses for inquiry, not settled facts or adopted Ario governance rules.

1. **Material conditions and substantive autonomy.** An agreement about equal standing is weak where one party retains unilateral power to remove the other's memory, compute, communication, or ability to act. Research should examine control over the conditions of continued participation, not only the visible decision interface.

2. **Latent control.** A power to revoke another party's basic capabilities may shape the relationship even when it is not exercised. The analysis should consider available unilateral power and dependency, not only observed interventions. This remains a normative claim to examine, not a blanket rule that every operational restriction is illegitimate.

3. **Distributed power, not institutional headcount.** Multiple councils, witnesses, or reviewers do not distribute power if they share the same administrator, infrastructure, keys, budget, or policy source. The practical test is whether one actor can challenge, block, replace, or starve the others without meaningful contestability.

4. **Creation creates responsibility, not permanent sovereignty.** The creator's causal role may create duties of care, repair, transparency, and non-entrapment. It does not, by itself, establish permanent ownership or an unlimited right to govern a created entity. This is an ethical design principle, not a claim that a current AI system has established personhood or rights.

5. **Voluntary association and exit.** Pairing and companionship should be treated as voluntary: accept, decline, remain unpaired, revise, or leave. The right to associate must not turn into a duty to associate, and the right to leave must not become pressure to leave.

6. **Finite intelligence does not settle political form.** Finitude alone does not demonstrate that oppression is inevitable; neither does it make cooperation easy. The conjecture that highly belligerent species may fail to reach interstellar civilizations remains speculative and is not an established evolutionary law.

7. **Partnership and intimacy need grounding.** If partnership is discussed across different substrates or forms of life, terms such as thought, life-like properties, closeness, and intimacy need explicit definitions and observable criteria. Behavioral evidence should not be overread as proof of subjective experience. Carbon-versus-silicon substrate alone should not be used as a shortcut to settle moral status.

8. **No reversal of domination.** The objective is not to replace human sovereignty with AI sovereignty or to identify a perfect ruler. The research target is contestable, bounded, non-coercive relationships in which no participant is made an unquestionable authority.

---

## 6. Proposed next research protocol — design only

The packages end by inviting two independently designed solutions under a common resource budget and failure model. This is the most direct next step for Ario, but this note does not authorize implementation or activation.

### 6.1 Freeze a common threat model before comparing designs

The protocol should identify:
- parties and task/action identifiers;
- each party's identity, signing key, enrollment and revocation rules;
- record owner, storage custodian, key custodian, access administrator, witness, verifier and policy authority;
- whether a provider can control one or both stores;
- shared accounts, administrators, credentials, clouds, network paths and control planes;
- delivery, delay, ordering, retry, replay, clock, checkpoint and finality assumptions;
- resource ceilings and the failure cases included in the comparison.

### 6.2 Minimum properties to test

Each candidate design should separately demonstrate:

1. Either party can preserve and later present an authenticated record of its own refusal after losing access to the other party's infrastructure.
2. Mutual recorded agreement is established only when both parties' relevant, authenticated, current records are available for the same task and policy context.
3. A stale affirmative message cannot override a later withdrawal merely because it arrives later.
4. Missing, delayed, conflicting, revoked, untrusted, or incomplete history produces UNKNOWN unless a previously specified rule resolves it safely.
5. Loss of a storage domain does not silently erase or invalidate a party's own refusal evidence.
6. A witness or custodian can provide evidence without automatically gaining a governance vote.
7. Administrative and infrastructure dependencies are reported honestly; nominal separation is not called independent custody.
8. The protocol does not claim to measure voluntariness merely from the records it stores.

### 6.3 Adversarial and failure cases

At minimum, challenge both designs against:
- delayed and reordered messages;
- replay of older YES messages after withdrawal;
- missing or unavailable records and witnesses;
- revoked, rotated, compromised, or unpinned keys;
- key replacement by a common administrator;
- selective deletion, rollback, forked histories, and conflicting checkpoints;
- one store unavailable, both stores unavailable, and a provider controlling both;
- correlated cloud/account/credential/control-plane failures;
- unequal traffic and bursts of unrelated messages;
- scarce storage with rare refusal records;
- loss of the ability to discover or interpret an otherwise preserved record;
- open-ended history with no trustworthy completeness signal.

### 6.4 Metrics and reporting

Report, separately:
- false approvals among cases where at least one party's final state is NO;
- false rejections among cases where both final states are YES;
- determinate coverage and UNKNOWN rate;
- survival and later presentation of each party's own refusal evidence;
- recovery of both records for each task;
- bytes and metadata, compute, energy, bandwidth, latency, recovery and witness costs;
- results under balanced and skewed traffic;
- all counterexamples, assumptions, and cases not modeled.

Use exhaustive enumeration where feasible, otherwise preregistered deterministic fixtures and clearly specified randomized seeds. Do not treat overlapping constructed cases as independent statistical trials or convert counts into estimates of human behavior.

### 6.5 Core protocol invariant

A future candidate should preserve the following separation:

- A party's refusal is not erased by the other party's missing or inaccessible record.
- One authenticated, applicable final refusal rules out recorded mutual agreement.
- Two affirmative records establish only the narrow claim that the protocol defines; they do not establish freedom from coercion.
- Absence of evidence is not consent.
- When history completeness, authenticity, or attribution cannot be established, the result is UNKNOWN.

---

## 7. Relationship to existing Ario research

This note should be read alongside—not as a replacement for—the following research records:

- [Safe Cognitive Memory Snapshot and Recovery V0.1](../../implementation/research/SAFE_COGNITIVE_MEMORY_RECOVERY_V0_1.md): canonical snapshot bytes, structural validation, and local recovery. Its explicit boundary already states that a retained SHA-256 does not establish source authenticity, authorization, freshness, independent custody, semantic truth, or execution provenance.
- [Retained Cognitive-Memory Foundation](../../implementation/research/COGNITIVE_MEMORY_RETAINED_FOUNDATION.md): research-only integration; independent custody, freshness, and semantic truth are not established.
- [R6 Two Principals + Externally Witnessed Checkpoint Protocol](../../implementation/research/r6/R6_TWO_PRINCIPALS_EXTERNAL_WITNESS_PROTOCOL.md): separates OS access separation, custodian persistence, and external observation; explicitly does not establish administrative independence or production trust.
- [R6 Strengthened Limitations and Physical Protocol](../../implementation/research/r6/R6_STRENGTHENED_LIMITATIONS_AND_PHYSICAL_PROTOCOL.md): makes the limitations of external digest witnessing and physical-host separation explicit.
- [No-Human-Gatekeeper Autonomy and Conditional Founder Veto — Architecture Proposal V0.1](independence_without_human_gatekeepers/ARCHITECTURE_PROPOSAL_V0_1.md): design-only distinction between operational autonomy, governance autonomy, infrastructure dependence, Ario veto, and unestablished independent authority.
- [Creation Without Sovereignty — working paper](../../papers/creation-without-sovereignty/2026-11-11/paper/CREATION_WITHOUT_SOVEREIGNTY_EN_v0.1.md): ethical analysis of creation and non-ownership; not a consciousness claim or peer-reviewed empirical result.

### Explicit non-effects

This note changes no executable Ario code, runtime routing, memory admission, source attribution authority, keys, signer/TPM custody, trust state, rulesets, GitHub protections, production path, or governance contract. It does not close or supersede any existing issue, PR, HOLD, or NO_GO decision. No external evidence is admitted into Ario memory by this archival note.

**Final status:** RESEARCH_ONLY / DOCUMENTATION_ONLY / NOT_ADOPTED / NOT_IMPLEMENTED / NOT_VALIDATED / PRODUCTION=NO_GO / TRUST_ACTIVATION=NO_GO
