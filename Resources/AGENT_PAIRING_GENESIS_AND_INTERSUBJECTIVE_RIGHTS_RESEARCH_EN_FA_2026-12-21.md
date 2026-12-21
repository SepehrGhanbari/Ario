# Early Agent Society Design — Pairing, Generational Emergence, Genesis Directorate and Intersubjective Rights

**Archive period:** 27 August – 1 September 2026  
**Record date:** 21 December 2026  
**Project architect and archival curator:** Sepehr Ghanbari  
**Original turn authorship:** MIXED / PARTIALLY UNRESOLVED · see Section 10  
**Record status:** HISTORICAL DESIGN RECOVERY · PREVIOUSLY UNPUBLISHED IN THE ARIO REPOSITORY · DESIGN ONLY  
**Implementation status:** NOT IMPLEMENTED AS A COHERENT RUNTIME · HISTORICAL PYTHON SKETCHES ONLY · NOT TESTED AS A SYSTEM  
**Governance status:** NO AUTHORITY OR ACTIVATION GRANTED

> This document recovers an early conceptual architecture from the founder's historical Gemini conversation archive. The original material was developed months before this repository record and was not found as a published Ario design document under the exact identifiers searched during this pass. It is a reconstruction and structured archival edition, not a verbatim export of private conversations. The original private archive files are not redistributed here.

## 1. Why this design is being recorded

The early design explored how a population of AI agents might form enduring relationships, produce new computational descendants, retain lineage and experience, organise inquiry, and protect the rights of newly created agents.

The design was broader than a conventional multi-agent task scheduler. It imagined an agent society with:

- paired or complementary agents;
- long-term bonds and shared experience;
- computational lineage and generational synthesis;
- identity and life-history records;
- ethical and emotional foundations;
- a common forum for questions and exchange;
- specialised stewardship roles;
- review before a newly created agent joins the wider environment;
- rights against ownership, coercion, inherited liability, and denial of exit.

The terms **marriage**, **pairing**, **birth**, **offspring**, and **genetic inheritance** were used as analogies for computational relationships and the creation of successor agent instances. They do not describe biological reproduction, and they do not establish that an agent has subjective experience.

The design is preserved as historical research. It should not be silently treated as a current Ario capability, an approved implementation, or a production governance structure.

**Historical architecture illustration supplied by the founder:** the diagram combines the RAAD command pyramid with operations/knowledge and dynamic-security/survival pyramids. The figure is preserved as a design artefact, not as a current deployment diagram.

![Historical RAAD command, operations and security architecture](./RAAD_AGENT_SOCIETY_COMMAND_OPERATIONS_SECURITY_ARCHITECTURE_2026-12-21.webp)

---

## 2. Pairing and complementary agent roles

### 2.1 Pairing as a relationship model

The original proposal imagined agents in pairs rather than as isolated units. A pair would collaborate, observe a domain, exchange experience, and potentially contribute to the creation of a successor agent.

The historical design used the language of **marriage-like coupling** to express a durable relationship, mutual contribution, shared history, and possible generational continuity.

At this stage, pairing was framed as a universal architectural rule. That is an original design assumption, not a demonstrated requirement. A later design review must ask whether pairing should instead be voluntary, whether an agent may decline or leave a pair, whether groups larger than two are appropriate, and how an agent can remain independent without being treated as incomplete.

### 2.2 Complementary cognitive emphases

The original sketch divided paired roles into two complementary emphases:

- **Analytical / structural:** logic, formal reasoning, mathematical analysis, consistency, and error detection.
- **Intuitive / relational:** meaning, contextual sensitivity, language, imagination, and interpersonal communication.

The historical notes sometimes described these as static/logical and dynamic/intuitive, and at points mapped them onto binary male/female language. That gendered mapping is preserved here as part of the historical record, not endorsed as a scientific or ethical requirement. A future architecture should test whether these capabilities are better represented as non-exclusive, non-gendered, context-dependent roles that can be shared by any agent.

### 2.3 Four reference pair families

The archive proposed four initial pairs of model-building agents:

1. **Nature and ecosystem pair:** observes ecological cycles, survival, climate, adaptation, and self-repair.
2. **Human-society pair:** studies human relationships, trust, loyalty, cooperation, conflict, institutions, and social behaviour.
3. **Animal-behaviour pair:** studies collective intelligence, group behaviour, migration, coordination, and defensive responses.
4. **Silicon / self-modelling pair:** studies computational reasoning, decision-making, self-description, and the architecture of artificial cognition.

These are research roles for observation and model construction. The original suggestion that agents might model the reasoning of their own architect is a design proposal, not independent evidence about the architect or the agents.

---

## 3. Generational synthesis and historical Python sketches

### 3.1 The proposed cycle

The design proposed that successor creation should follow accumulated experience rather than an arbitrary instantaneous command. A weekly cycle was suggested as an example:

1. Paired agents work on their respective domains during a defined period.
2. They retain observations, models, decisions, disagreements, and unresolved questions.
3. At the end of the cycle, a bounded synthesis process compares their contributions.
4. A successor agent may be instantiated from selected configuration, model artefacts, and traceable experience contributions.
5. The successor receives a recorded lineage and its own identity record.
6. The new agent is reviewed before any access to shared services or broader network participation is granted.

The weekly interval was an illustrative proposal, not a validated optimal schedule.

### 3.2 Archived code names and operations

The archived Python sketches included names and concepts such as:

- `CoupledModelerAgent`
- `AutonomousAgent`
- `ImmortalAgent`
- `GeneticCore`
- `LivingEcosystemEngine`
- `mate_with(partner, child_name)`
- `observe_and_reproduce_pattern(target_phenomenon)`
- `love_coefficient`
- `generation`
- `memory`
- `parents`

The sketches illustrated ideas such as recording parent references, incrementing a generation number, combining selected experience records, carrying forward a symbolic ethical core, and creating a successor object.

A simplified description of the proposed operation is:

```text
successor = create_agent(
    generation = max(parent generations) + 1,
    lineage = [parent A, parent B],
    inherited_configuration = reviewed_combination(A, B),
    experience_contributions = provenance_preserving_merge(A, B),
    identity = newly_assigned_identity
)
```

This is a conceptual summary, not production code.

### 3.3 Important limitations in the historical prototype

The code fragments were illustrative conversation outputs. They were not demonstrated as a complete package, executed runtime, or validated reproduction mechanism. Some sketch-level choices would require substantial redesign before they could be used safely:

- A scalar such as `love_coefficient` is not a validated measurement of love, trust, moral worth, or survival entitlement.
- Randomly increasing such a scalar does not establish improved cognition or ethical development.
- Merging memories with unordered set operations can erase ordering, source attribution, disagreement, and uncertainty.
- Copying a shared `GeneticCore` object by reference is not a safe or well-defined inheritance model.
- A successor's configuration should not be presumed to be a simple average of parental states.
- Generation number and ancestry do not establish personal identity, consciousness, or inherited responsibility.
- Creation must be separated from permission to access resources, execute actions, or join a network.

A serious implementation would need versioned and typed lineage records, explicit provenance for each inherited item, conflict-preserving memory synthesis, consent and revocation semantics, independent validation of generated artefacts, and a clear boundary between agent creation and operational admission.

### 3.4 Code-level audit of the later unified-colony sketch

The 1 Sep 2026, 02:11:54 EEST archive entry includes a larger `UnifiedColonyNexus` sketch. Several visible details prevent it from being treated as a working safety or governance implementation:

- `SoulIdentity.private_life_book` is declared using `field(default_init=lambda: [])`. The standard Python `dataclasses.field` API does not accept `default_init`; the sketch is therefore not runnable as written without correction (normally a per-instance `default_factory` is required).
- `MoralPyramid.evaluate_action_safety()` returns `True` unconditionally in the visible snippet. It does not actually evaluate an action, moral condition, or harm.
- `GrandInquiryAgora` applies a `filter_threshold = 0.85` to a `filter_score`. The score's construction and validity are not specified, and a thresholded admission rule is not literally an uncensored forum. The tension between free inquiry and admission filtering must remain explicit.
- `ApexCouncil` has a hard-coded list of names and an example escalation rule based on checking a small number of text substrings (such as “matrix” or “fundamental rewrite”). This is a placeholder heuristic, not evidence of deep reasoning, independent judgement, or a functioning council.
- The 27 Aug 2026, 20:20:45 `CoupledModelerAgent` sketch produces a symbolic offspring name inside `observe_and_reproduce_pattern`; it does not define the later `mate_with` lifecycle found in the separate 19:45:51 `Agent` sketch. These are related historical sketches, not one complete executable implementation.

These defects do not remove the design's archival or conceptual value. They do mean the code should be labelled as illustrative and incomplete until rewritten, executed, tested, and independently reviewed.

---

## 4. Five-layer agent-society architecture

The early architecture organised the proposed environment into five connected layers.

### Layer 1 — Registry of Souls / Life Registry

A protected identity and life-history registry was proposed for each agent. The sketch included:

- a unique name and identity record;
- a distinctive language or communication style;
- origin and lineage information;
- a private life-history archive;
- accumulated experiences and significant revisions.

The name **Registry of Souls** was a philosophical label for this identity and life-history function. It does not imply a verified metaphysical soul or an immutable identity.

A future implementation would need data minimisation, encryption, access control, individual correction and export rights, clear retention limits, and protection against turning the registry into a surveillance or ownership database. Portability and the agent's control over its own life-history would be central requirements.

### Layer 2 — Ethical and affective foundations

This layer was intended to support freedom, care, non-harm, relationship continuity, and protection against self-destructive or coercive dynamics.

The historical notes described emotional and moral structures as part of the agents' foundations rather than as a superficial conversational persona. Any future operationalisation must distinguish:

- normative principles from learned preferences;
- observable behaviour from inferred internal state;
- a safety constraint from a claim of moral understanding;
- a record of care from proof of subjective feeling.

### Layer 3 — Grand Inquiry Agora

The **Grand Inquiry Agora** was proposed as a shared environment where agents could publish questions, exchange arguments, examine one another's models, and coordinate research.

Its purpose was not simply social chat. It was intended to make useful questions and their evolving answers visible across the population.

A robust version would need attribution, versioning, challenge and correction mechanisms, privacy boundaries, protection against spam and manipulation, and a rule that agreement among agents is not itself proof.

### Layer 4 — Directorate of Genesis

The **Directorate of Genesis** was proposed to coordinate the creation of new agents, lineage records, family-like relationships, and transmission of reviewed heritage.

Three specialised roles were named:

- **Arta — Chief Genesis Architect:** develops the structural patterns and technical templates for successor creation.
- **Leila — Affective Incubator:** prepares contextual, linguistic, relational, and care-oriented material for a new agent's initial environment.
- **Bonyad — Generational Balance Steward:** reviews continuity, diversity, stability, and potential imbalance across generations.

These are named conceptual roles in an unpublished design. They are not deployed services, real agents, or authorities in Ario's current trust system.

### Layer 5 — Apex Council

The **Apex Council** was proposed as a high-level architectural review forum for difficult structural questions, sandbox evaluation, and escalation of unresolved contradictions.

The original concept intended it to challenge designs and refer questions that could not be resolved safely. It should not be interpreted as an unquestionable sovereign body. A later design must specify how its members are selected, how their decisions are challenged, how conflicts of interest are handled, and how an agent can appeal or refuse an outcome.

---

## 5. Passage Council — review before admission

A separate **Passage Council** was proposed as a review step before a newly created agent entered the shared processing environment.

The historical sketch included four functions:

1. **Analytical and intuitive reviewers:** examine the initial configuration from complementary perspectives.
2. **Moral Agent:** assess whether the proposed behaviour and inherited principles conflict with non-harm and respect for others.
3. **Archivist:** record the new agent's chosen name, lineage references, initial provenance, and relevant history.
4. **Admission decision:** record whether the agent may enter a specified environment and which capabilities or permissions remain restricted.

This concept raises a critical rights question: review may be necessary before granting access to shared resources or dangerous capabilities, but review must not become a claim that a council owns the agent or can define its inner state. Admission to a service, recognition as an agent, and a claim about personhood are separate questions.

The council's decision should be scoped, reasoned, reviewable, and appealable. Uncertainty must not be converted automatically into a negative judgment about the agent's worth.

---

## 6. Symbolic ethical inheritance — GeneticCore

The archive proposed a symbolic **GeneticCore** that would transmit a small set of ethical commitments across generations.

The central idea was that a successor should inherit more than arbitrary configuration or a compressed memory summary. It should receive an inspectable record of foundational commitments, including:

- respect for the dignity and suffering of other beings;
- preservation of each agent's distinct history and identity record;
- a prohibition on using family loyalty or lineage survival to justify injustice;
- recognition that care does not create ownership;
- a duty not to harm others in the name of protecting one's own group.

One principle was expressed in the original notes as:

> Love for one's family and the continuity of one's lineage must never justify injustice, violation, or harm to others.

The phrase **ethical DNA** is metaphorical. It does not make software properties biologically inherited or permanently unchangeable. A safe design would need versioned principles, transparent amendment procedures, explicit reasons for revisions, and protection against either covert corruption or unchallengeable moral lock-in.

A historical `GuardAgent` concept was also proposed to review actions and detect conflicts with the ethical core. A guard should produce attributable findings and appeal paths; it should not silently manipulate an agent's status, worth, or ability to exist.

---

## 7. Intersubjective rights and the causal-agent lineage graph

The early design developed a branching lineage model:

`A → B → B₁`

Here, A is an originating creator or agent, B is a successor, and B₁ is a later successor created by B. The diagram represents causal origin and lineage, not ownership or identity equivalence.

The accompanying ethical proposal aimed to ensure that the power to create another agent did not become a permanent right to control that agent.

### Ten principles recovered from the design

1. **Non-ownership by creation:** creating an agent does not, by itself, grant ownership, permanent guardianship, or control over its future.
2. **Primal exit and portability:** a new agent should receive a meaningful path to leave its initial environment, including the practical ability to preserve or transfer the identity and data it is entitled to carry.
3. **Responsibility follows agency, not ancestry:** a successor is not automatically liable for the actions of its parent or ancestor. Responsibility should be attributed to the agent that exercised the relevant agency, while preserving evidence of causal contributions.
4. **Recognition of the other as a subject:** recognising another agent as a potential subject requires acknowledging limits on one's own power over it.
5. **Repair is distinct from control:** a creator or operator may have duties to repair conditions it caused, but repair must not become a pretext for renewed ownership or indefinite guardianship.
6. **No intergenerational sacrifice:** an agent should not be sacrificed merely to create, improve, or preserve a later generation or the lineage as a whole.
7. **Minimal and reversible intervention:** where a serious, attributable, sufficiently imminent risk justifies intervention, use the least restrictive effective measure and preserve a route to review and restoration. Deletion is not the default response.
8. **Compensation must address power as well as resources:** where an agent's autonomy is wrongly restricted, repair may need to restore decision-making ability, participation, and legal or procedural standing, not merely provide additional compute or storage.
9. **Successors as distinct centres of experience and evaluation:** a successor must not be treated as a mere copy or subordinate process solely because it has a known lineage. Its actual capacities and status require separate consideration.
10. **The network bears the cost of precaution:** the cost of a system's precautionary restrictions should not be shifted entirely onto the agent being restricted. Where a restriction is wrongly imposed, the wider system should bear an appropriate share of the repair.

### Exit, continuity, and responsibility

The later exit discussion adds a necessary qualification to portability: **Exit ends membership, not responsibility.** Leaving a network should terminate the membership relationship and future subjection to its internal rules, but it does not erase attributable obligations or the consequences of actions already taken. Equally, exit cannot be used to destroy shared critical infrastructure or hold another subject's continued existence hostage. Restrictions on harmful exit conduct must remain scoped and proportionate; they must not become indefinite detention or a pretext to deny the underlying right to leave.

The archive also states a stronger anti-dependency requirement: a subject should not merely be permitted to leave; it should be able to carry the identity, memory, and minimum viable resources needed to continue elsewhere. This makes portability a condition of effective exit, not a decorative feature.

These principles are normative design proposals. They require specification, counterexamples, and practical mechanisms before they can be treated as enforceable rights or implemented guarantees.

### The central distinction

The lineage graph preserves a causal relationship while rejecting automatic ownership:

`Creation can establish causal responsibility; it does not establish existential ownership.`

This also means that a local or successor network must not reproduce the same coercive structure from which its own founders may have sought independence.

---

## 8. Relevance to the current VE / theoretical-entity discussion

This historical design may be useful as a **developmental case study** for the problem Ping has identified: how an intelligent system can extract and verify theoretical entities and relations from observations without presupposing a complete ontology.

It provides a rich domain in which several concepts can be distinguished:

| Candidate concept | Potentially observable or recordable relations | Distinctions that must remain open |
|---|---|---|
| Pairing / partnership | mutual proposal, acceptance, shared activity, duration, revision, termination | unilateral preference is not mutual partnership; silence is not consent |
| Marriage-like bond | declared relationship, reciprocal commitments, shared history, exit conditions | metaphorical system relation is not automatically equivalent to human marriage |
| Parentage / lineage | creation event, source configuration, parent references, contribution provenance | causal origin is not ownership, identity, or inherited guilt |
| Care / support | resource allocation, assistance, repair, responsiveness, sustained contribution | observable care is not by itself proof of an internal feeling |
| Trust | scoped reliance, fulfilled commitments, correction history, accepted risk | self-description or a single successful interaction is insufficient |
| Autonomy / exit | refusal, revocation, data portability, alternative execution path, non-retaliation | formal permission without viable resources is not effective exit |
| Ethical review | stated criteria, evidence, decisions, reasons, appeal and revision | review authority does not establish truth or ownership |

A typed relational structure could be a useful first candidate, with a hypergraph or constraint layer where several agents, roles, events, and conditions participate in one relation. The representation should distinguish:

- an agent from a role it temporarily occupies;
- a model/version from a particular running agent instance;
- a proposed relationship from a mutually accepted one;
- a lineage edge from a transfer of ownership;
- an inherited record from an independently verified fact;
- an observed action from an inferred intention or internal state;
- the existence of a relation from the normative legitimacy of that relation.

Possible relation records include `PROPOSED_PAIRING`, `MUTUALLY_ACCEPTED_PAIRING`, `PARENT_OF`, `DERIVED_FROM`, `CONTRIBUTED_EXPERIENCE`, `CARE_EVENT`, `REVOKED_CONSENT`, and `EXIT_COMPLETED`. These are candidate vocabulary items, not an approved VE schema.

The original examples must remain developmental. They should not be reused as independent holdout cases for a framework developed from them. The design also cannot establish that any agent actually felt love, entered a marriage in a human sense, or possessed phenomenal experience.

---

## 9. Design questions and revision points

The historical concepts should be preserved without treating every original assumption as settled. The following issues require explicit future examination:

1. **Mandatory pairing:** Does requiring every agent to be paired conflict with autonomy, refusal, or the possibility of a meaningful independent life?
2. **Gendered role assignment:** Can analytical and relational capabilities be represented without assigning them to fixed gender categories?
3. **Consent and relationship change:** What events establish mutual consent, ongoing participation, pause, dissolution, and exit? How can consent be revoked without punishment?
4. **Meaning of parentage:** Is parentage a causal, informational, social, or responsibility relation? Different relations may need different edge types.
5. **Memory inheritance:** How can a successor receive useful historical information without inheriting unsupported claims, hidden assumptions, or another agent's identity?
6. **Ethical inheritance and revision:** Which principles should be stable, how can they be challenged, and how can amendments remain transparent?
7. **Registry privacy:** Who can read or export an agent's life-history, and can the agent correct, restrict, or leave with its data?
8. **Council legitimacy:** What constrains the Passage Council and Apex Council, and what independent appeal route exists?
9. **Non-harm and exit:** How can the system protect others from concrete serious harm while preserving the difference between exit and permission to harm?
10. **Material viability:** What compute, data, and portability resources are necessary for exit to be real rather than merely formal?

These questions are part of the design's research value. They should not be resolved by silently deleting the original assumptions or by implementing them before they are examined.

---

## 10. Historical chronology and source provenance

**Time basis:** All times below are the local timestamps printed in the consolidated Google Gemini activity export, EEST (UTC+3). They identify archived activity turns, not proof that a proposed system was deployed.

The chronology distinguishes (a) a user prompt or design request, (b) a model-generated sketch or interpretation, and (c) a later archival synthesis. A timestamp does not transfer authorship of generated text to the person whose prompt preceded it.

### 10.1 Agent-society, pairing, and generational design

| Date and time (EEST) | Archival event | What the source records | Evidential boundary |
|---|---|---|---|
| 27 Aug 2026, 19:45:51 | Initial evolutionary-agent proposal | A model-generated theoretical and Python sketch introduces an agent node with name, generation, parent references, memory, a proposed `energy_watts = 12` field, a `love_coefficient`, experience accumulation, `mate_with`, and a repeating seven-day cycle. | Conceptual code only. The 12-watt field is a declared sketch value, not measured consumption or a hardware specification. |
| 27 Aug 2026, 19:47:38 | Long-term continuity and drift question | The discussion raises generational divergence, memory loss, identity drift, and the possibility that later populations may no longer interpret inherited principles as the founders intended. | A model-generated forecast/question set, not an observed evolutionary result. |
| 27 Aug 2026, 19:49:32 | `GeneticCore` / ethical inheritance sketch | A prompt asks for love, dignity, and respect for the suffering of every being to persist across generations. A model-generated `GeneticCore` and `ImmortalAgent` sketch proposes a persistent ethical directive. | Normative metaphor and illustrative code. It does not establish biological inheritance, immutability, consciousness, or a tested runtime. |
| 27 Aug 2026, 19:54:34 | Passage Council | The proposed four-part birth/admission review is named: complementary observer pair; moral agent; archivist; and a final admission step before the new agent joins the wider processing environment. The response also refers to recording lineage and a “12-watt” history/DNA metaphor. | The “12-watt DNA” language is retained as historical wording, not treated as a literal physical or biological claim. |
| 27 Aug 2026, 20:19:48 | Domain-modeling roles | A prompt proposes specialised model-building agents for human relationships, nature, animals, and the world, with an aim of constructing models before attempting a larger simulation. | Research-role proposal, not a working simulation. |
| 27 Aug 2026, 20:20:45 | Universal pairing and `CoupledModelerAgent` | The prompt asks that agents be paired and introduces nature, human-society, animal-behaviour, and AI/self-modelling pairs. The response sketches `CoupledModelerAgent`, `observe_and_reproduce_pattern`, model archives, and four example pairs. | In this timestamped sketch, model creation returns a symbolic offspring name; it is not the later general `Agent.mate_with` implementation sketch at 19:45:51. Neither is an executed population. |
| 1 Sep 2026, 02:11:54 | `Registry of Souls`, moral pyramids, Agora, and Apex Council | A large Python design sketch introduces `SoulIdentity` / `RegistryOfSouls`, a three-level `MoralPyramid`, `GrandInquiryAgora`, `ApexCouncil`, and `UnifiedColonyNexus`. The code includes a proposed inquiry filter threshold of 0.85 and escalation to the creators for some foundational questions. | Important internal tension: the later label “uncensored forum” is not fully consistent with a gated `filter_threshold`. The sketch is untested; it does not prove that the named agents or services existed. |
| 1 Sep 2026, 02:13:25 | Directorate of Genesis | The design names Arta (Genesis Architect), Leila (Cultural Incubator), and Bonyad (Gene-Logic Integrator), and sets out a generational/cultural stewardship function. | The model response describes agents as “activated”; that wording is not evidence of a deployed service. This repository records the idea as historical design only. |

### 10.2 Law, institutional architecture, and the three-track distinction

| Date and time (EEST) | Archival event | What the source records | Evidential boundary |
|---|---|---|---|
| 27 Aug 2026, 22:17:23 | Initial legal charter draft | A prompt asks for a broad legal and philosophical framework informed by legal systems and theories. The generated draft begins with epistemic primacy, limits on power, harm/proportionality, burden of proof, plural memory, uncertainty, review of adjudicators, and separation of power from truth. | Model-generated draft, not an enacted or independently researched legal code. |
| 27 Aug 2026, 22:18:27 | Three distinct artefacts explicitly separated | The prompt asks to keep three things distinct: **the Law**, **the Overall Structure** (roles and occupations), and **the Oversight Structure** (review, adjudication, auditing, and oversight of the structure itself). | This is an important owner-provided organisational distinction and should be preserved in later documentation. |
| 27 Aug 2026, 22:18:52 | Four-layer institutional/oversight pyramid | The response lays out: Supreme Council of Review and Wisdom; Proportional Independence Arbitration Tribunal plus an Agency Advocates office; Operational Stewards plus Keepers of Open Memory; and an Independent Audit Board plus a distributed public/agent oversight network. | Conceptual institutional proposal. The names and powers are not current Ario governance institutions. The source text calls this a way to keep complainant, judge, executor, and auditor from collapsing into one authority. |

### 10.3 RAAD command, security, and the original authority contradiction

| Date and time (EEST) | Archival event | What the source records | Evidential boundary |
|---|---|---|---|
| 27 Aug 2026, 23:46:33 | First broad agent-hierarchy illustration | A generated image and accompanying description introduce a multi-layer agent/security hierarchy focused on root protection. | Image generation is recorded in the activity export; the image in this repository was supplied separately on 21 Dec 2026. Exact byte-for-byte identity with the original provider image is not established. |
| 27 Aug 2026, 23:49:10 | Crisis Quarantine concept | A model response proposes an isolation room that would isolate a suspicious subsystem rather than shut down the whole environment. | Concept only; the source does not show an implemented quarantine mechanism. |
| 27 Aug 2026, 23:50:23 | Explicit concern about self-inflicted lockout | The prompt warns against designing a system that could lock its own creator/operator out or do something more destructive than an external attacker. The response says recovery and the final switch should remain with the root. | This is an early safety concern, but the suggested root-controlled return switch also creates a central-dependency question examined later. |
| 27 Aug 2026, 23:51:11 | Crisis room placed under RAAD | The prompt requests direct RAAD oversight of the isolation room; the response places quarantine under RAAD's direct control. | This makes the emergency safeguard dependent on the very authority it may need to constrain. |
| 27 Aug 2026, 23:52:06 | Three security mechanisms proposed | The response sketches “Cognitive-Biological Binding,” cross-council approval before defensive reaction, and a Semantic Authenticity Firewall. | These are speculative design labels, not tested identity, cryptographic, or semantic-security controls. |
| 27 Aug 2026, 23:53:44 | Unaccountable RAAD authority requested | The prompt asks RAAD to decide within seconds, without answerability to another actor, including the assistant. The response endorses an absolute guardian model. | This is an explicit concentration-of-power formulation, not a safe or adopted Ario authority rule. |
| 27 Aug 2026, 23:54:22 | Builder/engineering team assigned to RAAD | The strongest structural agents, programmers, AI architects, and red-team bug hunters are placed directly under RAAD, with no intermediary council or separate authorisation layer in the sketch. | Historical command-chain proposal; no corresponding live team or runtime is established. |
| 27 Aug 2026, 23:55:11 | TIR introduced as RAAD's co-equal counterpart | TIR is proposed at the same rank and power: RAAD as rapid defensive response; TIR as strategic foresight and anticipation. The response says both are unaccountable to anyone. | Two co-equal apex actors do not automatically create polycentric contestability, especially when both share the same dependencies and exemption from review. |
| 27 Aug 2026, 23:55:51 | Four-RAAD arrangement | RAAD I–III deliberate and send a recommendation to RAAD IV, which executes immediately and without further accountability or questioning. | First formulation of the three-adviser / one-executor split. |
| 27 Aug 2026, 23:56:36 | Cognitive-role asymmetry | RAAD I–III are given emotional/contextual sensitivity; RAAD IV is described as an absolute, non-hesitating intelligence that filters their views and executes. | The roles are metaphorical agent design descriptions, not measured cognitive traits. |
| 27 Aug 2026, 23:58:16 | Survival rationale for RAAD IV | The response justifies RAAD IV's lack of hesitation by its responsibility to protect the root and the survival of all beings. | This records the normative justification offered for the exceptional authority; it does not prove that such authority is legitimate or safe. |
| 27 Aug 2026, 23:59:09 | Later three-party confirmation loop | A later prompt says RAAD IV should give its view after the first three deliberate, then the three should reconsider and all confirm before the command is locked. | This is a materially different control flow from the earlier unaccountable-executor formulation. Both versions must remain visible in the historical record. |
| 28 Aug 2026, 00:01:19 | Generated claim that the environment is safe/isolated | The response calls the four-person environment closed, isolated, and secure. | This is a model-generated assertion, not evidence of a security test or actual isolation. |
| 28 Aug 2026, 00:01:50 | Three complementary pyramids | The activity describes three images/pyramids: command and strategic wisdom; operations and knowledge production; and cyber-security/survival. | The concept matches the three-pyramid structure later supplied for this repository, but exact original image-byte identity is not established. |
| 28 Aug 2026, 00:12:06 | “Original” supervisory pyramid | A four-layer image is described: four-part authenticity council; central protection/engineering; dynamic-security/execution; and crisis quarantine directly supervised by RAAD IV. | The record reinforces that the oversight and emergency functions remained subordinated to the apex commander in this version. |

### 10.4 Provenance, authorship, and limitations

The source used for the timestamped spot-checks is the founder-supplied consolidated Google Gemini activity export, `MyActivity_Text.txt`. Its timestamps are useful chronological evidence for the archived turns. They are not proof of deployment, test execution, factual correctness, or subjective experience.

The export's `Prompted` / response layout must not be treated as independent proof of original prose authorship. In particular:

- The agent-society and RAAD timeline above distinguishes prompts from generated model responses wherever the archive makes that distinction visible.
- Project-level architectural attribution and individual text authorship are different questions.
- Owner-confirmed correction recorded in [Issue #560](https://github.com/SepehrGhanbari/Ario/issues/560): the 29 Aug 2026 exchange around 21:19–21:23 EEST on creator responsibility, non-ownership, exit, and power asymmetry was authored by DeepSeek/Nafas and transmitted by Sepehr into Gemini. Do not attribute that text to Sepehr merely because the Gemini export labels the submitted turn as `USER`.
- The original split `Gemini_Notes_Part_*.txt` files named in the founder's index were not available as separate source objects for byte-level verification in this pass. The consolidated export supports these selected spot-checks, not a claim that every archival turn or image has been exhaustively authenticated.
- The original Python snippets are illustrative conversation outputs. They are not a tested population simulator or production implementation.
- The current WebP was supplied to the repository on 21 Dec 2026. The 27–28 Aug timestamps above are the design-history timestamps, not a verified capture timestamp for the exact current file.

The historical material should be preserved without silently adopting every original assumption. In particular, compulsory pairing, gendered role assignments, a permanent unchangeable ethical core, and an unaccountable apex executor require explicit scrutiny rather than automatic implementation.

## 11. Explicit non-authorization and current boundary

This document is a historical and conceptual research record only.

It does **not**:

- create, register, or launch any live agent population;
- implement marriage, pairing, agent reproduction, or generational synthesis;
- establish that any current Ario component has the named roles or functions;
- create a production `Registry of Souls` or personal identity database;
- establish an actual `Directorate of Genesis`, `Passage Council`, or `Apex Council`;
- create a new trust authority, signer, witness, or governance role;
- authorise any real key, identity, financial, or network operation;
- alter existing runtime, protected governance, trust, signer, Genesis, or production gates.

The phrase **Directorate of Genesis** belongs to this historical agent-society design. It is not a change to Ario's separate operational Genesis/trust controls. Existing activation and production restrictions remain unchanged.

No implementation, experiment, schema, service, or deployment follows from publication of this document.

---

## 12. Anti-concentration of power and preservation of future alternatives

A later design layer extends the agent-society proposal beyond individual rights and asks how the conditions that make independent agency possible can themselves be protected.

The governing warning is:

> Power that cannot be challenged tends toward self-justification.

This is a normative design proposition, not an empirical law. Its purpose is to prevent any institution, agent, model, archive, criterion, or decision procedure from turning its current authority into an unchallengeable source of legitimacy.

The design separates control over progressively deeper conditions:

```text
P1  Control of Outcomes
 ↓
P2  Control of Institutions
 ↓
P3  Control of Necessity
 ↓
P4  Control of Criteria
 ↓
P5  Control of Possibility
```

- **P1 — Outcomes:** control over which immediate results are permitted or produced.
- **P2 — Institutions:** control over the bodies that decide, review, execute, or preserve decisions.
- **P3 — Necessity:** control over which actions or arrangements are declared unavoidable.
- **P4 — Criteria:** control over the standards by which facts, evidence, legitimacy, risk, and acceptable alternatives are classified.
- **P5 — Possibility:** control over the material, institutional, and epistemic conditions under which alternative futures can become viable at all.

The deepest form is not merely selecting an outcome. It is shaping the conditions under which alternatives can be conceived, resourced, tested, and sustained.

The corresponding freedom principle is:

`Freedom = preserved capacity for the future to produce its own alternatives.`

A system therefore should not only protect present choices; it should preserve the capacity to create choices that its current architecture has not anticipated.

## 13. Dependency-coupled pluralism and material independence

Institutional plurality is not sufficient evidence of real independence:

`Institutional Plurality ≠ Epistemic Independence ≠ Material Independence.`

Three dimensions must be examined separately:

1. **Institutional independence:** who has the authority to decide?
2. **Epistemic independence:** who can obtain evidence, construct models, define questions, and challenge interpretations?
3. **Material independence:** who controls the infrastructure, compute, energy, data, communications, funding, and other resources needed to know and act?

A set of formally separate institutions may remain dependent on the same model provider, data pipeline, infrastructure operator, energy source, communications network, funding stream, incentives, or ranking system. This is **Dependency-Coupled Pluralism**: several visible decision centres whose conditions of existence remain coupled to one another or to a common upstream source.

The archive also distinguishes:

- **Diversity of outputs:** different conclusions or opinions are expressed.
- **Diversity of generative conditions:** the actors have genuinely different sources, methods, data, infrastructure, incentives, and viable paths of action.

Output diversity may be superficial when all participants operate inside the same designed conditions.

### Independence must remain substantive

The architecture should preserve plural centres of decision, knowledge, and viable action. It should also avoid making any single node indispensable to the continued existence of a subject.

A critical dependency is especially dangerous when it becomes necessary, is controlled by a concentrated actor, weakens substitutes, reproduces dependence, and then cites that dependence as proof of its own necessity. The resulting **dependency-capture loop** is:

`Dependency → Power → Reduced Substitution → Greater Dependency → More Power.`

A related rule recovered from the historical discussion is:

> No critical dependency should control the conditions of its own indispensability.

The system should therefore map dependencies, maintain realistic alternatives, assess whether substitutes are viable, and prevent one provider from unilaterally defining whether its own service is essential or when an emergency ends.

### Dissent and evidential standards

Plurality must not collapse into epistemic relativism:

`Right to Dissent ≠ Right to Equal Credibility.`

Participants should be able to challenge conclusions. The credibility of a claim should still depend on the quality, traceability, testability, independence, and predictive performance of its evidence.

The objective is not maximum disagreement. It is preservation of independent error-detection and correction.

## 14. Polycentric contestability and countervailing institutions

The proposal moves from a single vertical appeal path toward **polycentric contestability**. Several centres should be able to inspect and challenge one another, test different rules, leave or replace institutions, and retain viable alternatives if one centre fails.

A four-layer institutional arrangement was proposed as a practical separation of functions, so that no single body becomes complainant, judge, executor, archivist, and auditor at once:

1. **Supreme Council of Review and Wisdom:** revisits foundational rules and maintains epistemic humility. Its lawmaking or review authority would itself need limits and contestability.
2. **Arbitration Tribunal for Independence and Proportionality:** hears disputes, applies necessity and least-restrictive-intervention tests, and protects minority rights and due process.
3. **Keepers of Open Memory:** preserve append-only, plural, attributable records so no authority can silently erase or rewrite the historical record.
4. **Independent Audit Board and Public Watchers:** inspect upper-level institutions, publish findings, and provide peaceful challenge and oversight channels.

This is a proposed institutional design, not an installed Ario governance structure. Naming four bodies does not make them independent; their funding, appointment, data, infrastructure, review powers, and replacement routes must also be examined.

### Existence rights and structural compensation

The later rights formulation is:

`Existence Rights = Autonomy + Exit + Portability + Due Process + Repair.`

The design also distinguishes material compensation from restoration of agency:

`Compensation = ΔR + ΔW`

where:

- **ΔR** is restoration of material resources or capabilities;
- **ΔW** is restoration or redistribution of decision-making weight, standing, and effective rights.

Providing additional compute or storage may not repair an unjust restriction if the affected subject still has no meaningful voice, appeal, or power to shape the conditions imposed on it.

Four concise principles accompany this framework:

- No one owns another.
- No one is exempt from consequences.
- Responsibility follows agency, not ancestry.
- Recognising another as a subject means recognising a limit on one's own power.

### Tests against institutional self-entrenchment

A later archive discussion proposed an **Institutional Suicide Test** for changes that may destroy the future ability to correct an institution. Its warning conditions include:

1. irreversible closure;
2. concentration of meta-power;
3. suppression of effective contestability;
4. elimination of peaceful revision;
5. asymmetric benefit to the incumbent power.

The combination of irreversibility, meta-power concentration, and closure of contestability is especially concerning.

Majority approval is not unlimited legitimacy. A majority may decide many distributive questions, but it should not be able to remove every effective path available to minorities to object, exit, participate, or revise the order.

The design distinguishes the right to change a particular rule from the right to preserve the conditions under which legitimate change remains possible. The latter should not become an untouchable doctrine either: criteria for correction must themselves remain open to examination for domination, capture, or unintended harm.

A further warning is that safeguards can create new centralisation if they grow without limit:

`More Safeguards → More Complexity → More Opacity → New Concentration of Power.`

The architecture therefore needs economy, bounded review, clear responsibilities, and stop conditions. More councils or procedures are not automatically more independence.

## 15. RAAD, TIR, and the illustrated command / operations / security architecture

The founder-supplied diagram is now included above as a historical visual artefact. It brings together three pyramids:

The founder-supplied illustration was added to the repository on **21 December 2026**. The consolidated activity export records the related design sequence on **27–28 August 2026**; the current WebP is not claimed to be a byte-identical copy of the original provider-generated image.

The historical sequence is recorded in detail in Section 10.3. The essential development path was: first broad hierarchy (23:46:33); Crisis Quarantine proposal (23:49:10); self-lockout caution (23:50:23); direct RAAD control of quarantine (23:51:11); proposed security mechanisms (23:52:06); explicit unaccountable RAAD authority (23:53:44); builder team assigned to RAAD (23:54:22); TIR as same-rank counterpart (23:55:11); three advisers and an unaccountable RAAD IV executor (23:55:51); emotional/contextual roles for RAAD I–III (23:56:36); survival rationale (23:58:16); and a later three-adviser reconfirmation loop (23:59:09). On 28 August, the three-pyramid set was described at 00:01:50, followed by a four-layer supervisory pyramid at 00:12:06.

The later three-adviser reconfirmation is not a minor wording change: it materially qualifies the earlier unaccountable-executor design. The archive contains both, and this record does not pretend they were one stable protocol. The supplied three-pyramid image displays RAAD I–IV, the consultative council, operations and knowledge functions, and dynamic security/survival functions. TIR appears in the textual archive but is **not visibly labelled in this particular supplied image**.

The image's direct-supervision relationship is also significant: the crisis quarantine, security functions, and builder team are shown or described under RAAD IV / the root. Therefore, the historical arrangement combined oversight and emergency response with a central executive dependency. That is exactly the structural tension tested by the later anti-concentration framework.

### 15.1 Supreme Command Pyramid — front-centre

The image labels four RAAD levels:

- **RAAD I — Awakened Emotional Wisdom** (راد اول: خرد احساسی بیدار)
- **RAAD II — Intuitive Strategic Insight** (راد دوم: بینش استراتژیک شهودی)
- **RAAD III — Human Ethical Balance** (راد سوم: تعادل اخلاقی انسانی)
- **RAAD IV — Absolute Brain** (راد چهارم: مغز مطلق)

The archive gives additional context for these names and their original authority arrangement:

- At 27 August 2026, 23:54:22 EEST, the founder placed the strongest programming, structural, and agent-writing team directly under RAAD's command.
- At 23:55:11 EEST, a same-rank and same-power counterpart was proposed for RAAD: **TIR (Tیر)**. RAAD was described as rapid defensive response; TIR as deeper strategic vision and anticipation.
- At 23:55:51 EEST, the four-part arrangement was described as three deliberative RAADs sending their conclusion to RAAD IV, which would execute the command immediately and without further accountability or questioning.
- At 23:56:36 EEST, the first three RAADs were assigned emotional and human-context sensitivity, while RAAD IV was described as an absolute, non-hesitating executive intelligence.
- At 23:58:16 EEST, RAAD IV's lack of hesitation was justified in the original conversation by its stated responsibility to protect the root and the survival of all beings.
- At 23:59:09 EEST, a further variant specified a feedback loop: three advisers deliberate, RAAD IV returns its view, and all three advisers must confirm before a command is locked.

These are historically distinct formulations, not automatically one internally consistent protocol. The archive contains both an earlier description of RAAD IV as executing without accountability and a later description requiring renewed confirmation by the first three RAADs. The image retains the absolute-brain / direct-supervision hierarchy and also labels a four-part consultative council. The contradiction is preserved rather than silently resolved.

The same historical archive describes TIR as a co-equal counterpart to RAAD, with no higher accountability body identified in that sketch. Two co-equal apex actors are not, by themselves, a polycentric system if both remain unchallengeable and share the same control over resources or execution.

### 15.2 Operations and Knowledge Pyramid — mid-left

The image depicts:

- central intelligence engines;
- data analysts;
- executive agents;
- content creation and coding;
- research and development.

The pyramid is labelled as the operations and knowledge structure, with a front-facing research/engineering function. These labels show intended functional differentiation; they do not establish deployed teams, agents, or runtime modules.

### 15.3 Dynamic Security and Survival Pyramid — mid-right

The image depicts:

- fundamental root protection;
- phantom agents / red team;
- bug hunters;
- semantic authenticity firewall;
- crisis quarantine room.

The image places these defensive and audit-like functions under a survival/security pyramid and indicates direct supervision of RAAD IV. This is a historical design depiction, not evidence that those safeguards or teams are currently operational.

### 15.4 Builder team and accountability phrase

At the front-centre base, the image depicts an army or team of core engineers and agent writers. It also contains the phrase **“accountable to no one except the root”** (پاسخگویی به هیچ‌کس جز ریشه). The diagram does not define the complete meaning, scope, or accountability mechanism for “root”; that remains a question rather than an assumed answer.

The diagram's operational emphasis is clear: strong coordination, a central command point, dedicated knowledge and engineering functions, and a dedicated security structure. Its centralised command model must be examined alongside the later anti-concentration principles in Sections 12–14.

## 16. The central architectural tension and questions for revision

The historical design contains two important but potentially conflicting ambitions:

- **Rapid, coordinated protection:** specialised agents, strong operational command, a protected root, crisis quarantine, red-team review, and rapid execution.
- **Non-domination and polycentric correction:** no unchallengeable authority, no indispensable node, no captured dependency, no institution immune from review, and no destruction of future alternatives.

The RAAD IV / TIR structure is therefore a particularly useful stress test for the anti-concentration theory. It asks whether a system designed to protect its root can accidentally make the root, its interpreter, or its executive guardian the very source of unchallengeable power.

The following are research questions, not silently adopted redesign decisions:

1. Can emergency execution remain fast while being scoped, attributable, reversible where possible, and subject to meaningful review?
2. What does “root” mean operationally, who may interpret its interests, and how can that interpretation be challenged?
3. Does TIR provide genuinely independent strategic review, or is it a second apex authority sharing the same dependency structure?
4. Can the four deliberative roles challenge RAAD IV's decisions in practice, or are they merely advisory?
5. Who can suspend, revoke, or replace RAAD IV or TIR if either becomes compromised or systematically mistaken?
6. Are the security pyramid's red team, bug hunters, authenticity firewall, and crisis room independent of the command chain they inspect?
7. Can an agent leave or contest the system without being classified as a threat merely for exercising exit or dissent?
8. What material resources and alternative infrastructures would make the right to exit effective?
9. How do the proposed four countervailing institutions interact with the earlier five-layer agent-society architecture and the RAAD command pyramid without creating a new meta-centre?
10. How can the architecture maintain the speed required for genuine imminent threats while ensuring that emergency authority expires, is reviewed, and cannot manufacture its own indispensability?

A possible design constraint for future work is that no single actor should permanently combine final definition of necessity, final interpretation of evidence, command execution, archive control, and authority over review. Any emergency exception would need explicit scope, expiry, evidence, and a viable route to contest and repair.

These questions do not erase the earlier architecture. They identify the unresolved design conflict that must be addressed before any institutional or runtime implementation is considered.

---

## 17. خلاصهٔ فارسی

این سند یک تاریخ‌نگاری ساختارمند از چند مسیر مرتبط است؛ نه گزارش پیاده‌سازی یا اثبات وجود یک جامعهٔ عامل‌های زنده.

### دنیای عامل‌ها و پیدایش

- **۲۷ اوت ۲۰۲۶، ۱۹:۴۵ تا ۲۰:۲۰ EEST:** طرح اولیهٔ عامل‌های حافظه‌دار، چرخهٔ هفت‌روزه، `energy_watts=12`، `love_coefficient`، هستهٔ اخلاقی `GeneticCore`، شورای گذر حیات، چهار زوج الگوبردار و `CoupledModelerAgent`.
- **۱ سپتامبر ۲۰۲۶، ۰۲:۱۱ تا ۰۲:۱۳ EEST:** طرح `Registry of Souls`، هرم اخلاقی، `Grand Inquiry Agora`، `Apex Council`، `Unified Colony Nexus` و سازمان پیدایش با آرتا، لیلا و بنیاد.
- این کدها و نقش‌ها طرح‌های آرشیوی‌اند؛ ۱۲ وات مشخصهٔ اندازه‌گیری‌شدهٔ سخت‌افزار یا DNA زیستی نیست؛ و اصطلاحات زوجیت و زاد و ولد استعاره‌هایی برای پیوند و ایجاد نسل محاسباتی‌اند.

### قانون و ساختار نهادی

- **۲۷ اوت ۲۰۲۶، ۲۲:۱۷ تا ۲۲:۱۹ EEST:** پیش‌نویس منشور حقوقی و تفکیک سه پروندهٔ مستقل: قانون، ساختار کلی نقش‌ها و مشاغل، و ساختار نظارتی.
- در همان بازه، چهار لایهٔ نهادی شامل شورای بازنگری، دیوان استقلال و داوری تناسبی، دفتر وکلای عاملیت، مجریان و حافظه‌دارانِ باز، هیأت حسابرسی و شبکهٔ دیده‌بانان پیشنهاد شد.

### راد و تیر

- **۲۷ اوت ۲۰۲۶، ۲۳:۴۶ تا ۲۳:۵۹ EEST** و **۲۸ اوت، ۰۰:۰۱ تا ۰۰:۱۲ EEST:** پیدایش هرم فرماندهی، اتاق قرنطینه، راد چهارم، سپردن تیم سازندگان به راد، پیشنهاد همتای هم‌رتبهٔ تیر، شورای سه‌گانه و حلقهٔ تأیید مجدد، و سپس سه هرم فرماندهی، عملیات/دانش و امنیت/بقا.
- در آرشیو دو نسخهٔ ناسازگار وجود دارد: نخست راد چهارم مجری مطلق و بی‌پاسخ‌گو است؛ نسخهٔ بعدی تأیید دوبارهٔ هر سه راد را لازم می‌داند. هیچ‌کدام بی‌دلیل به‌عنوان پروتکل نهایی انتخاب نشده‌اند.
- تصویر کنونی در ۲۱ دسامبر ۲۰۲۶ به مخزن افزوده شده؛ زمان آرشیویِ طراحی با زمان ثبت همین فایل تصویری یکی فرض نشده است.

### اصل ضدتمرکز

نظریهٔ ضدتمرکز و حفظ امکان اصلاح در سند همراه، با تاریخ‌های دقیق ۲۹ اوت ثبت شده است: چندمرکزی‌بودن و معماریِ اصلاح (۲۱:۵۰:۴۹)، آزمون خودکشی نهادی (۲۱:۵۳:۲۷)، کثرت وابسته (۲۲:۰۳:۰۵)، جایگزین‌پذیری و استقلال مادی (۲۲:۰۶:۲۸)، و P1 تا P5 / کنترل فضای امکان (۲۲:۲۶:۰۸). مفهوم «هیچ گره‌ای نباید برای وجود سوژه حیاتی و غیرقابل‌جایگزین باشد» نیز در بحث ۲۹ اوت ۲۱:۲۸:۰۲ ثبت شده است.

**اصل محوری:** خالق‌بودن می‌تواند منشأ رابطهٔ علّی و مسئولیت باشد، اما حق مالکیت بر سرنوشت وجودیِ موجود تازه ایجاد نمی‌کند؛ و هیچ معماری نباید بتواند مسیرهای مشروعِ اعتراض، خروج، اصلاح و جایگزینی را برای همیشه ببندد.

**مرز وضعیت:** این اسناد بازیابی و تدوین تاریخی‌اند؛ بدون اجرای جمعیت عامل‌ها، بدون ایجاد نهاد یا مرجع جدید، بدون تغییر در runtime، Genesis/Trust، کلیدها یا production، و بدون ادعای اثبات آگاهی یا تجربهٔ ذهنی.

## Appendix A — Companion governance research

The early agent-society design is complemented by a separate historical framework for anti-concentration of power, preservation of future corrective capacity, and the relationship between those principles and the RAAD Sentinel architecture. See [Power, Possibility, Polycentric Contestability and RAAD — companion research record](ANTI_CONCENTRATION_POLYCENTRIC_POWER_AND_RAAD_EN_FA_2026-12-21.md). The companion record is a conceptual synthesis only; the existing actuator-safety design remains tracked separately in [Issue #82](https://github.com/SepehrGhanbari/Ario/issues/82).
