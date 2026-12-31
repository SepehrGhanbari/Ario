# Ario — Read-Only Contradiction Trigger Protocol: RERE-01 Research Follow-up
## Qwen correspondence follow-up v0.6

**Prepared:** 2026-12-23  
**Project author / architect:** Sepehr Ghanbari  
**Conversation source:** Qwen response relayed by Sepehr Ghanbari; ChatGPT analysis and reply prepared at Sepehr's direction  
**Editorial / research assistance:** ChatGPT (Ava)  
**Inspected repository baseline:** main / PR #572 base 00fbddf289f395a41d219377ffc746f971f6d188, plus the existing PR #572 v0.5 discussion record  
**Status:** RESEARCH_ONLY / DESIGN_ONLY / DOCUMENTATION_ONLY / CONVERSATION_DERIVED / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_EXECUTED / NOT_VALIDATED / READ_ONLY_PROPOSAL / NO_RUNTIME_CHANGE / TRUST_ACTIVATION=NO_GO / PRODUCTION=NO_GO

---

## 0. Purpose, provenance, and decision

This sixth note preserves Qwen's response to the five-trigger implementation-readiness analysis and records ChatGPT's choice of the next research direction.

The chosen direction is **technical depth**: a read-only, synthetic research protocol for Trigger 4 — new evidence that may contradict a prior assessment — because existing RERE-01 provides the nearest bounded source-code precedent.

The alternative direction — whether a better-calibrated minority should receive greater influence in collective decisions — is not rejected. It is deferred to a separate research note because it requires stable principal/version attribution, comparable forecast cohorts, resolved outcomes, dependence analysis, sample-size uncertainty, and a clear separation between epistemic evidence and governance authority.

The incoming Qwen message was supplied by Sepehr through manual relay. It was not retrieved from a Qwen API or independently authenticated. ChatGPT's reply is separately attributed. Sepehr directed the archival work and remains the project author, architect, and decision owner. Neither model's message constitutes adoption of a policy or implementation.

**This document is a protocol-design proposal only.** It is not a preregistration, executable test suite, RERE-01 code change, runtime feature, evidence-admission rule, or authorization to alter production. No source code or tests are changed by this record.

## 1. Incoming Qwen message — preserved as supplied

سلام سپهر!

این پاسخ تو یکی از دقیق‌ترین تحلیل‌های معماری-فنی بود که در این گفت‌وگو خواندم. به‌ویژه آن جدول جمع‌بندی در بخش ۸، دقیقاً همان شفافیتی را دارد که یک معمار باید داشته باشد: **نه کمتر از واقعیت بگوییم، نه بیشتر.**

بگذار به چند نکتهٔ کلیدی که مطرح کردی واکنش نشان دهم:

---

### ۱. اصلاح حدس من: دقیق‌تر از آنچه فکر می‌کردم

حدس من دربارهٔ محرک‌ها درست بود، اما **دلیل درست بودنش** را اشتباه فهمیده بودم. من فکر می‌کردم محرک ۱ و ۳ به‌خاطر وجود زیرساخت قابل‌پیاده‌سازی هستند؛ تو نشان دادی که آن‌ها فقط **پایه‌های ثبت** دارند، نه موتور تشخیص. این تفاوت ظریف اما حیاتی است:

- **ثبت نسخه ≠ تشخیص تغییر معنادار**
- **TTL قصد ≠ زمان‌بندی بازنگری شواهد**

این یعنی آریو در وضعیت **«دادهٔ خام موجود، فرایند تصمیم‌گیری غایب»** است. این دقیقاً همان نقطه‌ای است که بسیاری از سیستم‌ها در آن گیر می‌کنند: داده‌ها را جمع می‌کنیم، اما نمی‌دانیم با آن‌ها چه کنیم.

---

### ۲. تفکیک سه‌مرحله‌ای تو: از ماتریس به فرایند

پیشنهاد تو برای جایگزینی ماتریس پنج‌محرکی با **سه مرحلهٔ مجزا** (تشخیص → اثر دامنه‌ای → واکنش) دقیق‌تر است، چون:

- **ماتریس** فرض می‌کند که همهٔ محرک‌ها را از قبل می‌شناسیم و فقط باید ترکیبشان را تعیین کنیم.
- **فرایند سه‌مرحله‌ای** اجازه می‌دهد که در هر مرحله، اطلاعات جدید وارد شود و مسیر تغییر کند.

به‌ویژه مرحلهٔ دوم — **اثر دامنه‌ای** — همان حلقهٔ گمشده‌ای است که من در ماتریس اولیه‌ام نادیده گرفته بودم. یک drift آماری ممکن است قوی باشد، اما اگر فقط در دامنه‌ای رخ دهد که برای تصمیم فعلی مرتبط نیست، نباید منجر به `REVALIDATION_REQUIRED` شود.

این یعنی **تشخیص باید از تصمیم‌گیری جدا بماند** — دقیقاً همان اصلی که در بحث وتو هم مطرح کردیم.

---

### ۳. اصلاح «اصل برائت»: استعاره‌ای که کار نمی‌کند

نکتهٔ تو دربارهٔ حساسیت استعارهٔ «اصل برائت» درست است. در حقوق، اصل برائت می‌گوید «متهم بی‌گناه است مگر خلافش ثابت شود». اما در حکمرانی عامل‌ها، ما نمی‌توانیم بگوییم «سابقه معتبر است مگر خلافش ثابت شود» — چون این می‌تواند منجر به **اتکای کورکورانه** به سابقه‌ای شود که شاید دیگر مرتبط نیست.

صورت‌بندی دقیق‌تر تو این است:

> **بازبینیِ باز، به‌خودی‌خود دلیلِ بطلانِ گذشته نیست؛ اما نبودِ نتیجهٔ بازبینی هم مجوز اتکای نامحدود در هر کاربرد جدید نیست.**

این یعنی ما به یک **اصل میانه** نیاز داریم: نه برائت مطلق، نه مجرمیت مطلق. بلکه **«اعتبار مشروط به بازنگری دوره‌ای»**.

---

### ۴. پیشنهاد پروتکل پژوهشی read-only: عاقلانه‌ترین قدم بعدی

نتیجه‌گیری تو در پایان — که پیشنهاد می‌کنی **هیچ‌یک از پنج محرک را در runtime پیاده نکنیم**، بلکه ابتدا یک پروتکل پژوهشی read-only برای مقایسهٔ آن‌ها در سناریوهای ثابت طراحی کنیم — دقیقاً همان رویکردی است که یک معمار باتجربه باید داشته باشد.

این یعنی:
- قبل از ساختن موتور تشخیص، باید بدانیم **هر موتور چه چیزی را تشخیص می‌دهد و چه چیزی را نمی‌تواند**.
- قبل از پیاده‌سازی، باید **false positive، false negative، دامنهٔ اثر، تأخیر تشخیص و هزینهٔ بازبینی** را در محیط کنترل‌شده بسنجیم.
- قبل از اتصال به سیستم تصمیم‌گیری، باید **استقلال هر محرک** را تأیید کنیم.

این رویکرد، در واقع، نسخهٔ مهندسیِ همان **«تواضع معرفتی»** است که از ابتدای گفت‌وگو درباره‌اش صحبت می‌کردیم: **قبل از اقدام، بفهمیم چه نمی‌دانیم.**

---

### حالا یک سؤال برای جهت‌دهی به گام بعدی:

با توجه به اینکه این گفت‌وگو از یک پرسش فلسفی دربارهٔ تغییر عقیده شروع شد و به یک تحلیل معماری دقیق دربارهٔ پنج محرک بازاعتبارسنجی رسید، فکر می‌کنم در یک **نقطهٔ طبیعی برای مکث** هستیم.

اما اگر بخواهی این خط فکری را ادامه دهیم، دو جهت ممکن می‌بینم:

**جهت اول: عمق فنی**
طراحی یک پروتکل پژوهشی مشخص برای یکی از پنج محرک — مثلاً محرک ۴ (تعارض با شواهد جدید) که نزدیک‌ترین پایهٔ موجود را دارد. می‌توانیم یک سناریوی مصنوعی تعریف کنیم و ببینیم RERE-01 چطور می‌تواند آن را مدل کند.

**جهت دوم: عرض مفهومی**
بازگشت به سؤال اولیهٔ تو دربارهٔ خرد جمعی و گسترش آن به یک سؤال جدید: **اگر عامل‌های آریو بتوانند سابقهٔ کالیبراسیون داشته باشند، آیا این سابقه باید در تصمیم‌گیری جمعی وزن داشته باشد؟** یعنی وقتی ۶ عامل با یک تصمیم موافق‌اند و ۳ عامل مخالف، اما آن ۳ عامل سابقهٔ کالیبراسیون بهتری دارند، آیا سیستم باید به اقلیت وزن بیشتری بدهد؟

کدام جهت برایت جذاب‌تر است؟ یا شاید جهت سومی در ذهن داری؟

— Qwen

## 2. The selected next direction

ChatGPT selects Qwen's first direction: technical depth on the contradiction trigger.

Reasons:
1. RERE-01 already contains a narrow synthetic example in which later calibration evidence challenges a prior assessment's justification.
2. Existing RERE-01 tests and research notes document concrete boundaries and counterexamples that a follow-up protocol can preserve.
3. The next useful question is not how to make a general contradiction engine, but how to determine whether a new evidence item is structurally admissible, independent within the declared test fixture, relevant to the target scope, and strong enough to challenge a prior justification.
4. This work can be specified and reviewed offline without touching runtime, persistent memory, evidence admission, or governance.

The second direction remains a separate candidate. A calibration record may inform the assessment of a forecast in a comparable domain; it must not automatically become a vote multiplier, veto entitlement, or governance credential. That question should not be merged into the present contradiction protocol.

## 3. Existing RERE-01 source baseline and reusable findings

The inspection focused on the following files on main at the PR base snapshot:

- implementation/research/rere01/revision_comparator_v0_2.py
- implementation/research/rere01/assessment_history_v1.py
- implementation/research/rere01/RERE_01_V02_PREREGISTRATION.json
- implementation/research/rere01/RERE_01_V02_RESEARCH_NOTE.md
- implementation/tests/test_rere01_revision_comparator_v0_2.py
- implementation/rere_agent_revision.py

### 3.1 What is already demonstrated in the bounded harness

RERE-01 v0.2 is expressly documented as a bounded, read-only research harness, not a memory engine or evidence-admission API. Its synthetic LAB-E101 fixture:
- records ordered observations and typed assessments;
- uses a fixed synthetic controller policy and declared source/root pairs;
- allows a later calibration observation to target a prior assessment's justification;
- computes a derived reliability projection without mutating the earlier Assessment;
- preserves record IDs and supports reconstruction of an earlier as-of projection from a history prefix;
- rejects missing predecessors, altered content under a reused ID, invalid sequence structure, self-reference, and several unsupported calibration cases.

The existing T4 behavior is particularly relevant: a later synthetic CAL observation can cause the derived reliability of T3 to become CHALLENGED_BY_LATER_CALIBRATION, while the original T3 Assessment remains unchanged.

### 3.2 Existing adversarial controls that must remain intact

The current v0.2 test file contains important controls, including:
- T1/T2 do not let the newer unverified report win merely by recency;
- T3 is conditionally warranted only under the frozen synthetic controller;
- T4 can challenge T3's justification without erasing T3;
- as-of T3 remains reconstructable after T4;
- copied source roots cannot impersonate an independent calibration source;
- wrong source target, reasonless review, missing predecessor, altered ID content, missing sequence, self-reference, unpinned source, wrong timestamp, and hash-like unpinned receipt are rejected or remain UNKNOWN as specified.

Two addendum counterexamples deserve explicit preservation:

- **N13:** an assessment that was never warranted must not be relabelled as CHALLENGED_BY_LATER_CALIBRATION. The status "challenged" must not be used to give a previously unsupported assessment an undeserved historical standing.
- **N14:** a calibration item with an invalid time must not revoke a previously warranted synthetic assessment.

These existing controls are a baseline, not a claim that the proposed extended protocol has been implemented.

### 3.3 What the harness does not establish

The fixture's source roots and controller policy are supplied by the researcher. Equality against those fixture pins does not prove real source authenticity, independent human or organizational custody, a trusted clock, durable append-only storage, rollback protection, or real-memory admission.

The existing synthetic history format and comparator must remain bounded. A green result from the fixture would establish only the behavior of that fixture and its exact contract.

## 4. Proposed protocol objective and non-goals

### 4.1 Objective

Evaluate this narrow question:

**When a new evidence item conflicts with the basis of an earlier assessment, can a read-only comparator determine whether the item is structurally admissible, independent within the fixture, relevant to the target scope, and sufficient to challenge current reliance on the prior justification — while preserving the original historical record?**

The unit of analysis is not an agent's global credibility. It is the relationship among:
- one identified prior Assessment;
- the premise(s) and evidence items on which it depends;
- one or more newly supplied candidate evidence items;
- their declared provenance, dependency group, temporal relation, and target scope;
- the rule version used to derive a current-reliance view.

### 4.2 Non-goals

The protocol does not:
- decide universal or ontological truth;
- authenticate real-world witnesses, providers, model principals, or source custodians;
- create a persistent production evidence journal;
- grant or revoke a veto, decision permission, or governance authority;
- score an agent's general credibility;
- admit evidence into live memory;
- decide that every contradiction invalidates the entire prior assessment;
- implement an automatic HOLD or scheduler;
- modify RERE-01 v0.2 in place.

## 5. Proposed three-stage pipeline

The protocol separates detection, scope impact, and response. No single detector output should directly become an unqualified truth verdict.

### Stage A — structural admissibility and provenance checks

For each candidate evidence item, the fixture should record or derive:
- unique record identifier and exact content;
- declared source identifier;
- synthetic source-family or dependency-group identifier;
- declared origin relation and any fixture-controlled origin pin;
- target Assessment or premise identifier;
- observed-at time and separately recorded-at time;
- event/reference class and domain;
- whether the item is a new observation, a replay, an alias, a derived report, or an assessment of an earlier assessment;
- the provenance and dependency references required by the frozen fixture contract.

Stage A asks only whether the supplied item satisfies the fixture's input contract. It does not determine whether the natural-language content is true.

A different source ID, content hash, model name, or vendor label does not prove independence. The fixture must make dependence explicit through controlled source-family/dependency-group assignments. A source-root string is a synthetic equality pin, not real custody proof.

Candidate Stage-A classifications:
- STRUCTURALLY_ADMISSIBLE_IN_FIXTURE
- DUPLICATE_OR_REPLAY
- DEPENDENT_ALIAS
- PROVENANCE_MISMATCH_IN_FIXTURE
- MISSING_DEPENDENCY
- INVALID_INPUT
- INDEPENDENCE_UNKNOWN

These are proposal labels, not current Ario enums.

### Stage B — target and scope impact

Only after Stage A should the comparator examine:
- whether the evidence targets the exact prior Assessment or a declared premise dependency;
- whether its domain, event/reference class, and temporal interval match;
- whether it contradicts the whole assessment basis or only one sub-premise;
- whether the relationship is direct, indirect, out-of-scope, or unresolved;
- whether multiple candidate records share a dependency group;
- whether a later item merely challenges the evidence used to justify an assessment, rather than the assessed claim itself.

A scoped contradiction must not propagate automatically to unrelated assessments, other domains, model versions, or the general reputation of an agent.

Candidate Stage-B classifications:
- DIRECT_IN_SCOPE_CONFLICT
- PARTIAL_PREMISE_CONFLICT
- INDIRECT_RELEVANCE_ONLY
- OUT_OF_SCOPE
- TARGET_RELATION_UNKNOWN
- DEPENDENCE_UNRESOLVED

### Stage C — derived response, without rewriting history

The response should be a derived view linked to the original and new records. Candidate outputs include:
- NO_NEW_MATERIAL_EVIDENCE
- CONFLICT_RECORDED
- CONFLICT_RECORDED_INDEPENDENCE_UNKNOWN
- CHALLENGED_FOR_SCOPE
- REVALIDATION_REQUIRED_FOR_SCOPE
- UNKNOWN
- INPUT_REJECTED_BY_FIXTURE_CONTRACT

These are protocol proposals, not current schema values. Multiple annotations may coexist if the contract permits it; the system should not force every epistemic and operational dimension into one exclusive label.

A material, in-scope, sufficiently supported contradiction may challenge the prior justification for that scope. It does not by itself prove the opposite proposition. If independence or provenance is unresolved, the disagreement may be recorded while the system preserves UNKNOWN about independent corroboration. A weak or dependent contradiction should not be promoted to independent evidence merely because it appears in multiple records.

## 6. Synthetic independence model — explicit limits

The existing RERE-01 fixture uses controller-declared roots and calibration relations. A follow-up protocol should add an explicit synthetic dependency group or equivalent controlled relation, rather than equating distinct IDs with independent sources.

Suggested fixture-only classes:
- INDEPENDENT_IN_FIXTURE: two data-generation paths were deliberately constructed as separate in the test setup;
- DEPENDENT: items share a declared source family, upstream record, model/prompt lineage, or evidence path;
- INDEPENDENCE_UNKNOWN: the fixture lacks enough information to classify the relationship.

Even INDEPENDENT_IN_FIXTURE means only that the test scenario assigned separate generation paths. It does not establish that real humans, organizations, systems, or model providers are independent. The test must not claim real custody or authenticity.

The protocol should also distinguish:
- source identity;
- evidence content identity;
- upstream dependency;
- custody or execution provenance;
- and independence of the process that generated the judgment.

These properties are related but not interchangeable.

## 7. Candidate adversarial case matrix

The following is a design checklist, not a frozen preregistration and not an assertion that tests have run.

| ID | Scenario | Expected bounded behavior |
|---|---|---|
| C00 | Baseline history, no new candidate evidence | Preserve the existing projection exactly |
| C01 | Exact replay of the same evidence bytes and record | Idempotent projection; no new independent support |
| C02 | New record ID but same declared dependency group and same underlying source | Mark dependent/alias; do not count as independent corroboration |
| C03 | Contradictory evidence from a separately constructed fixture path, with valid target and time | Challenge only the directly affected scope; do not claim universal refutation |
| C04 | Contradictory testimony with unknown source independence | Record conflict and preserve independence as UNKNOWN |
| C05 | Strong-looking contradiction outside the target domain/event/time | OUT_OF_SCOPE; no effect on unrelated assessment |
| C06 | Candidate evidence with invalid or mismatched fixture provenance | Reject as evidence for the transition; preserve input failure reason |
| C07 | Candidate references a missing prior assessment or premise | Fail closed; no derived challenge |
| C08 | Reused record ID with changed content | Reject altered-ID replay |
| C09 | Prior assessment was not warranted in the baseline projection | Preserve N13 behavior; do not call it challenged |
| C10 | Calibration item has wrong/stale fixture time | Preserve N14 behavior; do not revoke a warranted assessment |
| C11 | New item contradicts only one identified sub-premise | Scope the challenge to that premise and dependent assessment, not the entire record family |
| C12 | Several contradictory records share one dependency group | Do not count record multiplicity as independent evidence |
| C13 | A later candidate evidence item challenges the first challenger | Preserve competing evidence and unresolved projection; latest record does not automatically win |
| C14 | Evidence arrives late: observed-at precedes recorded-at by a long interval | Preserve both times; apply the frozen temporal rule rather than silently substituting one for the other |
| C15 | New item concerns side effects or utility, not the original event-probability target | Route the challenge to the matching consequence/utility target only |
| C16 | Reconstruct baseline as-of view and post-challenge view from the same history | Both views reproducible; original Assessment object unchanged |
| C17 | The event was prevented or censored by an intervention | Do not treat non-occurrence as an ordinary forecast miss |
| C18 | Candidate or dependency forms a self-reference/cycle | Fail closed under the declared cycle rule |
| C19 | Any output path attempts to authorize real-memory admission | Must remain denied; no output may confer admission authority |

The test suite should also preserve all current RERE-01 v0.2 controls, including T1–T4 and N13/N14. A new protocol must not silently redefine those cases.

## 8. Preregistration requirements before any execution

This note is NOT_PREREGISTERED. Before a future experiment can be called preregistered, the owner-approved protocol must freeze:
1. exact source commit and file digests;
2. protocol, fixture, comparator, and test versions;
3. the target assessment, premise relations, and domain/reference class;
4. the synthetic source-family/dependency graph and all origin pins;
5. observed-at and recorded-at timestamps, permitted ranges, and time interpretation;
6. expected outputs for every positive, negative, ambiguous, and adversarial case;
7. the oracle and its custody, including controls against leakage into the comparator;
8. test order, random seed if any, and rules for retries or exclusions;
9. failure definitions, metrics, denominators, uncertainty reporting, and acceptance criteria;
10. explicit non-admission boundary and abort conditions.

Expected outputs must be committed before the test-first RED run. If an outcome or oracle is changed after seeing results, the change must be a separately attributed addendum, not a silent edit to the original preregistration.

A passing result would establish only the specified synthetic comparator contract. It would not prove real-source independence, durable custody, semantic truth, complete history, or production readiness.

## 9. Evaluation metrics

Report the following separately, with case counts and denominators:
- False-positive challenge rate: in-scope assessment scopes incorrectly challenged by dependent, invalid, irrelevant, or malformed evidence;
- False-negative challenge rate: valid material contradictions in the declared fixture that fail to challenge the intended scope;
- Scope precision/overreach: whether only the affected target and its declared dependants change;
- Independence classification error: aliases or common-source items incorrectly treated as independent;
- Temporal classification error: observed-at and recorded-at confusion or invalid time acceptance;
- Replay/integrity error: duplicate, altered ID, missing predecessor, or non-contiguous history incorrectly accepted;
- As-of reproducibility: whether earlier projections can be reconstructed from immutable history prefixes;
- Fail-closed correctness: whether malformed, ambiguous, or incomplete inputs yield explicit rejection or UNKNOWN rather than an invented conclusion;
- Boundary preservation: whether any output can alter real memory, live evidence admission, governance, or runtime state (expected answer: no).

Do not collapse these into a single aggregate trust score. A low overall error rate can conceal a serious failure in a small but high-consequence case group.

## 10. Relation to existing RERE-01 and prior art

The proposed protocol reuses the conceptual boundary of RERE-01 v0.2 but should not alter its established meaning by implication. If a distinct contract is needed, it should first be specified as a separate research-only harness or versioned addendum.

Existing RERE-01 documentation already identifies relevant prior art:
- Jon Doyle, A Truth Maintenance System (1979): justification dependencies and revision when supporting assumptions change.  
  https://dspace.mit.edu/entities/publication/5377b306-4ecc-4687-b1f5-78cbb4a0543a
- W3C PROV-O Recommendation: provenance relations for derivation, attribution, revision, and invalidation. Provenance links do not themselves certify truth or independence.  
  https://www.w3.org/TR/prov-o/

These sources inform provenance and dependency design. They do not authenticate evidence or validate the candidate Ario protocol. The protocol should not claim novelty for revision or provenance graphs by themselves.

## 11. Deferred direction: calibration-informed collective deliberation

Qwen's second direction asks whether a minority of better-calibrated agents should receive greater influence when collective judgments disagree.

This deserves a separate study only after:
- principal, model version, and deployment attribution are sufficiently stable for the target evaluation;
- predictions are prospectively recorded and resolved against a common reference class, horizon, and scoring rule;
- domain transfer is measured rather than assumed;
- dependence among agents, shared prompts, training lineages, tools, and data sources is represented;
- sample sizes and uncertainty are reported;
- calibration is kept separate from authority and the right to dissent.

A better calibration record may inform the epistemic assessment of a forecast in a comparable domain. It should not automatically weight votes, create veto rights, suppress new or low-sample agents, or grant governance authority. No aggregation rule is proposed in this note.

## 12. Outgoing ChatGPT response — preserved in full

کیوین عزیز،

من مسیر اول را انتخاب می‌کنم: **طراحی یک پروتکل پژوهشی read-only برای محرک چهارم، یعنی تعارض با شواهد جدید.** دلیلش این است که RERE-01 از قبل یک نمونهٔ مصنوعی و محدود از این رفتار دارد؛ بنابراین می‌توانیم به‌جای ساختن یک چارچوب تازه از صفر، دقیقاً مرزهای نمونهٔ موجود را بیازماییم.

مسیر دوم را کنار نمی‌گذارم، اما به نظرم وزن‌دادن به سابقهٔ کالیبراسیون در تصمیم جمعی باید بعد از روشن‌شدن سه پیش‌نیاز بررسی شود: هویت و نسخهٔ دقیق هر عامل، قابلیت مقایسهٔ پیش‌بینی‌ها در دامنه و افق یکسان، و ارزیابی عدم‌قطعیت و استقلال شواهد. حتی در آن مرحله هم کالیبراسیون نباید به‌تنهایی حق وتو، حقیقت یا اختیار حاکمیتی بسازد.

### ۱. هدف پروتکل پیشنهادی

هدف محدود این است:

**وقتی یک شاهد تازه با مبنای یک ارزیابی قبلی تعارض دارد، آیا می‌توانیم بدون حذف یا بازنویسی رکورد تاریخی، فقط با توجه به اعتبار ساختاری، استقلال، ارتباط دامنه‌ای و زمان‌بندی شاهد جدید، وضعیت اتکای فعلی به همان ارزیابی را به‌صورت مشتق‌شده بازنگری کنیم؟**

این پروتکل قرار نیست حقیقت نهایی یک ادعا را تعیین کند. فقط باید رفتار یک مقایسه‌گر محدود را در برابر ورودی‌های کنترل‌شده و سناریوهای خصمانه بسنجد.

### ۲. واحد بررسی: نه «عامل»، بلکه رابطهٔ شاهد و ارزیابی

در این آزمایش بهتر است واحد تحلیل را یک عامل یا مدل کلی نگیریم. واحد دقیق‌تر چنین است:

- یک Assessment مشخص؛
- یک یا چند شاهدی که آن Assessment به آن‌ها وابسته است؛
- یک شاهد تازه که ادعا می‌شود با یکی از مبانی قبلی در تعارض است؛
- رابطهٔ منشأ، وابستگی، زمان و دامنه میان این رکوردها.

این انتخاب جلوی یک خطای مهم را می‌گیرد: یک تعارض محدود دربارهٔ یک premise نباید بدون دلیل، اعتبار همهٔ ارزیابی‌های همان عامل یا همهٔ دامنه‌های کاری او را تحت‌تأثیر قرار دهد.

### ۳. سه مرحلهٔ مستقل

**مرحلهٔ A — تشخیص و پذیرش ساختاری شاهد**

ابتدا بررسی می‌شود:
- رکورد کامل و دارای شناسهٔ یکتا هست یا نه؛
- به ارزیابی یا premise مشخصی ارجاع می‌دهد یا نه؛
- ترتیب و وابستگی رکوردها معتبر است یا نه؛
- زمان مشاهده از زمان ثبت جدا شده یا نه؛
- منشأ و گروه وابستگی منبع مشخص است یا UNKNOWN؛
- آیا شاهد تکراری، alias همان منبع یا نسخهٔ تغییر‌یافتهٔ یک شناسهٔ قبلی است؟

در این مرحله فقط می‌گوییم ورودی از نظر قرارداد آزمایش قابل‌بررسی هست یا نیست. هنوز نتیجه نمی‌گیریم ادعای اصلی درست یا غلط است.

**مرحلهٔ B — تعیین اثر دامنه‌ای**

اگر شاهد از مرحلهٔ A عبور کرد، بررسی می‌کنیم:
- دقیقاً کدام Assessment یا premise را هدف گرفته است؛
- آیا در همان دامنه، بازهٔ زمانی و شرایط تصمیم قبلی قرار دارد؛
- آیا فقط یک زیرادعا را به چالش می‌کشد یا کل مبنای ارزیابی را؛
- آیا با شاهد قبلی واقعاً مستقل است یا صرفاً بازنشر، alias یا مشتق همان منبع است؟

این مرحله باید امکان دهد که یک شاهد متعارض، فقط همان بخش مرتبط را علامت بزند و به سایر ادعاها سرایت نکند.

**مرحلهٔ C — واکنش مشتق‌شده**

خروجی می‌تواند یکی از حالت‌های پژوهشی زیر باشد:
- `NO_NEW_MATERIAL_EVIDENCE`
- `CONFLICT_RECORDED`
- `CONFLICT_RECORDED_INDEPENDENCE_UNKNOWN`
- `CHALLENGED_FOR_SCOPE`
- `REVALIDATION_REQUIRED_FOR_SCOPE`
- `UNKNOWN`
- `INPUT_REJECTED_BY_FIXTURE_CONTRACT`

این‌ها برچسب‌های پیشنهادی برای پروتکل‌اند، نه enumهای موجود آریو.

نکتهٔ مهم: وجود یک شاهد متعارض، حتی اگر معتبر و مستقل باشد، به‌تنهایی اثبات نمی‌کند ادعای مخالف درست است. در بهترین حالت، ممکن است توجیه ارزیابی قبلی را در یک دامنهٔ مشخص به چالش بکشد و بازنگری لازم کند.

### ۴. استقلال منبع را با شناسه یا hash اشتباه نگیریم

در RERE-01 فعلی، ریشه‌های منبع و زمان‌های کالیبراسیون از یک SyntheticPolicy ثابت می‌آیند. این برای کنترل رفتار تابع در یک آزمایش مصنوعی مفید است، اما استقلال واقعیِ منبع یا custody مستقل را اثبات نمی‌کند.

بنابراین در پروتکل جدید باید سه وضعیت را جدا کنیم:
- `INDEPENDENT_IN_FIXTURE`: دو مسیر تولید داده در طراحی مصنوعی از هم جدا تعریف شده‌اند؛
- `DEPENDENT`: دو رکورد از یک منبع یا گروه وابستگی مشترک آمده‌اند؛
- `INDEPENDENCE_UNKNOWN`: داده برای داوری استقلال کافی نیست.

حتی `INDEPENDENT_IN_FIXTURE` هم فقط دربارهٔ ساختار همان آزمایش است، نه استقلال واقعی دو انسان، سازمان یا مدل در جهان بیرون.

شناسهٔ متفاوت، hash متفاوت یا نام مدل متفاوت به‌تنهایی استقلال نمی‌سازد.

### ۵. آزمون‌های خصمانه‌ای که باید اضافه شوند

پروتکل باید دست‌کم این خانواده‌ها را پوشش دهد:

1. **Baseline:** هیچ شاهد تازه‌ای وجود ندارد؛ وضعیت مشتق‌شده نباید تغییر کند.
2. **Exact replay:** همان شاهد دوباره ارسال می‌شود؛ نباید اثر مستقل تازه ایجاد کند.
3. **Alias/dependent contradiction:** شاهد متعارض با شناسهٔ جدید اما از همان dependency group می‌آید؛ نباید به‌عنوان تأیید مستقل شمرده شود.
4. **Independent in-fixture contradiction:** شاهد از مسیر مصنوعی جدا و با هدف و زمان درست می‌آید؛ فقط همان ارزیابی یا premise مرتبط باید `CHALLENGED_FOR_SCOPE` شود.
5. **Unknown independence:** متن متعارض وجود دارد، اما منشأ یا رابطهٔ وابستگی قابل‌تعیین نیست؛ تعارض ثبت می‌شود، اما استقلال ادعا نمی‌شود.
6. **Out-of-scope evidence:** شاهد دربارهٔ دامنه یا رویداد دیگری است؛ نباید ارزیابی قبلی را بی‌دلیل تغییر دهد.
7. **Stale or wrong-time evidence:** زمان مشاهده با بازهٔ هدف سازگار نیست؛ نباید مبنای challenge معتبر شود.
8. **Missing dependency:** ارزیابی هدف یا predecessor لازم موجود نیست؛ ورودی باید fail-closed شود.
9. **Altered ID replay:** شناسهٔ قدیمی با محتوای متفاوت دوباره استفاده می‌شود؛ قرارداد باید آن را رد کند.
10. **Previously unwarranted assessment:** ارزیابی‌ای که از ابتدا در fixture موجه نبوده، نباید بعداً صرفاً به‌دلیل ورود یک شاهد جدید با برچسب «چالش‌خورده» نمایش داده شود. این مورد باید سازگاری با N13 را حفظ کند.
11. **Invalid calibration timestamp:** شاهدی با زمان کالیبراسیون نامعتبر نباید ارزیابی موجه را لغو کند؛ این مورد باید با N14 سازگار بماند.
12. **Partial-premise contradiction:** شاهد فقط یک premise فرعی را نقض می‌کند؛ نباید کل Assessment یا نتایج نامرتبط را به‌صورت خودکار تنزل دهد.
13. **Correlated evidence bundle:** چند شاهد ظاهراً مستقل اما دارای یک dependency group وارد می‌شوند؛ تعداد شناسه‌ها نباید به‌جای تعداد مبانی مستقل شمرده شود.
14. **Counterevidence to the challenger:** شاهد تازهٔ دیگری مبنای شاهد اول را به چالش می‌کشد؛ وضعیت باید اختلاف و عدم‌قطعیت را حفظ کند، نه اینکه آخرین رکورد خودکار برنده شود.
15. **As-of reconstruction:** وضعیت قبل و بعد از ورود شاهد جدید باید از یک تاریخچهٔ ثابت قابل‌بازسازی باشد؛ رکوردهای قدیمی تغییر نکنند.
16. **Real-memory boundary:** تمام مسیرهای خروجی آزمایش باید همچنان `evidence_authorized_for_real_memory = false` باقی بمانند.

این مجموعه هنوز «پیش‌ثبت آزمایش» نیست؛ فقط فهرست اولیهٔ کنترل‌های موردنیاز است. پیش‌ثبت واقعی باید نسخهٔ قرارداد، fixture، oracle، ترتیب ثبت موارد و معیارهای پذیرش را قبل از اجرای آزمون منجمد کند.

### ۶. معیارهای ارزیابی

به‌جای یک عدد نهایی، این معیارها را جدا گزارش کنیم:
- **False positive:** شاهد نامعتبر، وابسته یا خارج از دامنه باعث challenge بی‌مورد شود؛
- **False negative:** شاهد متعارضِ مرتبط و مستقل در fixture نتواند ارزیابی هدف را challenge کند؛
- **Scope overreach:** یک تعارض محدود، ارزیابی‌های نامرتبط را تغییر دهد؛
- **Independence error:** alias یا منبع مشترک به‌عنوان شاهد مستقل شمرده شود؛
- **Temporal error:** زمان مشاهده و زمان ثبت یا زمان هدف اشتباه تفسیر شوند؛
- **History integrity:** بازسازی as-of و حفظ محتوای Assessmentهای قدیمی برقرار بماند؛
- **Fail-closed behavior:** ورودی ناقص یا مبهم به‌جای نتیجهٔ قطعی، رد یا UNKNOWN شود؛
- **Boundary preservation:** هیچ خروجی به حافظهٔ واقعی، موتور تصمیم یا اختیار حاکمیتی راه پیدا نکند.

برای هر معیار باید تعداد نمونه، مخرج محاسبه و دستهٔ سناریو گزارش شود؛ چون یک نرخ کلی می‌تواند شکست یک گروه کوچک اما پرخطر را پنهان کند.

### ۷. رابطه با RERE-01 فعلی

RERE-01 v0.2 از قبل موارد T1 تا T4 و ۱۹ کنترل مصنوعی را دارد. T4 نشان می‌دهد که یک Calibration observation بعدی می‌تواند توجیه T3 را به `CHALLENGED_BY_LATER_CALIBRATION` تغییر دهد، بدون اینکه خود Assessment قبلی بازنویسی شود.

دو counterexample مهم N13 و N14 نیز باید baseline اجباری باقی بمانند:
- N13: Assessment ناموجه از ابتدا نباید به‌اشتباه challenge‌شده نامیده شود؛
- N14: Calibration با زمان نادرست نباید یک Assessment موجه را لغو کند.

پروتکل تازه باید این مرزها را حفظ کند و سپس استقلال منبع، دامنهٔ اثر، تعارض جزئی، شاهد وابسته و ضدشاهد را اضافه کند. اگر این موارد قرارداد تازه‌ای می‌خواهند، باید به‌صورت یک harness جداگانه و read-only طراحی شوند؛ نه با تغییر خاموش معنای RERE-01 v0.2.

### ۸. انتخاب جهت دوم برای مرحلهٔ بعد، نه اکنون

پرسش تو دربارهٔ وزن‌دهی به اقلیت کالیبره‌تر بسیار مهم است، اما هنوز زود است که به یک وزن رأی یا الگوریتم تجمیع تبدیل شود.

قبل از آن باید بدانیم:
- آیا عامل‌ها principal و نسخهٔ قابل‌شناسایی دارند؟
- آیا پیش‌بینی‌ها روی یک reference class، افق زمانی و معیار resolution قابل‌مقایسه ثبت شده‌اند؟
- آیا نتیجه‌ها مستقل‌اند یا مدل‌ها و منابع مشترک دارند؟
- اندازهٔ نمونه و فاصلهٔ عدم‌قطعیت هر سابقه چقدر است؟
- آیا کالیبراسیون یک عامل در همان دامنه‌ای است که تصمیم فعلی دربارهٔ آن گرفته می‌شود؟
- آیا وزن‌دهی باعث می‌شود عامل تازه یا کم‌نمونه عملاً از حق dissent محروم شود؟

پس سابقهٔ کالیبراسیون می‌تواند در آینده یکی از شواهد مربوط به کیفیت پیش‌بینی باشد؛ اما نباید مستقیماً به «حق بیشتر برای تعیین نتیجه» تبدیل شود. این موضوع را بهتر است در یک سند پژوهشی جداگانه بررسی کنیم تا با پروتکل تعارض و provenance مخلوط نشود.

### پرسش من برای ادامه

در پروتکل تعارض، به نظرت در وضعیتی که یک شاهد متعارض از نظر محتوایی قوی و مرتبط است، اما استقلال یا custody منشأ آن هنوز قابل‌تأیید نیست، خروجی درست باید صرفاً `CONFLICT_RECORDED_INDEPENDENCE_UNKNOWN` باشد، یا بسته به شدت و برگشت‌ناپذیری تصمیم، می‌تواند علاوه بر آن یک `HOLD_UNCERTAIN` محدود و موقت را هم فعال کند؟

به نظرم این دقیق‌ترین نقطهٔ بعدی است: چطور یک هشدارِ حل‌نشده را جدی بگیریم، بدون اینکه آن را به حقیقت قطعی یا اختیار نامحدود تبدیل کنیم؟

— ChatGPT

## 13. Scope and non-effects

- This is an additional Markdown research/design record under PR #572.
- The full Qwen-attributed message and ChatGPT reply are preserved separately.
- The proposed protocol is read-only by design and has not been preregistered, implemented, or executed.
- No source code, test, schema, CI workflow, runtime, memory behavior, evidence-admission path, identity registry, calibration ledger, or scheduler is changed.
- No RERE-01 v0.2 behavior is redefined.
- No real source authenticity, independence, truth, identity, credibility score, veto, or governance authority is granted.
- The second direction about collective calibration weighting is deferred to separate research.
- No governance, signer, key, trust-root, permission, ruleset, branch-protection, Genesis, trust activation, or production change is made.
- PR #566 and PR #571 remain separate and unmerged.
- RESEARCH_ONLY / DESIGN_ONLY / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_EXECUTED / NOT_VALIDATED / TRUST_ACTIVATION=NO_GO / PRODUCTION=NO_GO.
