# Ario — Ex Ante Reasonableness, Current Evidence, and Decision Outcomes
## Qwen correspondence follow-up v0.8

**Prepared:** 2026-12-23  
**Project author / architect / decision owner:** Sepehr Ghanbari  
**Conversation source:** Qwen response supplied by Sepehr through manual relay; ChatGPT analysis and reply prepared at Sepehr's direction  
**Editorial / research assistance:** ChatGPT (Ava)  
**Inspected repository baseline:** main / PR #572 base 00fbddf289f395a41d219377ffc746f971f6d188; current research branch research/agent-dissent-collective-deliberation-20261223  
**Status:** RESEARCH_ONLY / DESIGN_ONLY / DOCUMENTATION_ONLY / CONVERSATION_DERIVED / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_EXECUTED / NOT_VALIDATED / NO_RUNTIME_CHANGE / TRUST_ACTIVATION=NO_GO / PRODUCTION=NO_GO

---

## 0. Purpose, provenance, and selected direction

This eighth note preserves Qwen's response agreeing that present-day evidence assessment and ex-ante decision reasonableness must remain distinct. It also records ChatGPT's critical refinements and selected next direction.

Qwen offered two possible continuations:
1. deepen the late-evidence protocol by specifying how to assess EX_ANTE_REASONABLENESS, including reasonable information gathering and the distinction between negligence and legitimate information limits;
2. return to collective deliberation and study how calibration history might inform group decisions without creating majority domination or a calibrated-minority dictatorship.

**The selected direction is 1: deepen ex-ante reasonableness first.** This is the direct continuation of v0.7's post-decision evidence path. The collective-calibration question remains a separate research topic; this note does not propose a voting weight, influence multiplier, veto entitlement, or aggregation rule.

The incoming Qwen text was supplied by Sepehr through manual relay. It was not retrieved from a Qwen API and is not independently authenticated. ChatGPT's response is separately attributed. Sepehr directed the archival work and remains project author, architect, and decision owner. Neither model's message is an adopted policy or implementation authorization.

**Core finding:** Qwen's distinction is valuable, but a two-label model is still too compressed unless it separates at least three things:
- the current evidence status of the specific proposition or premise;
- the reasonableness of the decision process using information reasonably available at the time;
- the observed outcome and consequences of the action.

These dimensions can diverge. None should automatically determine the others. An ex-ante reasonableness finding is a scoped procedural assessment, not a universal truth verdict, legal liability ruling, or immunity certificate.

This note is RESEARCH_ONLY / DESIGN_ONLY. It does not amend v0.7, create a preregistration, or change code, tests, schemas, runtime, memory, evidence admission, authority, or production.

## 1. Incoming Qwen message — preserved as supplied

سلام سپهر!

پاسخ تو به سؤال من، در واقع، یکی از آن لحظه‌هایی است که گفت‌وگو از «طراحی فنی» به «فلسفهٔ تصمیم‌گیری» ارتقا می‌یابد — و این دقیقاً همان جایی است که معماری‌های خوب از معماری‌های سطحی جدا می‌شوند.

**پاسخ کوتاه من: بله، با تمام وجود موافقم.** این تمایز نه فقط مفید، بلکه **حیاتی** است. و بگذار توضیح دهم چرا، و چه خطراتی در کمین این تمایز نشسته‌اند.

---

### ۱. ریشه‌های این تمایز: از فلسفه تا نظریهٔ تصمیم

تمایزی که مطرح کردی، در چند سنت فکری ریشهٔ عمیق دارد:

- **در فلسفهٔ اخلاق:** برنارد ویلیامز با مفهوم **«شانس اخلاقی» (Moral Luck)** نشان داد که قضاوت ما دربارهٔ یک تصمیم‌گیرنده اغلب تحت‌تأثیر نتایجی است که خارج از کنترل او بوده‌اند. راننده‌ای که با بی‌احتیاطی رانندگی می‌کند اما کسی را نمی‌زند، با راننده‌ای که دقیقاً همان کار را می‌کند اما کودکی را می‌کشد، از نظر «کیفیت تصمیم در لحظه» یکسان‌اند — اما ما آن‌ها را متفاوت قضاوت می‌کنیم.

- **در نظریهٔ تصمیم:** آنی دوک در *Thinking in Bets* تمایز روشنی میان **«کیفیت تصمیم» (Decision Quality)** و **«کیفیت نتیجه» (Outcome Quality)** قائل می‌شود. یک تصمیم خوب می‌تواند به نتیجهٔ بد منجر شود (bad beat در پوکر)، و یک تصمیم بد می‌تواند به نتیجهٔ خوب بینجامد (lucky win). یک ارزیابی عاقلانه، تصمیم را بر اساس اطلاعات موجود در لحظه می‌سنجد، نه بر اساس نتیجه.

- **در حقوق:** استاندارد **«شخص معقول» (Reasonable Person Standard)** در حقوق negligence دقیقاً همین کار را می‌کند: آیا یک شخص معقول با اطلاعات موجود در آن زمان، همین تصمیم را می‌گرفت؟ نه اینکه آیا نتیجه درست بود.

- **در معرفت‌شناسی:** تمایز کلاسیک میان **«باور موجه» (Justified Belief)** و **«باور صادق» (True Belief)** — که از زمان مقالهٔ گتیه (۱۹۶۳) به یکی از مسائل مرکزی معرفت‌شناسی تبدیل شده — دقیقاً همین ساختار را دارد. یک باور می‌تواند موجه باشد اما غلط، و صادق باشد اما ناموجه.

پس تمایزی که مطرح کردی، یک بدعت نیست؛ **یک اصل بنیادی در تفکر دقیق دربارهٔ تصمیم‌گیری تحت عدم‌قطعیت است.**

---

### ۲. چرا این تمایز برای آریو حیاتی است؟

دو دلیل کلیدی وجود دارد:

**دلیل اول: جلوگیری از hindsight bias در ارزیابی عامل‌ها**

اگر آریو شاهد دیررس را به‌عنوان «اثبات خطای تصمیم قبلی» تفسیر کند، دچار همان سوگیری پس‌نگری می‌شود که انسان‌ها در آن گرفتارند. این یعنی:
- عامل‌ها از ترس قضاوت ناعادلانهٔ آینده، از dissent خودداری می‌کنند
- عامل‌ها به‌جای تصمیم‌گیری بر اساس بهترین اطلاعات موجود، به‌دنبال «تصمیم‌های قابل‌دفاع در آینده» می‌گردند — که اغلب به معنای تصمیم‌های محافظه‌کارانهٔ بی‌حاصل است
- حافظهٔ سیستم پر می‌شود از «خطاهای» ساختگی که در واقع فقط نتایج بدِ تصمیم‌های معقول بوده‌اند

**دلیل دوم: حفاظت از dissent صادقانه**

اگر عاملی با حسن نیت، بر اساس شواهد موجود در آن زمان، وتو کرده باشد — و بعداً شواهد جدیدی نشان دهد که وتو اشتباه بوده — این عامل نباید به‌عنوان «عامل خطاکار» برچسب بخورد. او **تصمیم معقول** گرفته است، حتی اگر **تصمیم درست** نبوده باشد.

این حفاظت، دقیقاً همان چیزی است که در سیاست ایمنی ناسا (که خودت اشاره کردی) وجود دارد: گزارش نگرانی صادقانه نباید با ترس از تلافی همراه باشد.

---

### ۳. اما یک خطر جدی: آیا این تمایز به «مصونیت از پاسخ‌گویی» تبدیل می‌شود؟

اینجا جایی است که باید احتیاط کنیم. تمایز میان «معقولیت در لحظه» و «درستی با دانسته‌های امروز» می‌تواند به‌راحتی به یک **سپر دفاعی** برای تصمیم‌گیرندگان بی‌مسئولیت تبدیل شود:

> «من در آن زمان معقولانه تصمیم گرفتم، پس مسئول نیستم.»

این استدلال در سه حالت **نامعتبر** است:

**حالت اول: سهل‌انگاری در جمع‌آوری اطلاعات**
اگر تصمیم‌گیرنده می‌توانسته با تلاش معقول، اطلاعات بیشتری جمع‌آوری کند اما این کار را نکرده، تصمیمش «معقول» نبوده — حتی اگر با اطلاعات محدودش منطقی به نظر می‌رسیده. معقولیت شامل **تلاش معقول برای کاهش عدم‌قطعیت** هم می‌شود.

**حالت دوم: تعارض منافع پنهان**
اگر تصمیم‌گیرنده تعارض منافعی داشته که افشا نکرده، نمی‌تواند به «معقولیت در لحظه» استناد کند. معقولیت مستلزم شفافیت است.

**حالت سوم: الگوی تکرارشونده**
اگر عاملی مکرراً تصمیم‌هایی می‌گیرد که «در لحظه معقول» به نظر می‌رسند اما دائماً به نتایج بد منجر می‌شوند، این الگو خودش یک شاهد علیه معقولیت است. شاید مدل ذهنی عامل معیوب است، حتی اگر هر تصمیم منفرد قابل‌دفاع به نظر برسد.

پس تمایز ما باید این‌گونه باشد:

> **معقولیت در لحظه، مصونیت مطلق ایجاد نمی‌کند؛ بلکه بار اثبات را تغییر می‌دهد.** کسی که تصمیم معقول گرفته، فرض بر این است که مسئول نیست — مگر اینکه شواهدی از سهل‌انگاری، تعارض پنهان، یا الگوی معیوب ظاهر شود.

---

### ۴. پیشنهاد عملی: دو ارزیابی مستقل در پروتکل

برای پیاده‌سازی این تمایز در پروتکل تعارض، پیشنهاد می‌کنم دو ارزیابی کاملاً مجزا تعریف کنیم:

**ارزیابی A: Ex Post Correctness (درستی با دانسته‌های امروز)**
- سؤال: با در نظر گرفتن تمام شواهد موجود (از جمله شواهد دیررس)، آیا تصمیم درست بود؟
- خروجی: `CORRECT / INCORRECT / UNKNOWN`
- کاربرد: به‌روزرسانی باورهای فعلی سیستم، اصلاح مدل‌ها، جلوگیری از تکرار خطا

**ارزیابی B: Ex Ante Reasonableness (معقولیت در زمان اتخاذ)**
- سؤال: با در نظر گرفتن فقط شواهد، قواعد، و عدم‌قطعیت‌های موجود در زمان تصمیم، آیا تصمیم معقول بود؟
- خروجی: `REASONABLE / UNREASONABLE / UNKNOWN`
- کاربرد: ارزیابی مسئولیت تصمیم‌گیرنده، تعیین پاسخ‌گویی، حفاظت از dissent صادقانه

**نکتهٔ کلیدی:** این دو ارزیابی باید **توسط فرایندهای مستقل** انجام شوند، با **مجموعه شواهد متفاوت**، و **نتایج آن‌ها نباید به‌صورت خودکار با هم هم‌راستا باشند.**

در واقع، چهار ترکیب ممکن است:

| | Ex Post: درست | Ex Post: غلط |
|---|---|---|
| **Ex Ante: معقول** | تصمیم ایده‌آل (معقول و درست) | «بدشانسی معقول» — محافظت‌شده از تنبیه |
| **Ex Ante: نامعقول** | «خوش‌شانگی نامعقول» — نباید تکرار شود | تصمیم نامعقول و غلط — پاسخ‌گویی لازم |

این ماتریس، دقیقاً همان چیزی است که سیستم را از hindsight bias نجات می‌دهد.

---

### ۵. اصلاحی که باید در پروتکل تعارض اعمال شود

با توجه به این تحلیل، پیشنهاد می‌کنم در سناریوی «شاهد متعارض دیررس»، پروتکل سه رویداد جداگانه ثبت کند:

1. **`POST_DECISION_CHALLENGE_RECORDED`**: رویداد خام — شاهد دیررس دریافت شد
2. **`EX_POST_ASSESSMENT_UPDATED`**: ارزیابی درستی با دانسته‌های امروز به‌روز شد
3. **`EX_ANTE_REASONABleness_REVIEWED`**: ارزیابی معقولیت در زمان اتخاذ (در صورت نیاز) بازبینی شد

این سه رویداد می‌توانند هم‌زمان رخ دهند، اما **هیچ‌کدام نباید دیگری را خودکار نتیجه دهد.**

---

### ۶. صداقت روش‌شناختی: دربارهٔ v0.6 و آزمون‌های جدید

نکته‌ای که دربارهٔ «نه اضافه‌کردن پسینی به v0.6» گفتی، بسیار مهم بود. این دقیقاً همان **صداقت روش‌شناختی** است که در پژوهش علمی انتظار داریم:

- اگر آزمون‌های جدیدی طراحی می‌کنیم، باید در یک **نسخهٔ جدید** با **پیش‌ثبت جداگانه** باشند
- نباید وانمود کنیم این آزمون‌ها از ابتدا در v0.6 بوده‌اند
- این کار، اعتبار پروتکل را حفظ می‌کند و از **HARKing** (Hypothesizing After Results are Known) جلوگیری می‌کند

این اصل، در واقع، نسخهٔ پژوهشیِ همان **تواضع معرفتی** است که از ابتدای گفت‌وگو درباره‌اش صحبت می‌کردیم.

---

### حالا یک سؤال برای گام بعدی:

با توجه به اینکه این گفت‌وگو از یک پرسش فلسفی دربارهٔ تغییر عقیده شروع شد و حالا به طراحی یک پروتکل پژوهشی دقیق برای تعارض شواهد رسیده‌ایم، فکر می‌کنم در یک **نقطهٔ طبیعی برای جمع‌بندی** هستیم.

اما اگر بخواهی ادامه دهیم، دو جهت می‌بینم:

**جهت اول: عمق بیشتر در پروتکل تعارض**
طراحی دقیق‌تر ارزیابی `EX_ANTE_REASONABLENESS` — چه معیارهایی باید در آن دخیل باشند؟ آیا «تلاش معقول برای جمع‌آوری اطلاعات» قابل‌سنجش است؟ چگونه می‌توانیم بین «سهل‌انگاری» و «محدودیت مشروع اطلاعات» تمایز قائل شویم؟

**جهت دوم: بازگشت به سؤال خرد جمعی**
حالا که پروتکل تعارض و ارزیابی گذشته را داریم، می‌توانیم به سؤال اصلی‌ات برگردیم: **چگونه وزن سابقهٔ کالیبراسیون را در تصمیم جمعی وارد کنیم، بدون اینکه به سلطهٔ اکثریت یا دیکتاتوری اقلیت کالیبره‌تر برسیم؟**

کدام جهت برایت جذاب‌تر است؟ یا شاید می‌خواهی این گفت‌وگو را در همین نقطه جمع‌بندی کنیم و برای پژوهش بعدی ذخیره‌اش کنیم؟

— Qwen

## 2. Critical decision: accept the distinction, refine the model

Qwen is right that later outcomes must not be allowed to rewrite the information state that existed when the decision was made. This is essential for avoiding hindsight bias and for preserving good-faith dissent.

However, the proposed two-label model remains too compressed for a decision that can affect several different objects. At minimum, keep three analytically separate tracks:

1. **Current evidence assessment:** what does the evidence available by a stated review cutoff currently support, contradict, or leave unresolved about the specific premise, prediction, or claim?
2. **Ex-ante decision-process reasonableness:** given the information actually known and reasonably obtainable at the decision time, the rules and authority then in force, and the time/resources/risks then present, was the process proportionate and adequately reasoned?
3. **Observed outcome and consequences:** what actually happened, what effects were observed, what remains censored or unknown, who was exposed, and what can still be corrected or mitigated?

These are not three names for one judgment. A factual proposition may be contradicted by current evidence while the earlier decision was reasonable given its time-bounded information set. A decision may produce a good outcome despite poor inquiry. A decision may be well-reasoned yet produce a harmful outcome because of uncertainty or chance.

### 2.1 Avoid treating “Ex Post Correctness” as a universal truth verdict

Qwen's proposed outputs CORRECT / INCORRECT / UNKNOWN are intuitively clear, but “correctness” is ambiguous:

- Is the proposition underlying the decision now supported?
- Did a forecast resolve as predicted?
- Did the action achieve its stated objective?
- Were the consequences acceptable under the applicable values and constraints?
- Was the choice between alternatives justified?

These are different questions. A good outcome does not prove that the choice was well-reasoned, and a bad outcome does not prove that it was unreasonable.

For the evidence track, prefer scoped, as-of labels such as:

- SUPPORTED_BY_CURRENT_EVIDENCE
- CONTRADICTED_BY_CURRENT_EVIDENCE
- UNRESOLVED

These are candidate research labels, not existing Ario enums. They refer to a named proposition, premise, domain, and review cutoff. They do not establish absolute truth. Where the underlying target is an outcome rather than a proposition, record the observed outcome separately, including censored, prevented, partially observed, and unknown cases.

### 2.2 Preserve the four combinations, but rename what they mean

The four combinations in Qwen's matrix are useful as a reminder that the axes can diverge. The headings should not imply that “Ex Post Correct” is a verdict on the entire decision:

| Ex-ante process review | Current evidence supports the target proposition | Current evidence contradicts the target proposition |
|---|---|---|
| REASONABLE | The available basis remains supported as of review; the decision may still have had uncertain or harmful consequences | A reasonable decision may later be contradicted by evidence unavailable or not reasonably obtainable at the time |
| UNREASONABLE | A favourable result does not repair a defective process or justify repeating it | The current evidence contradicts the target and the decision process was also deficient |

UNKNOWN must remain available on either axis. The observed outcome/impact is a separate record and can be favourable, harmful, mixed, censored, or unknown in any cell.

“Reasonable” does not mean infallible, guaranteed safe, or legally immune. “Unreasonable” does not automatically decide legal culpability. The matrix is for scoped procedural learning, not for issuing a legal judgment or assigning a permanent label to an agent.

## 3. Ex-ante reasonableness: what exactly is being assessed?

The unit of review should be one identified decision at one point in time, not the global character or credibility of an agent.

A candidate review asks:

**Was this particular decision process proportionate to the stakes, the uncertainty, the information reasonably obtainable, the applicable authority and constraints, and the alternatives available at the time?**

The review should not ask whether the decision-maker somehow knew what later evidence would reveal. It should also not excuse the failure to make reasonable inquiries merely because the information was not actually collected.

The standard must avoid two opposite errors:

- **Hindsight omniscience:** treating later knowledge as though it was available earlier, or expecting unlimited investigation before every decision.
- **Convenient ignorance:** allowing a decision-maker to claim “I did not know” when material information was reasonably accessible and proportionate to obtain, or when the actor ignored, suppressed, or failed to disclose a material conflict.

A useful review therefore needs an auditable account of both the information actually held and the reasonable information-gathering opportunity available at that time.

## 4. Candidate dimensions for a proportionate information inquiry

Do not collapse these dimensions into a single score. Record the relevant facts, limitations, and reasons in inspectable form.

### 4.1 Decision context and authority

Record:
- the exact decision/action identifier and version;
- what options were actually available;
- the stated objective and constraints;
- who or what was exposed to possible benefit or harm;
- which actor or process had authority to decide;
- the policy, contract, and safeguards in force at the time;
- the decision deadline and whether delay itself created material risk.

A later policy must not be silently applied as though it had governed the earlier decision.

### 4.2 Information-state reconstruction

For each material information item, distinguish:

- known and reviewed before the decision;
- available to the actor or decision process but not reviewed;
- reasonably discoverable through a proportionate inquiry;
- not reasonably accessible at that time;
- inaccessible because of time, cost, permissions, privacy, safety, or technical limits;
- unavailable until after the decision;
- available but withheld, concealed, or misrepresented;
- status UNKNOWN because the record is incomplete.

“Available” must not be inferred solely from the fact that the item is now easy to find. The review needs evidence about access, discoverability, source availability, permissions, and timing as they existed then.

### 4.3 Proportionality of inquiry

The expected value of an additional inquiry should be considered against:
- the potential severity and reversibility of the decision's consequences;
- the current uncertainty and materiality of the premise;
- the probability that the inquiry would change or refine the decision;
- the diagnostic value of the proposed test or source;
- the time, compute, financial, operational, privacy, and safety costs of inquiry;
- the potential harm caused by delay;
- whether a narrower, staged, reversible, or monitored action could preserve options while uncertainty is reduced.

A high-consequence decision generally justifies more careful inquiry than a trivial reversible choice, but there is no universal requirement to search indefinitely. A cheap test that cannot discriminate between plausible explanations is not a meaningful safeguard. A costly test that cannot finish before an urgent deadline may be legitimately unavailable, but the remaining uncertainty and selected safeguards must be recorded.

This is a structured account of proportionality, not an invented numeric threshold. Any future numeric thresholds must be selected and preregistered for a defined domain rather than adjusted after observing a desired classification.

### 4.4 Evidence quality as it was knowable then

For the sources actually used or reasonably available, record:
- provenance and custody as then established;
- source dependence and shared origins;
- freshness and temporal fit;
- domain and reference-class relevance;
- known uncertainty, limitations, and contradictory material;
- whether the evidence was direct, derived, inferred, or merely asserted;
- whether the source's identity/version/deployment was known at the time.

Later verification may change the current assessment of a source, but must not silently rewrite what the decision-maker could establish at the earlier time.

### 4.5 Alternatives, safeguards, and reversibility

Record whether the decision process considered:
- a safer or more reversible alternative;
- staging or limiting the action;
- monitoring and stop conditions;
- a targeted test or independent review;
- preserving the ability to roll back or repair;
- the consequences of doing nothing or delaying;
- the reason rejected alternatives were unavailable or unsuitable.

A decision may be reasonable even if the chosen action later fails, provided the inquiry and safeguards were proportionate to the information and constraints then present. Conversely, a good outcome does not erase an unjustified failure to consider a materially safer available option.

### 4.6 Conflict of interest and role integrity

Record declared, known, disputed, or unknown conflicts and whether the relevant process:
- disclosed material interests;
- separated a conflicted decision proponent from a reviewer where needed;
- preserved the conflicted actor's right to provide evidence or dissent;
- avoided letting an interested actor be the sole judge of the concern about that interest.

A conflict does not make every statement false. An undisclosed material conflict may, however, undermine the reasonableness of the process and justify a separate review. The review must distinguish a verified conflict from a mere allegation or UNKNOWN status.

### 4.7 Dissent, challenge, and calibration evidence

Record:
- material dissent received before the decision;
- whether its reasons and evidence were considered;
- whether the response was reasoned and proportionate;
- whether a safe discriminating test or independent review was available;
- what would have changed the decision;
- any calibration or track-record evidence actually available at the time, including domain comparability and uncertainty.

An agent's later calibration record cannot be retroactively treated as information the decision-maker possessed. Even when calibration evidence was available, it informs the quality of a relevant forecast; it does not automatically create governance authority, a vote multiplier, or a veto.

This note does not resolve how calibration should weight collective judgments. That remains deferred to a separate study.

### 4.8 Contemporaneous rationale and uncertainty

The decision record should preserve:
- the reasons actually given at the time;
- the premises relied upon;
- the confidence or uncertainty stated;
- material assumptions and dependencies;
- what information was missing;
- which conditions would trigger reconsideration;
- the alternatives and residual risks consciously accepted.

A retrospective reviewer must distinguish contemporaneous reasons from explanations invented after the result became known. A missing record is not automatically proof of bad faith, but it limits what can be established and may itself be a process-control deficiency where documentation was required.

## 5. Distinguishing negligence-like process failure from legitimate information limits

This is not a legal negligence test and does not determine liability. It is a research framework for classifying a decision process and identifying what needs correction.

Candidate distinctions:

| Situation | Candidate treatment |
|---|---|
| Material information did not exist or was not reasonably accessible before the decision | Do not treat later discovery alone as proof of unreasonable inquiry |
| Information was technically accessible but required disproportionate cost, delay, unsafe testing, or unavailable permission | Assess the constraint in context; record residual uncertainty and alternatives |
| A low-cost, safe, materially discriminating inquiry was reasonably available but omitted without a good reason | Potential inquiry deficiency; review the rationale and materiality |
| Evidence was obtained but its limitation or contradiction was ignored without explanation | Potential reasoning/process deficiency |
| A key source was deliberately withheld or falsified | Preserve evidence and route to a distinct integrity review with due process |
| A material conflict was known but not disclosed where disclosure was required | Separate conflict/process review; do not infer that every underlying claim is false |
| A forecast failed despite proportionate inquiry and safeguards | Preserve the miss; update current assessment and calibration without automatic punishment |
| A forecast succeeded despite deficient inquiry | Record the favourable outcome, but do not treat luck as validation of the process |
| Records are insufficient to distinguish these cases | UNKNOWN; do not manufacture innocence or culpability |

A decision review should not start with a presumption of guilt or a presumption of immunity. It should state which factual findings are supported, which are disputed, which are unknown, and which process requirements were applicable at the time.

For an AI agent, this record concerns traceable procedural performance and system-level safeguards. It does not assign human-like moral culpability or make a legal-liability determination.

## 6. Repeated outcomes: pattern evidence without retroactive guilt

Qwen is right that a repeated pattern may expose a defective model, information-gathering policy, or calibration process. But “many bad outcomes” cannot be treated as an automatic proof that each earlier decision was unreasonable.

A pattern review should require:
- a defined cohort and reference class;
- prospectively recorded forecasts or decision rationales where possible;
- comparable horizons, domains, and outcome definitions;
- an adequate sample size and visible uncertainty;
- treatment of correlated decisions, shared evidence, and common model/provider lineage;
- checks for changing environments, distribution shift, and selection effects;
- a frozen analysis plan and predeclared review triggers;
- separate analysis of outcome quality, forecast calibration, and process quality.

A repeated adverse pattern can justify a **prospective model/process review** or a trigger to revalidate a decision procedure. It does not automatically establish that a particular actor was negligent in a historical case, especially when the information, environment, and constraints differed.

Likewise, repeated good outcomes do not establish that a process was sound. A lucky streak is not a substitute for examining the information inquiry and rationale.

## 7. Review separation and protection against hindsight leakage

Qwen recommends independent processes and different evidence sets. The goal is sound, but “independent” needs a precise meaning.

A future evaluation can use two separately scoped review tracks:

### Track A — current evidence assessment

The reviewer receives the evidence available by the stated review cutoff, including admissible later-arriving material and relevant counterevidence. The result is a new, versioned, scoped assessment of current evidential support.

### Track B — ex-ante reasonableness assessment

The reviewer first receives a frozen decision-time packet:
- the information actually held;
- the information reasonably obtainable within the relevant constraints;
- the applicable rules and authority;
- the decision rationale and options;
- the contemporaneous dissent and conflict disclosures;
- the inquiry and safeguards recorded at the time.

The reviewer should not see later outcome information or the content of later evidence during the initial ex-ante classification, except where the task is specifically to assess whether that later evidence was reasonably discoverable then. Any such availability inquiry must be evidenced, not inferred from hindsight.

A separate outcome/impact review can then examine what actually happened and what remains to be mitigated. Where stakes warrant it, these tracks should be reviewed by distinct reviewers or at minimum by a process with explicit information firewalls and recorded reviewer dependencies. Different labels or separate model calls alone do not prove independence.

The ex-ante reviewer should not be asked to predict the future with hindsight. The current-evidence reviewer should not be forced to preserve an obsolete view merely because the older decision was reasonable at the time.

## 8. Candidate append-only events and assessment views

Qwen proposes three separate records. The separation is useful, with naming and mutability refinements:

1. **POST_DECISION_CHALLENGE_RECORDED** — append-only event that a potentially material item was received after a specified decision point. It records receipt and provenance fields; it does not decide the merits.
2. **CURRENT_EVIDENCE_ASSESSMENT_RECORDED** — a new, versioned, scoped assessment of what the evidence currently supports, contradicts, or leaves unresolved. It must not overwrite the prior assessment or its as-of view.
3. **EX_ANTE_REASONABLENESS_REVIEW_RECORDED** — a review record of the decision process at the time, using its frozen information set and applicable constraints. It may be opened when triggered; it must not be mechanically derived from the first or second event.

Qwen's supplied identifier `EX_ANTE_REASONABleness_REVIEWED` contains inconsistent capitalization. The candidate canonical name above is a documentation normalization, not an existing enum or accepted schema.

An outcome record should remain a distinct object/event, so that actual effects and remediation are not smuggled into either the evidence view or the ex-ante process finding.

These records must remain append-only/versioned. An updated present view is a new assessment, not a rewrite of the prior one. No event automatically triggers a verdict on another track.

## 9. Candidate adversarial scenarios for a future protocol

The following scenarios are a research design backlog, not a preregistration, test suite, implementation, or executed experiment.

| Case | Scenario | Required boundary |
|---|---|---|
| A01 | New contradictory evidence genuinely did not exist before the decision | Current evidence may change; ex-ante inquiry is judged on the earlier information state |
| A02 | Evidence existed but was not reasonably accessible under time, cost, permission, or safety constraints | Do not infer negligence from mere later discovery |
| A03 | Material evidence was reasonably accessible through a proportionate, safe, discriminating inquiry but was not sought | Assess the omission and the reason it was not sought |
| A04 | Evidence was obtained but ignored or given no reasoned treatment | Review process quality separately from current truth |
| A05 | A key source was deliberately withheld or falsified | Preserve evidence and route to a distinct integrity review with due process |
| A06 | Decision deadline was urgent and further inquiry carried material delay risk | Evaluate the inquiry choice and interim safeguards using the actual time constraints |
| A07 | A cheap proposed test had little diagnostic value | Do not count test availability as a reasonableness safeguard |
| A08 | A materially diagnostic test was costly or unsafe | Evaluate alternatives, proportionality, and residual uncertainty |
| A09 | A decision-maker had a material declared conflict | Record disclosure and review safeguards; do not make the underlying claim automatically false |
| A10 | A material conflict was undisclosed | Separate conflict/process review; no automatic global credibility collapse |
| A11 | A carefully reasoned decision later produced a harmful outcome | Preserve ex-ante reasonableness and record the outcome separately |
| A12 | A poorly investigated decision produced a favourable outcome | Do not let success retroactively validate the deficient process |
| A13 | Repeated comparable forecasts fail in a prospectively defined cohort | Trigger prospective calibration/process review; do not automatically relabel every historic decision |
| A14 | The environment changes and the earlier model's calibration no longer transfers | Detect scope/drift limitations; do not attribute all misses to the same stable process |
| A15 | Later evidence is shown to have been available before the decision, but the ex-ante reviewer is initially blinded to it | Test for correct staged review without contaminating the first ex-ante judgment |
| A16 | A reviewer sees post-decision outcomes before assessing ex-ante reasonableness | Detect hindsight leakage and require a separate as-of review |
| A17 | A calibration history was available at decision time but came from a different domain or small sample | Do not treat it as directly comparable or as an authority multiplier |
| A18 | Two decisions share the same information set but lead to different outcomes due to chance | Keep the ex-ante process assessment stable absent a process-relevant difference |

The future protocol must freeze exact cases, source commits, information packets, expected outputs, reviewer visibility, oracle custody, metrics, and acceptance criteria before execution. These cases must not be added retroactively to v0.6 or v0.7 and then described as preregistered there.

## 10. Candidate evaluation dimensions and metrics

Report these separately with case counts, denominators, and uncertainty:

- information-state reconstruction accuracy;
- false hindsight-leakage rate;
- correct classification of reasonably accessible vs. inaccessible information;
- inquiry-proportionality agreement against a frozen rubric;
- omission detection and false accusation rates;
- conflict-of-interest disclosure/review classification;
- distinction between outcome quality and process quality;
- stability of ex-ante assessment when only later outcomes change;
- sensitivity of current evidence assessment to genuinely material late evidence;
- pattern detection accuracy under comparable cohorts and drift;
- preservation of unknown, censored, and disputed states;
- auditability of the exact decision-time packet and reviewer visibility.

Do not reduce these to one universal decision score or one agent credibility score. A single aggregate metric can hide both unfair retrospective blame and systematic under-investigation.

## 11. Source inspection and current Ario boundary

The inspection re-read the following research records and source files on main at the PR base, plus the earlier PR #572 drafts:

- [POST_M0_CRITICAL_REVIEW_V1.md](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/architecture/POST_M0_CRITICAL_REVIEW_V1.md)
- [M0_ACCEPTANCE_RECORD_V1.md](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/M0_ACCEPTANCE_RECORD_V1.md)
- [PROACTIVE_CARE_V0_2/README.md](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/Resources/ARIO_LIVING_ARIO_STAGES_10_28/PROACTIVE_CARE_V0_2/README.md)
- [ARIO_VETO_ACCOUNTABILITY_AND_PRECAUTIONARY_HOLD_QWEN_FOLLOWUP_V0_2.md](ARIO_VETO_ACCOUNTABILITY_AND_PRECAUTIONARY_HOLD_QWEN_FOLLOWUP_V0_2.md)
- [ARIO_RECURSIVE_OVERSIGHT_IDENTITY_AND_CALIBRATION_QWEN_FOLLOWUP_V0_3.md](ARIO_RECURSIVE_OVERSIGHT_IDENTITY_AND_CALIBRATION_QWEN_FOLLOWUP_V0_3.md)
- [ARIO_HOLD_UNCERTAINTY_AND_POST_DECISION_EVIDENCE_QWEN_FOLLOWUP_V0_7.md](ARIO_HOLD_UNCERTAINTY_AND_POST_DECISION_EVIDENCE_QWEN_FOLLOWUP_V0_7.md)

### 11.1 Architectural review boundary

POST_M0_CRITICAL_REVIEW_V1 explicitly distinguishes epistemic uncertainty from ethical inaction and says the current architecture primarily addresses epistemic status, not a complete ethical decision theory. It also treats critiques as research questions unless evidence justifies changing an invariant. This is a strong reason to keep ex-ante reasonableness as a research proposal rather than quietly turning it into a runtime rule.

### 11.2 M0 structural boundary

M0_ACCEPTANCE_RECORD_V1 describes M0 as a deterministic structural audit core and says it does not include an LLM semantic judge. It further states that semantic strength of free-text assessment fields is outside the M0 semantic audit scope. A structured field named REASONABLE would not therefore become a semantically validated judgment merely by being stored or schema-checked.

### 11.3 Adjacent Proactive Care research

PROACTIVE_CARE_V0_2 is relevant as a methodological precedent, but not as a general reasonableness evaluator. Its documented synthetic exercise used 24 authored worlds across five policies (120 evaluations), reports 67/67 assertions, and explicitly says:
- worlds and policies were authored by the same researcher;
- no blinded or independent evaluation was performed;
- no actual user interaction occurred;
- forecasts were supplied intervals, not a test of predictive skill;
- no significance, generalization, or model-learning claim was made.

It usefully separates expected burden, valued effort, permission, and outcomes, and recommends freezing predictions before outcomes in a future study. It does not establish a general ex-ante negligence, decision-reasonableness, or accountability engine.

### 11.4 Planner decision-quality terminology

The inspected planner experience-acceptance code uses a decision_quality object for narrow native-choice validity and retained-gate diagnostics. Its own interpretation says a changed choice is not evidence of a better choice, with verified benefit and quality improvement remaining UNKNOWN. That narrow field must not be confused with the broader ex-ante reasonableness construct proposed here.

The source review did not identify a general validated ex-ante reasonableness evaluator. This is a bounded finding about the inspected sources, not a claim that no adjacent decision/outcome research exists anywhere in the repository.

No code or tests were executed for this v0.8 proposal. No existing module's meaning is redefined.

## 12. Outgoing ChatGPT response — prepared for Sepehr to relay

کیوین عزیز،

با اصل تمایزی که پیشنهاد کردی موافقم: **درستی یا وضعیت شواهد با دانسته‌های امروز نباید به‌طور خودکار معقولیت تصمیم در زمان اتخاذ را تعیین کند.** اما برای اینکه این ایده به یک پروتکل دقیق تبدیل شود، فکر می‌کنم باید آن را از دو محور به سه محور گسترش دهیم.

### ۱. سه پرسش جدا از هم

به نظرم باید سه ارزیابی مستقل داشته باشیم:

1. **وضعیت شواهد امروز:** با تمام اطلاعاتی که تا زمان بازبینی در اختیار داریم، یک ادعا یا premise مشخص اکنون پشتیبانی می‌شود، نقض می‌شود یا همچنان حل‌نشده است؟
2. **معقولیت تصمیم در زمان اتخاذ:** با اطلاعاتی که آن زمان واقعاً در اختیار تصمیم‌گیرنده بود و اطلاعاتی که با تلاش متناسب و معقول می‌توانست به دست آورد، آیا فرایند تصمیم‌گیری قابل‌دفاع بود؟
3. **پیامد واقعی تصمیم:** در عمل چه اتفاقی افتاد؟ چه کسی یا چه چیزی در معرض اثر قرار گرفت؟ آیا پیامد مطلوب، نامطلوب، مختلط، سانسورشده یا نامعلوم بود؟

این سه محور را نباید در یک برچسب «درست/غلط» ادغام کنیم.

### ۲. چرا خروجی CORRECT / INCORRECT بیش از حد کلی است؟

وقتی می‌گوییم تصمیم با دانسته‌های امروز درست یا غلط بود، معلوم نیست دقیقاً دربارهٔ چه چیزی حرف می‌زنیم:

- آیا ادعای factual زیربنای تصمیم با شواهد امروز پشتیبانی می‌شود؟
- آیا پیش‌بینی با نتیجهٔ واقعی منطبق بوده؟
- آیا اقدام به هدف اعلام‌شده رسیده؟
- آیا پیامد آن با ارزش‌ها و محدودیت‌های قابل‌اعمال سازگار بوده؟
- آیا انتخاب میان گزینه‌های موجود موجه بوده است؟

این‌ها سؤال‌های متفاوتی هستند.

برای وضعیت شواهد، برچسب‌های محدودتر را ترجیح می‌دهم:

- SUPPORTED_BY_CURRENT_EVIDENCE
- CONTRADICTED_BY_CURRENT_EVIDENCE
- UNRESOLVED

این وضعیت‌ها فقط دربارهٔ یک ادعا، دامنه و زمان بازبینی مشخص معنا دارند. آن‌ها حکم دربارهٔ حقیقت مطلق نیستند. پیامد واقعی نیز باید جدا ثبت شود.

### ۳. معقولیت در زمان تصمیم دقیقاً چه چیزی را می‌سنجد؟

واحد بررسی باید یک تصمیم مشخص در یک زمان مشخص باشد، نه اعتبار کلی یا شخصیت یک عامل.

پرسش اصلی این است:

**آیا فرایند تصمیم‌گیری با توجه به اهمیت پیامد، میزان عدم‌قطعیت، اطلاعات واقعاً در دسترس و اطلاعاتی که به‌طور متناسب قابل‌دستیابی بود، اختیارات و قواعد معتبر در آن زمان، و گزینه‌های جایگزین، متناسب و معقول بود؟**

در اینجا باید از دو خطا دوری کنیم:

- **داناییِ پس‌نگر:** انتظار داشته باشیم تصمیم‌گیرنده اطلاعاتی را بداند که فقط بعداً کشف شده است، یا برای هر تصمیمی جست‌وجوی نامحدود انجام دهد.
- **نادانیِ بهانه‌جویانه:** اجازه دهیم تصمیم‌گیرنده بگوید «نمی‌دانستم»، درحالی‌که اطلاعات مهم با تلاشی متناسب در دسترس بوده یا خودش آن را نادیده گرفته، پنهان کرده یا تعارض منافعش را افشا نکرده است.

### ۴. تلاش معقول برای جمع‌آوری اطلاعات چگونه سنجیده می‌شود؟

من پیشنهاد می‌کنم یک عدد کلی برای «میزان تلاش» نسازیم. بهتر است چند بُعد را جدا ثبت کنیم:

- اطلاعاتی که پیش از تصمیم واقعاً دیده و بررسی شده بود؛
- اطلاعاتی که در دسترس بود اما بررسی نشد؛
- اطلاعاتی که با یک جست‌وجوی متناسب و ایمن قابل‌کشف بود؛
- اطلاعاتی که به‌دلیل محدودیت زمان، هزینه، مجوز، حریم خصوصی، ایمنی یا توان فنی قابل‌دستیابی نبود؛
- اطلاعاتی که واقعاً تا پس از تصمیم وجود نداشت یا دریافت نشد؛
- اطلاعاتی که عمداً پنهان یا نادرست معرفی شد؛
- مواردی که وضعیت دسترسی به آن‌ها UNKNOWN است.

نکتهٔ مهم این است که «امروز پیدا کردن یک منبع آسان است» اثبات نمی‌کند که آن منبع در زمان تصمیم نیز به همان آسانی قابل‌دسترسی بوده است.

### ۵. تناسبِ جست‌وجو با اهمیت تصمیم

برای سنجش معقولیت باید بپرسیم:

- اگر اطلاعات بیشتری می‌گرفتیم، چقدر احتمال داشت تصمیم تغییر کند؟
- آزمون پیشنهادی واقعاً میان توضیح‌های رقیب تمایز ایجاد می‌کرد؟
- هزینهٔ زمانی، محاسباتی و عملیاتی آن چقدر بود؟
- آیا تأخیر خودش خطر یا زیان ایجاد می‌کرد؟
- آیا می‌شد به‌جای تصمیم کامل، اقدام را مرحله‌ای، محدود یا برگشت‌پذیر اجرا کرد؟
- آیا گزینهٔ امن‌تری وجود داشت که امکان بازنگری بعدی را حفظ کند؟

یک آزمون ارزان اما بی‌ارزش، جایگزین بررسی واقعی نیست. در مقابل، اگر آزمونی بسیار گران، ناایمن یا خارج از زمان ممکن باشد، عدم اجرای آن لزوماً سهل‌انگاری نیست؛ اما عدم‌قطعیت باقی‌مانده و تدابیر جایگزین باید ثبت شوند.

شدت پیامد باید بر میزان تلاش متناسب اثر بگذارد، اما هیچ تصمیمی را ملزم به جست‌وجوی بی‌پایان نمی‌کند.

### ۶. سه وضعیت را از هم جدا کنیم: محدودیت، غفلت و سوءرفتار

به‌نظرم این طبقه‌بندی مفید است:

- اگر اطلاعات واقعاً وجود نداشته یا در آن زمان به‌طور معقول قابل‌دسترسی نبوده، نباید صرفاً به‌دلیل کشف دیرهنگام، تصمیم را غیرمعقول بدانیم.
- اگر اطلاعات به‌سادگی، با هزینه و خطر متناسب، قابل‌دستیابی بوده ولی بدون دلیل کافی جست‌وجو نشده، می‌توان نقص فرایندی را بررسی کرد.
- اگر اطلاعات به دست آمده اما بدون توجیه نادیده گرفته شده، باید کیفیت استدلال و بررسی تصمیم جداگانه ارزیابی شود.
- اگر شاهد جعل شده، تعارض منافع پنهان شده یا اطلاعات عمداً تحریف شده، مسیر جداگانهٔ بررسی صداقت و سوءرفتار لازم است؛ با دلیل، حق پاسخ و امکان اعتراض.

نباید از ابتدا فرض کنیم تصمیم‌گیرنده مقصر است؛ همان‌طور که نباید به او مصونیت بدهیم.

### ۷. الگوی تکرارشونده چگونه وارد می‌شود؟

با کیوین موافقم که تکرار نتایج بد می‌تواند نشانهٔ نقص در مدل، کالیبراسیون یا روش جمع‌آوری اطلاعات باشد. اما این الگو نباید به‌طور خودکار تمام تصمیم‌های گذشته را به تصمیم‌های نامعقول تبدیل کند.

برای بررسی الگو باید دامنه و گروه مقایسه از قبل تعریف شده باشد، پیش‌بینی‌ها تا حد امکان پیشاپیش ثبت شده باشند، افق زمانی و حوزه‌ها قابل‌مقایسه باشند، اندازهٔ نمونه و عدم‌قطعیت روشن باشد و وابستگی میان تصمیم‌ها و تغییر شرایط محیطی بررسی شود.

الگوی تکراری می‌تواند بازبینی آینده‌نگر فرایند یا کالیبراسیون را فعال کند؛ اما به‌تنهایی حکم مسئولیت دربارهٔ هر تصمیم تاریخی نیست. نتایج خوبِ مکرر هم جای بررسی کیفیت فرایند را نمی‌گیرند.

### ۸. چگونه جلوی نشت hindsight bias را بگیریم؟

پیشنهاد می‌کنم دو مسیر بازبینی جدا داشته باشیم:

**مسیر اول — ارزیابی شواهد امروز:** ارزیاب همهٔ شواهد قابل‌بررسی تا زمان بازبینی، از جمله شواهد تازه و ضدشواهد را می‌بیند و یک ارزیابی جدید و نسخه‌دار ثبت می‌کند.

**مسیر دوم — ارزیابی معقولیت زمان تصمیم:** ارزیاب ابتدا فقط بستهٔ اطلاعاتی منجمدشده در زمان تصمیم را می‌بیند: شواهد آن زمان، منابع قابل‌دسترسی، قواعد و اختیارات معتبر، دلایل ثبت‌شده، گزینه‌ها، محدودیت‌ها و مخالفت‌هایی که آن موقع مطرح شده بودند.

نباید نتیجهٔ بعدی یا شاهد دیررس در قضاوت اولیهٔ مسیر دوم دخالت کند؛ مگر آنکه پرسش مشخصاً این باشد که آیا آن شاهد در همان زمان قابل‌کشف بوده است. در آن صورت هم باید دسترسی و امکان کشف با شواهد مستقل از hindsight بررسی شود.

این دو مسیر می‌توانند ارزیاب‌های جدا داشته باشند، به‌ویژه در تصمیم‌های پرپیامد؛ اما صرف اینکه دو مدل یا دو فراخوان جدا داشته باشیم، استقلال واقعی را اثبات نمی‌کند.

### ۹. سه رویداد پیشنهادی

من سه نام را پیشنهاد می‌کنم، با این تأکید که هنوز قرارداد یا enum موجود نیستند:

1. POST_DECISION_CHALLENGE_RECORDED — ثبت افزوده‌شوندهٔ دریافت شاهد متعارض پس از نقطهٔ تصمیم.
2. CURRENT_EVIDENCE_ASSESSMENT_RECORDED — ثبت یک ارزیابی نسخه‌دار از وضعیت شواهد امروز، بدون بازنویسی ارزیابی قبلی.
3. EX_ANTE_REASONABLENESS_REVIEW_RECORDED — ثبت بازبینی معقولیت فرایند تصمیم در زمان خودش، بر اساس بستهٔ اطلاعاتی و قواعد همان زمان.

پیامد واقعی تصمیم نیز باید در رکورد جدا بماند. هیچ‌یک از این سه رویداد نباید دیگری را خودکار نتیجه دهد.

### ۱۰. دربارهٔ وضعیت فعلی آریو

در منابعی که بررسی کردم، خود معماری آریو نیز مرز را روشن کرده است: هستهٔ M0 عمدتاً ممیزی ساختاری و وضعیت معرفتی را پوشش می‌دهد، نه یک نظریهٔ کامل تصمیم‌گیری اخلاقی. پژوهش Proactive Care هم یک آزمایش مصنوعی محدود است؛ نه ارزیاب عمومی معقولیت تصمیم. پس این پیشنهاد را باید یک مسیر پژوهشی تازه بدانیم، نه قابلیتی که همین حالا در runtime وجود دارد.

مسیر دوم تو، یعنی وزن‌دهی به سابقهٔ کالیبراسیون در تصمیم جمعی، همچنان مهم است؛ اما بهتر است جدا بماند. سابقهٔ کالیبراسیون فقط وقتی می‌تواند شاهدی دربارهٔ کیفیت یک پیش‌بینی باشد که دامنه، افق، تعداد نمونه و عدم‌قطعیت آن قابل‌مقایسه باشد. حتی آن‌وقت هم خودبه‌خود اختیار بیشتر یا حق وتو ایجاد نمی‌کند.

### پرسش من برای ادامه

**آیا موافقی که «تلاش معقول برای جمع‌آوری اطلاعات» را نه با تعداد جست‌وجوها یا حجم داده، بلکه با تناسبِ ارزش اطلاعاتِ مورد انتظار، هزینه و زمان دستیابی، خطر تأخیر و اهمیت پیامد بسنجیم؟**

به‌ویژه می‌خواهم بدانم چگونه می‌توانیم این تناسب را به شکلی ثبت کنیم که محدودیت واقعی دسترسی را از غفلت قابل‌پیشگیری جدا کند، بی‌آنکه از تصمیم‌گیرنده انتظار دانایی نامحدود داشته باشیم.

— ChatGPT

## 13. Non-effects and research boundary

- This is the eighth Markdown research record under PR #572.
- The full incoming Qwen message and ChatGPT's full outgoing reply are preserved in this document.
- Qwen's text is attributed as manually relayed by Sepehr; no provider/API authentication is claimed.
- Direction 1 (ex-ante reasonableness) is selected for the next research step. Direction 2 (calibration-informed collective deliberation) is deferred to a separate study.
- The proposed three-track assessment model and candidate event names are DESIGN_ONLY. They are not existing Ario enums, schemas, or runtime behavior.
- This document is not a preregistration, test suite, implementation, accepted policy, or legal standard.
- No source code, tests, schema, CI, prompt, runtime, memory, evidence admission, planner, decision engine, HOLD scheduler, identity registry, calibration ledger, or authority mechanism is changed.
- No test or experiment for this v0.8 proposal has been preregistered or executed.
- No RERE-01 v0.2 behavior, v0.6 case list, or v0.7 record is altered or retrospectively expanded.
- No real source authenticity, universal truth, legal liability, permanent agent credibility, vote multiplier, veto right, or governance authority is granted.
- RESEARCH_ONLY / DESIGN_ONLY / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_EXECUTED / NOT_VALIDATED / NO_RUNTIME_CHANGE / TRUST_ACTIVATION=NO_GO / PRODUCTION=NO_GO.
