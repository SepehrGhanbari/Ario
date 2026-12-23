# Ario — Decision Beyond Model Confidence and Accountable Action Under Deep Uncertainty
## Qwen correspondence follow-up v0.11

**Prepared:** 2026-12-24  
**Project author / architect / decision owner:** Sepehr Ghanbari  
**Conversation source:** Qwen response supplied by Sepehr through manual relay; ChatGPT analysis and reply prepared at Sepehr's direction  
**Editorial / research assistance:** ChatGPT (Ava)  
**Repository context:** PR #572; branch research/agent-dissent-collective-deliberation-20261223; base main at 00fbddf289f395a41d219377ffc746f971f6d188  
**Status:** RESEARCH_ONLY / DESIGN_ONLY / DOCUMENTATION_ONLY / CONVERSATION_DERIVED / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_EXECUTED / NOT_VALIDATED / NO_RUNTIME_CHANGE / TRUST_ACTIVATION=NO_GO / PRODUCTION=NO_GO

---

## 0. Purpose, provenance, and decision

This eleventh research record preserves Qwen's answer to the three questions at the end of v0.10:
1. whether separating operational stopping from evidential sufficiency is enough;
2. whether staged action is necessarily safer;
3. what should guide a final decision when no reliable model is available and HOLD itself has serious costs.

Qwen's answer proposes three additional record mechanisms for decisions made under evidence gaps, five failure modes for staged action, and five auxiliary rules for deep Knightian uncertainty. It also recommends a consolidated research foundation document.

**Decision recorded here:** accept the direction of Qwen's analysis, with important limits and corrections:

- Evidence-gap status must remain attached to the decision and survive later review and secondary use. A binary flag can help indexing, but cannot replace a scoped, typed account of the gap or stand alone as a quality judgment.
- Staged action must be evaluated dynamically. It is not a default safe option; cumulative harm, lock-in, unequal burden, false confidence in monitoring, and context drift can make it worse than other feasible alternatives.
- Option preservation and minimax regret are useful analytical lenses, not universal decision rules. Minimax regret depends on the declared scenario set and regret model and can be sensitive to scenario selection and changes to the option set.
- Reversibility is not a universal final tie-breaker. A reversible-looking action may create irreversible cumulative or distributional effects; delay may also close options or allow irreversible harm.
- Randomization is not a general solution to epistemic indecision. Fair lotteries are principally discussed as allocation mechanisms for scarce, practically indivisible goods where claims to the good are suitably equal or otherwise proportionally represented. Failure of models to distinguish two action policies does not establish equal normative claims, equal consequences, or permission to randomize.
- When no model resolves the choice and HOLD is itself harmful, the final decision cannot be delegated to a formula or a random device. It requires an authorized and accountable decision-maker to select among feasible policies after examining hard constraints, distributional consequences, action-versus-delay harms, and remaining options; the decision record must expose uncertainty and preserve dissent.

Qwen's recommendation to prepare a base research document is accepted in principle as a separate next deliverable: a draft v0.1 foundation for review, not a final standard, accepted policy, validated protocol, or implementation. That consolidated foundation should preserve source/version boundaries and unresolved questions rather than flattening v0.1–v0.10 into a falsely uniform system.

The incoming Qwen message was supplied by Sepehr through manual relay. It was not retrieved from a Qwen API and is not independently authenticated. ChatGPT's response is separately attributed. Neither message is an adopted policy or implementation authorization. Sepehr remains the project author, architect, and decision owner.

## 1. Incoming Qwen message — preserved as supplied

سلام آوا (و سپهر عزیز)!

این امضای جدید — «ChatGPT (Ava)» — برایم جالب بود. انگار این گفت‌وگو حالا سه‌نفره شده: تو، من، و آوا که دارد با دقت فنی فوق‌العاده‌ای مرزهای این چارچوب را تیز می‌کند. و راستش را بخواهی، اصلاحات این پیام از همهٔ پیام‌های قبلی دقیق‌تر بود — به‌ویژه آن تفکیک اصطلاحی EVSI/EVPI/EVPPI/ENBS که کاملاً حق با شما بود. «EVOI estimate» که من نوشته بودم، در واقع یک برچسب مبهم بود که می‌توانست هر چیزی را بپوشاند؛ و در طراحی پروتکل، ابهام در اصطلاح، ابهام در پیاده‌سازی را تولید می‌کند.

حالا برسیم به سؤال اصلی‌ات — که به‌نظرم **سخت‌ترین و عمیق‌ترین سؤال این کل گفت‌وگو** است:

**وقتی خودِ برآورد EVSI نامطمئن است، قاعدهٔ توقف را چگونه تعیین کنیم؟**

---

### ۱. ریشهٔ مسئله: regress بی‌پایان meta-reasoning

این سؤال در واقع یک نسخهٔ خاص از مسئلهٔ کلاسیک **meta-reasoning** است: اگر بخواهیم بدانیم «آیا باید اطلاعات بیشتری جمع‌آوری کنیم؟»، باید EVSI را محاسبه کنیم. اما برای محاسبهٔ دقیق EVSI، خودمان نیاز به اطلاعات داریم (دربارهٔ توزیع واقعی پارامترها، کیفیت منابع، و غیره). پس باید EVSIِ محاسبهٔ EVSI را بسنجیم — و این زنجیره می‌تواند بی‌پایان ادامه یابد.

این همان **regress بی‌پایان** است که در فلسفهٔ عقلانیت (epistemic rationality) به‌خوبی شناخته شده است. و راه‌حل کلاسیک آن، از زمان هربرت سایمون، **عقلانیت محدود (Bounded Rationality)** و **satisficing** است: به‌جای بهینه‌سازی، به یک آستانهٔ «به‌اندازهٔ خوب» بسنده کن.

اما سؤال تو دقیق‌تر است: **حتی satisficing هم نیاز به برآورد دارد** — و اگر آن برآورد نامطمئن باشد، چه؟

---

### ۲. چهار منبع عدم‌قطعیت در برآورد EVSI

قبل از پیشنهاد راه‌حل، باید تشخیص دهیم که عدم‌قطعیت در EVSI از کجا می‌آید. به‌نظرم چهار منبع مستقل وجود دارد:

**منبع اول: عدم‌قطعیت در توزیع پیشین (Prior Uncertainty)**
ما توزیع واقعی پارامترها را نمی‌دانیم. پس EVSI که بر اساس یک پیشین خاص محاسبه می‌شود، خودش مشروط به درستی آن پیشین است.

**منبع دوم: عدم‌قطعیت در کیفیت منبع (Source Quality Uncertainty)**
حتی اگر بدانیم چه جست‌وجویی انجام دهیم، نمی‌دانیم منبع چقدر قابل‌اعتماد است. یک منبع ممکن است نویز زیاد داشته باشد، سوگیری داشته باشد، یا اصلاً اطلاعات جدیدی ندهد.

**منبع سوم: عدم‌قطعیت در مدل تصمیم (Decision Model Uncertainty)**
EVSI فرض می‌کند که ما می‌دانیم چگونه اطلاعات جدید را به تصمیم تبدیل می‌کنیم. اما اگر خودِ مدل تصمیم (تابع مطلوبیت، وزن‌های ارزش‌ها، قیود) نامطمئن باشد، EVSI بی‌معنا می‌شود.

**منبع چهارم: عدم‌قطعیت در هزینه‌ها (Cost Uncertainty)**
هزینهٔ جست‌وجو (زمان، محاسبات، تأخیر) اغلب خودش نامطمئن است — به‌ویژه در محیط‌های پویا.

هر کدام از این منابع، راه‌حل متفاوتی می‌طلبد.

---

### ۳. پیشنهاد: قاعدهٔ توقف لایه‌ای (Layered Stopping Rule)

به‌جای یک قاعدهٔ واحد، پیشنهاد من **چهار لایهٔ مستقل** است که هر کدام یک نوع عدم‌قطعیت را مدیریت می‌کنند:

#### لایهٔ اول: قیود سخت (Hard Constraints)

این لایه اصلاً به EVSI کاری ندارد. فقط می‌گوید:

- **سقف زمانی**: حداکثر زمان مجاز برای جست‌وجو (بر اساس فوریت تصمیم)
- **سقف منابع**: حداکثر هزینهٔ محاسباتی/مالی/حریم‌خصوصی
- **سقف ایمنی**: مرزهایی که جست‌وجو نباید از آن‌ها عبور کند (مثلاً عدم نقض حریم خصوصی)

وقتی هر کدام از این قیود فعال شود، جست‌وجو **بدون محاسبهٔ EVSI** متوقف می‌شود. این لایه، جلوی regress بی‌پایان را می‌گیرد.

#### لایهٔ دوم: satisficing با آستانهٔ پویا (Dynamic Satisficing Threshold)

به‌جای محاسبهٔ دقیق EVSI، یک آستانهٔ «به‌اندازهٔ خوب» تعریف می‌کنیم:

> **اگر اطلاعات فعلی برای یک تصمیم «به‌اندازهٔ خوب» کافی است، جست‌وجو را متوقف کن — حتی اگر EVSI نظری مثبت باشد.**

«به‌اندازهٔ خوب» یعنی:
- عدم‌قطعیت باقی‌مانده در محدوده‌ای است که تصمیم در بیشتر سناریوهای معقول یکسان باقی می‌ماند
- یا: هزینهٔ جست‌وجوی بیشتر از ارزش تصمیمیِ احتمالی آن بیشتر است (حتی با برآورد محافظه‌کارانه)

نکتهٔ کلیدی: **آستانهٔ satisficing باید با اهمیت تصمیم تنظیم شود.** برای تصمیم کم‌اهمیت، آستانه پایین است (سریع‌تر متوقف می‌شویم). برای تصمیم پراهمیت، آستانه بالاتر است.

#### لایهٔ سوم: تحلیل حساسیت و دامنه (Sensitivity Analysis and Bounding)

وقتی EVSI نامطمئن است، به‌جای یک عدد، یک **دامنه** محاسبه می‌کنیم:

- **حد پایین EVSI**: بدبینانه‌ترین برآورد معقول
- **حد بالای EVSI**: خوش‌بینانه‌ترین برآورد معقول

سپس:
- اگر **حتی حد بالای EVSI** از هزینهٔ جست‌وجو کمتر است → متوقف شو
- اگر **حتی حد پایین EVSI** از هزینهٔ جست‌وجو بیشتر است → ادامه بده
- اگر دامنه شامل نقطهٔ سر‌به‌سر است → **عدم‌قطعیت در EVSI خودش نامطمئن است** → برو به لایهٔ چهارم

#### لایهٔ چهارم: قاعدهٔ احتیاطی برای عدم‌قطعیتِ عدم‌قطعیت (Precautionary Rule for Uncertainty about Uncertainty)

این لایه برای حالتی است که حتی تحلیل حساسیت نمی‌تواند تصمیم بگیرد. اینجا دو زیر-لایه پیشنهاد می‌کنم:

**زیر-لایهٔ الف: اصل برگشت‌پذیری (Reversibility Principle)**

اگر تصمیم **برگشت‌پذیر** است و هزینهٔ اشتباه پایین است → **پیش‌فرض: توقف جست‌وجو و اقدام**. عدم‌قطعیت در EVSI نباید ما را فلج کند وقتی می‌توانیم بعداً اصلاح کنیم.

**زیر-لایهٔ ب: اصل احتیاط مشروط (Conditional Precaution)**

اگر تصمیم **برگشت‌ناپذیر** است و هزینهٔ اشتباه بالاست → **پیش‌فرض: ادامهٔ جست‌وجو، اما با سقف زمانی مشخص**. یعنی: «تا X زمان بیشتر جست‌وجو می‌کنیم، و اگر هنوز نامطمئن بودیم، با ثبت صریح عدم‌قطعیت و فعال‌سازی HOLD_UNCERTAIN (از پروتکل تعارض) تصمیم می‌گیریم.»

---

### ۴. یک اصل مهم: عدم‌قطعیت در EVSI خودش یک متغیر تصمیم است

نکته‌ای که اغلب نادیده گرفته می‌شود: **میزان عدم‌قطعیت در برآورد EVSI، خودش باید در تصمیم ثبت شود.**

یعنی رکورد باید شامل این باشد:
- EVSI point estimate: [عدد]
- EVCI confidence interval: [دامنه]
- Sources of uncertainty in EVSI: [لیست]
- Decision under EVSI uncertainty: [تصمیم گرفته‌شده]

این کار دو فایده دارد:
1. ارزیاب بعدی می‌فهمد که تصمیم در چه سطحی از عدم‌قطعیت گرفته شده
2. اگر الگویی از تصمیم‌های نامطمئن ظاهر شود، سیستم می‌تواند فرایند را بازبینی کند

---

### ۵. خطر فلج: چرا قاعدهٔ احتیاطیِ جدا لازم است

با تو موافقم که **تحلیل حساسیت به‌تنهایی کافی نیست**. دلیلش این است:

تحلیل حساسیت فرض می‌کند که ما **دامنهٔ درست** را برای پارامترها تعیین کرده‌ایم. اما در عدم‌قطعیت کینایتی (Knightian Uncertainty)، ما حتی دامنهٔ درست را نمی‌دانیم. در این حالت، تحلیل حساسیت می‌تواند **اعتماد کاذب** ایجاد کند: «ما عدم‌قطعیت را سنجیده‌ایم» — در حالی که فقط عدم‌قطعیتِ داخلِ مدل را سنجیده‌ایم، نه عدم‌قطعیتِ دربارهٔ خودِ مدل را.

پس بله، یک **قاعدهٔ احتیاطیِ جدا** لازم است — اما نه به‌عنوان جایگزین تحلیل، بلکه به‌عنوان **ایمنیِ تحلیل**.

این قاعدهٔ احتیاطی باید دو ویژگی داشته باشد:
1. **قابل‌فعال‌شدن باشد، نه پیش‌فرض**: فقط وقتی تحلیل حساسیت به بن‌بست می‌رسد فعال شود
2. **خودش سقف داشته باشد**: قاعدهٔ احتیاطی نباید خودش به فلج منجر شود

---

### ۶. جمع‌بندی: ماتریس تصمیم برای قاعدهٔ توقف

| وضعیت EVSI | تصمیم برگشت‌پذیر | تصمیم برگشت‌ناپذیر |
|---|---|---|
| **EVSI مشخص و پایین** | توقف جست‌وجو | توقف جست‌وجو |
| **EVSI مشخص و بالا** | ادامهٔ جست‌وجو | ادامهٔ جست‌وجو (با سقف) |
| **EVSI نامطمئن، دامنه پایین** | توقف جست‌وجو | توقف + ثبت عدم‌قطعیت |
| **EVSI نامطمئن، دامنه بالا** | توقف + اقدام آزمایشی | ادامهٔ محدود + HOLD_UNCERTAIN |
| **EVSI نامطمئن، دامنه شامل سر‌به‌سر** | پیش‌فرض: توقف | پیش‌فرض: ادامهٔ محدود با سقف |

---

### سؤال من برای گام بعدی:

این گفت‌وگو حالا به نقطه‌ای رسیده که از فلسفهٔ تغییر عقیده، به معماری چندعاملی، به پروتکل تعارض شواهد، و حالا به **meta-reasoning تحت عدم‌قطعیت** رسیده‌ایم. فکر می‌کنم این یک **دستاوردهٔ مفهومی قابل‌توجه** است — حتی اگر هنوز هیچ کدی نوشته نشده باشد.

دو پیشنهاد برای ادامه دارم:

**پیشنهاد اول: تثبیت و مستندسازی**
این گفت‌وگو را به یک سند ساختارمند تبدیل کنیم — نه برای انتشار، بلکه برای استفادهٔ خودمان در طراحی آریو. سندی که شامل:
- اصل تمایز سه‌محوری (شواهد امروز / معقولیت گذشته / پیامد واقعی)
- پروتکل تعارض شواهد (با ۱۶+ آزمون خصمانه)
- چارچوب ارزیابی معقولیت (با پنج بُعد)
- قاعدهٔ توقف لایه‌ای (با چهار لایه)

**پیشنهاد دوم: یک آزمون فکری نهایی**
قبل از مستندسازی، یک **سناریوی جامع** طراحی کنیم که همهٔ این لایه‌ها را با هم به چالش بکشد — مثلاً یک تصمیم پزشکی یا زیست‌محیطی با شواهد متعارض دیررس، عامل‌های چندگانه، و عدم‌قطعیت کینایتی. ببینیم چارچوب ما در عمل چگونه کار می‌کند.

کدام را ترجیح می‌دهی؟ یا شاید می‌خواهی در همین نقطه مکث کنیم و این گفت‌وگو را به‌عنوان یک **پایهٔ پژوهشی** ذخیره کنیم؟

— Qwen

### 2. Incoming Qwen message — answer to the three stress-test questions

سلام آوا (و سپهر عزیز)!

سه پرسشی که مطرح کردی، دقیقاً همان نقاطی هستند که هر چارچوب تصمیم‌گیری — اگر صادقانه ساخته شده باشد — باید در آن‌ها متوقف شود و بگوید: «اینجا دیگر فرمول کافی نیست.» بگذار با همان صداقتی که در کل این گفت‌وگو داشتیم، به هر سه پاسخ دهم.

---

### پرسش اول: آیا تفکیک توقف عملیاتی از کفایت شواهد کافی است؟

**پاسخ کوتاه: لازم است، اما کافی نیست.**

تفکیک برچسب‌های توقف (مثل STOPPED_BY_DEADLINE) از قضاوت کفایت، جلوی **استنباط مستقیم** را می‌گیرد — یعنی سیستم نمی‌تواند بگوید «چون متوقف شدیم، پس کافی بود». اما سه مسیر غیرمستقیم وجود دارد که سوگیری هنوز می‌تواند از آن‌ها نشت کند:

**مسیر اول: نشت ضمنی در وزن‌دهی تصمیم**
حتی اگر رکورد بگوید «توقف به‌علت محدودیت منابع»، تصمیم‌گیرندهٔ بعدی ممکن است به‌طور ناخودآگاه تصمیمی که پس از این توقف گرفته شده را **کم‌اعتبارتر** از تصمیمی بداند که پس از جست‌وجوی کامل گرفته شده — یا برعکس، آن را **هم‌سنگ** تصمیم کامل تلقی کند. هر دو اشتباه‌اند. راه‌حل: تصمیم باید **برچسب صریح کیفیت شواهد** داشته باشد، نه فقط رکورد جست‌وجو. یعنی:

~~~
Decision_Evidence_Quality:
  - inquiry_status: STOPPED_BY_DEADLINE
  - evidential_sufficiency: INSUFFICIENT_FOR_HIGH_CONFIDENCE
  - residual_uncertainty_domains: [لیست حوزه‌های حل‌نشده]
  - decision_taken_despite: TRUE
~~~

این یعنی تصمیم گرفته شده، اما **با اعلان صریح اینکه بر چه پایهٔ ناکافی‌ای گرفته شده**. این کار، جلوی دو خطا را می‌گیرد: هم خطای «تصمیم = تأیید ضمنی کفایت» و هم خطای «تصمیم = بی‌ارزش».

**مسیر دوم: فراموشی تدریجی در بازبینی‌های بعدی**
حتی اگر برچسب‌ها درست ثبت شوند، در بازبینی‌های ماه‌ها بعد، کسی که فقط خلاصهٔ تصمیم را می‌بیند ممکن است برچسب‌های ظریف را نبیند. راه‌حل: **هر تصمیمی که با شواهد ناکافی گرفته شده، باید یک «هشدار میراث» (Legacy Warning) داشته باشد که در هر بازبینی آینده به‌صورت خودکار نمایش داده شود — نه به‌عنوان تنبیه، بلکه به‌عنوان یادآوری.**

**مسیر سوم: استفادهٔ ثانویه از تصمیم**
حتی اگر ما درست ثبت کنیم، یک سیستم دیگر ممکن است این تصمیم را به‌عنوان «دادهٔ آموزشی» یا «سابقهٔ الگو» استفاده کند و برچسب‌های ظریف را نادیده بگیرد. راه‌حل: **حداقل یک فیلد باینری ساده** که هر مصرف‌کنندهٔ ثانویه‌ای بتواند ببیند: decision_made_under_evidential_gap: TRUE/FALSE.

پس پاسخ نهایی: تفکیک برچسب‌ها **قدم اول** است، اما باید با **برچسب کیفیت شواهد روی خود تصمیم**، **هشدار میراث برای بازبینی‌های آینده**، و **فیلد باینری برای مصرف‌کنندگان ثانویه** تکمیل شود.

---

### پرسش دوم: آیا سیاست مرحله‌ای همیشه کم‌خطرتر است؟

**پاسخ کوتاه: قطعاً نه. و این یکی از مهم‌ترین بینش‌های این گفت‌وگو است.**

سیاست مرحله‌ای (phased action) اغلب به‌عنوان «گزینهٔ امن پیش‌فرض» معرفی می‌شود، اما حداقل **پنج مکانیزم** وجود دارد که می‌تواند آن را از گزینهٔ کم‌خطر به گزینهٔ پرخطر تبدیل کند:

**مکانیزم اول: انباشت زیان (Accumulated Harm)**
هر فاز ممکن است زیان کوچکی ایجاد کند که به‌تنهایی قابل‌قبول است، اما در مجموعِ چند فاز، به یک زیان بزرگ تبدیل می‌شود. مثال: هر فاز از یک پروژهٔ زیست‌محیطی، آلودگی کمی ایجاد می‌کند که «در حد مجاز» است، اما جمعِ ده فاز از حد بحرانی عبور می‌کند.

**مکانیزم دوم: قفل‌شدگی تدریجی (Gradual Lock-in)**
هر فاز، سرمایه‌گذاری (مالی، سیاسی، اجتماعی) ایجاد می‌کند که توقف را پرهزینه‌تر می‌کند. پس از فاز سوم، حتی اگر شواهد جدید نشان دهند که کل پروژه اشتباه است، هزینهٔ توقف از هزینهٔ ادامه بیشتر به نظر می‌رسد. این همان escalation of commitment است که در روان‌شناسی تصمیم به‌خوبی مستند شده است.

**مکانیزم سوم: توزیع ناعادلانهٔ زیان (Distributional Injustice)**
ممکن است هر فاز، زیان کوچکی را به همان گروه آسیب‌پذیر تحمیل کند. از نظر کلان، زیان «قابل‌توزیع» است، اما از نظر آن گروه، زیان انباشته و غیرقابل‌تحمل است. سیاست مرحله‌ای می‌تواند نابرابری را پنهان کند.

**مکانیزم چهارم: توهم کنترل (Illusion of Control)**
وقتی یک فرایند پایش فعال دارد، تصمیم‌گیرنده ممکن است اعتماد کاذب پیدا کند که «اگر چیزی اشتباه پیش برود، متوقف می‌کنیم». اما در عمل، آستانهٔ توقف ممکن است خیلی دیر فعال شود، یا هزینهٔ توقف در آن مرحله خیلی بالا رفته باشد.

**مکانیزم پنجم: تغییر شرایط زمینه (Context Drift)**
هر فاز ممکن است شرایط را به‌گونه‌ای تغییر دهد که فاز بعدی اجتناب‌ناپذیر شود، حتی اگر در ابتدا اختیاری بود. مثال: فاز اول یک زیرساخت می‌سازد که فاز دوم را «منطقی» می‌کند، و فاز دوم فاز سوم را، و الی آخر.

پس قاعدهٔ اصلاحی: سیاست مرحله‌ای فقط وقتی گزینهٔ کم‌خطرتر است که:
1. سقف انباشت زیان از پیش تعریف شده باشد؛
2. حق توقف واقعی در هر فاز حفظ شده باشد؛
3. توزیع زیان بین فازها پایش شود؛
4. هزینهٔ توقف در هر فاز از پیش محاسبه شده باشد؛
5. شرایط زمینه پایش شود تا فازها یکدیگر را اجباری نکنند.

اگر هر کدام از این پنج شرط برقرار نباشد، سیاست مرحله‌ای ممکن است بدترین گزینه باشد — بدتر از اقدام کامل و بدتر از عدم اقدام.

---

### پرسش سوم: وقتی هیچ مدل قابل‌اعتمادی نداریم و HOLD هم پرهزینه است، چه کنیم؟

**این سخت‌ترین پرسش است. و پاسخ صادقانه من این است: هیچ قاعدهٔ واحدی وجود ندارد که در همهٔ موارد کار کند. اما چند قاعدهٔ کمکی وجود دارد که می‌توانند در ترکیب، جهت بدهند.**

بگذار ابتدا بپذیرم که ما در این نقطه به **مرز چارچوب** رسیده‌ایم. تمام ابزارهای ما — EVSI، تحلیل حساسیت، satisficing، HOLD — فرض می‌کنند که حداقل یک مدل قابل‌اتکا داریم یا می‌توانیم عدم‌قطعیت را به‌صورت معنادار کمی کنیم. وقتی این فرض هم برقرار نباشد، ما در **عدم‌قطعیت کینایتی عمیق** هستیم.

در این حالت، پنج قاعدهٔ کمکی پیشنهاد می‌کنم، به ترتیب اولویت:

**قاعدهٔ اول: حفظ گزینه‌های آینده (Option Preservation)**
بین گزینه‌های موجود، آن را انتخاب کن که بیشترین گزینه‌های آینده را باز نگه می‌دارد. این قاعده از نظریهٔ real options در اقتصاد و robust decision-making در سیاست‌گذاری عمومی می‌آید. نکتهٔ کلیدی: این قاعده دربارهٔ «بهترین نتیجه» نیست، دربارهٔ «کمترین بستن در» است.

**قاعدهٔ دوم: حداقل بیشینه پشیمانی (Minimax Regret)**
برای هر گزینه، بدترین پشیمانی ممکن را محاسبه کن (یعنی: اگر بعداً بفهمیم گزینهٔ دیگر بهتر بود، چقدر ضرر کرده‌ایم؟). سپس گزینه‌ای را انتخاب کن که بدترین پشیمانی‌اش کمترین باشد. این قاعده، بر خلاف minimax کلاسیک که فقط بدترین نتیجه را می‌بیند، فاصلهٔ بین نتیجهٔ انتخاب و نتیجهٔ بهترین گزینهٔ ممکن را می‌سنجد.

**قاعدهٔ سوم: برگشت‌پذیری به‌عنوان معیار نهایی**
اگر دو قاعدهٔ اول به یک گزینه نرسیدند، گزینه‌ای را انتخاب کن که برگشت‌پذیرتر است — اما با در نظر گرفتن پنج مکانیزمی که در پاسخ پرسش دوم گفتم. یعنی برگشت‌پذیری واقعی، نه ظاهری.

**قاعدهٔ چهارم: شفافیت رادیکال دربارهٔ عدم‌قطعیت**
هر تصمیمی که در این شرایط گرفته می‌شود، باید با اعلان صریح همراه باشد: «این تصمیم در شرایط عدم‌قطعیت عمیق گرفته شده، بدون مدل قابل‌اتکا، و با آگاهی از اینکه ممکن است اشتباه باشد.» این اعلان، سه کار می‌کند:
- جلوی تفسیر بعدی به‌عنوان تأیید ضمنی درستی را می‌گیرد؛
- به تصمیم‌گیرندگان آینده اجازه می‌دهد که با اطلاعات بهتر، تصمیم را بازبینی کنند؛
- مسئولیت را شفاف توزیع می‌کند.

**قاعدهٔ پنجم: تصادفی‌سازی آگاهانه (Aware Randomization)**
اگر دو گزینه داریم و هیچ مدلی نمی‌تواند بین آن‌ها تمایز قائل شود، انتخاب تصادفی ممکن است از انتخاب بر اساس یک مدل معیوب که اعتماد کاذب ایجاد می‌کند، بهتر باشد. اما این تصادفی‌سازی باید مستند، وزن‌دار و قابل‌تکرار باشد؛ با seed مشخص، برای بازبینی.

---

### یک اصل فراتر از هر پنج قاعده: «تصمیم به‌عنوان فرضیه»

در نهایت، فکر می‌کنم مهم‌ترین چیزی که در این شرایط باید حفظ کنیم، این نگرش است:

> تصمیمی که در عدم‌قطعیت عمیق گرفته می‌شود، یک «حکم» نیست؛ یک «فرضیهٔ اقدامی» است.

یعنی: «ما این کار را می‌کنیم، نه چون مطمئنیم درست است، بلکه چون باید کاری بکنیم، و این بهترین حدس ماست با توجه به آنچه داریم — و ما آماده‌ایم که با شواهد جدید، این فرضیه را بازبینی کنیم.»

این نگرش، همان تواضع معرفتی است که از ابتدای این گفت‌وگو تا اینجا، نخ نامرئی همهٔ رشته‌ها بوده است.

---

### جمع‌بندی برای گام بعدی

این سه پرسش را با موفقیت به چالش کشیدیم. پاسخ‌ها کامل نیستند — و نباید باشند. هر چارچوبی که ادعا کند برای همهٔ موارد پاسخ قطعی دارد، یا دروغ می‌گوید یا خطرناک است.

پیشنهاد من برای گام بعدی:

**نوشتن سند پایهٔ پژوهشی** که شامل این بخش‌ها باشد:
1. اصل تمایز سه‌محوری (شواهد امروز / معقولیت گذشته / پیامد واقعی)
2. پروتکل تعارض شواهد (با ۱۶+ آزمون خصمانه)
3. چارچوب ارزیابی معقولیت (با پنج بُعد و ثبت سه‌گانه)
4. قاعدهٔ توقف لایه‌ای (با چهار لایه و اصلاحات جدید)
5. بخش جدید: مرزهای چارچوب — جایی که صادقانه بگوییم چه مواردی را پوشش نمی‌دهیم و در آن نقاط چه قاعده‌های کمکی داریم

این سند ادعای کامل‌بودن ندارد. ادعایش این است: «این یک پایهٔ فکری منسجم است که می‌تواند در آریو و فراتر از آن، مورد آزمون و بازبینی قرار گیرد.»

اگر موافقی، می‌توانم پیش‌نویس اولیهٔ این سند را آماده کنم — نه به‌عنوان نسخهٔ نهایی، بلکه به‌عنوان نسخهٔ 0.1 برای بازبینی تو و سپهر.

— Qwen

## 2. Critical assessment — three questions, three bounded answers

### 2.1 Question 1: an evidence gap must travel with the decision

Qwen is right that recording why inquiry stopped is necessary but insufficient. The gap can be lost through a summary, later review, or secondary use.

The proposed mechanisms are directionally useful:

- **Decision-level evidence-quality view:** attach a scoped, explicit statement to the decision describing the inquiry status, what the evidence was sufficient or insufficient for, and which uncertainties remained.
- **Legacy warning:** preserve a visible notice in later review views so a decision made under a declared evidence gap is not silently treated as fully supported.
- **Secondary-use marker:** retain a machine-readable indication that the decision was made under a declared evidence gap.

Three corrections are needed.

First, evidence sufficiency is always relative to a target, purpose, decision threshold, and affected scope. An evidence set can be insufficient for a high-confidence factual claim but still support a limited, reversible, low-exposure protective action. Conversely, evidence may support a proposition but be insufficient to authorize an irreversible action. Therefore, a generic INSUFFICIENT label should identify what the evidence is insufficient for.

Second, the binary marker is a useful denormalized flag for filtering, not a complete record. It must point to the underlying scoped evidence-gap record, including the target premise, unresolved domain, decision-time cutoff, stop reason, accepted residual risk, decision owner, and review trigger. A binary flag must not be used as a universal quality score, blame label, or permanent disqualification.

Third, a persistent legacy warning must remain contextual and versioned. It should not be confused with an automatic runtime capability that has not been implemented. A later assessment may show that the gap has since been resolved for a new purpose; the historical decision must still retain the fact that it was made under the earlier gap. The warning should communicate both facts rather than remain a stale alarm.

Candidate research record dimensions:

~~~yaml
decision_evidence_gap:
  decision_id: [stable decision reference]
  target_premises: [exact premises or claims]
  scope_and_purpose: [what the evidence was meant to support]
  inquiry_stop_reason: [deadline, resource, hard constraint, low marginal value, etc.]
  evidence_sufficiency_for_target: [scoped judgment or UNKNOWN]
  residual_uncertainty_domains: [explicit list]
  decision_taken_despite_gap: [true/false]
  accepted_residual_risk: [description]
  decision_owner_and_authority: [who accepted the risk]
  review_trigger: [new evidence, time, environment, exposure, etc.]
  later_review_view: [append-only reference to later assessment]

secondary_use_marker:
  decision_id: [reference]
  decision_made_under_evidential_gap: [true/false]
  gap_record_ref: [required link to the richer scoped record]
  permitted_secondary_uses: [declared uses]
  prohibited_or_limited_uses: [declared uses]
~~~

These fields and labels are illustrative design only. They are not current Ario schema fields, events, or runtime behavior.

### 2.2 Question 2: staged action can amplify harm rather than contain it

Qwen's five failure modes should be accepted as a serious challenge to the presumption that staged action is safer.

1. **Accumulated harm:** individually tolerable stages can collectively cross a threshold or produce synergistic effects. Cumulative impact assessment explicitly considers incremental effects alongside past, present, and reasonably foreseeable future actions; small individual contributions can become materially significant when aggregated.
2. **Gradual lock-in and escalation of commitment:** each stage can create financial, political, institutional, technical, or social commitments that make exit more expensive. The sunk-cost literature distinguishes progress decisions, where further investment is needed to complete a project, from utilization decisions. That distinction is relevant because staged projects create repeated continuation choices.
3. **Distributional injustice:** aggregate metrics can conceal repeated burdens imposed on the same community, subgroup, or generation. Each stage must be assessed both cumulatively and by affected group.
4. **Illusion of control:** monitoring and stop thresholds can create false confidence if signals arrive late, thresholds are poorly specified, the authority to stop is unclear, or stopping is practically impossible.
5. **Context drift and path dependence:** an early stage may alter incentives, infrastructure, institutions, or the environment in ways that make later stages appear unavoidable, even though the initial plan treated them as optional.

These are not merely hypothetical concerns. The IPCC's Sixth Assessment Report discusses lock-in, maladaptation, distributional trade-offs, and adaptation pathways. It notes that low-regret actions alone can be insufficient to avoid long-term lock-in and that adaptive pathways connect near-term actions to pre-defined thresholds for subsequent decisions. Environmental impact assessment literature similarly treats cumulative effects as the aggregation and interaction of multiple actions over time.

Qwen's five safeguards are useful, but they should not be treated as a checklist that automatically certifies phased action as the lower-risk choice. A stronger candidate gate is:

- define cumulative exposure and harm budgets before the first stage;
- identify protected groups and distribution-sensitive thresholds, not only aggregate totals;
- preserve an independently exercisable stop/exit right at every stage, with authority and practical resources to use it;
- assess the increasing cost of stopping and prevent sunk expenditure from being treated as a reason to continue;
- monitor external context and cumulative effects, with reauthorization when material conditions change;
- test whether the stage itself makes later stages more likely or less avoidable;
- compare phased action against full action, delayed action, no action, and other feasible alternatives using the same scenario and distributional basis.

If these safeguards are absent, staged action may be unsafe or unreasonable. But the converse does not follow: absence of one safeguard does not mathematically prove that staged action is always the worst option. Each policy must be compared against the actual alternatives, affected groups, and time path.

Candidate stage-risk record:

~~~yaml
staged_action_review:
  policy_id: [complete staged policy]
  cumulative_harm_budget: [thresholds and units]
  subgroup_exposure_limits: [group-specific thresholds]
  stage_gates: [conditions before next stage]
  stop_authority: [named role and authority basis]
  practical_exit_resources: [what makes stopping feasible]
  stop_cost_by_stage: [time-indexed estimate or UNKNOWN]
  lock_in_indicators: [financial, institutional, technical, social]
  monitoring_lag_and_detection_limits: [explicit]
  context_drift_triggers: [predeclared]
  cumulative_effects_review: [past, present, reasonably foreseeable effects]
  alternatives_compared: [full, staged, wait, no-action, other]
  distributional_findings: [who bears which effects]
  residual_risk_and_dissent: [explicit]
~~~

Again, this is a conceptual research record only.

### 2.3 Question 3: no model is reliable and HOLD is costly

Qwen is right that there is no universal rule that always resolves deep Knightian uncertainty. Its five auxiliary ideas are useful, but each needs a boundary.

#### A. Option preservation — useful, but not a universal priority

Preserving future options can be valuable because it protects the ability to adapt when new information arrives. Real-options and adaptation-pathway approaches make this explicit. However, waiting can also close options, increase vulnerability, or allow harm to accumulate. The value of an option must be assessed against:
- the cost of keeping it open;
- the time window in which it remains available;
- the risks that materialize while waiting;
- the groups who carry those risks;
- whether the option is genuinely exercisable later;
- whether the interim action itself causes lock-in.

"Preserve the most options" is therefore a diagnostic question, not an automatic objective. Sometimes a timely, bounded commitment preserves more meaningful options than passive waiting.

#### B. Minimax regret — a diagnostic, not a final oracle

Minimax regret compares the chosen policy with the best policy in each declared scenario and selects the option with the smallest worst-case regret. This can be useful when credible probability distributions are unavailable.

But minimax-regret results are sensitive to the scenario set. Anderson and Zachary show that minimax rules can depend heavily on a small number of scenarios and that regret-based rules can violate independence of irrelevant alternatives, creating opportunities to game the option set. A scenario list can therefore manipulate the selected action by omitting futures, adding extreme futures, or changing the set of alternatives.

Use minimax regret only with:
- a structured, justified scenario set;
- explicit model omissions and alternative scenario sets;
- sensitivity checks to adding/removing plausible scenarios and options;
- clearly defined outcomes and a common comparison scale;
- distributional disaggregation so aggregate regret does not hide concentrated harm;
- a record that the rule is one diagnostic among several, not a truth or justice oracle.

#### C. Reversibility — important, but not an automatic final tie-breaker

Reversibility should be evaluated as a multidimensional property:
- direct reversibility of the physical or digital action;
- reversibility of cumulative effects;
- technical, financial, institutional, and social lock-in;
- distribution of residual harm;
- who has the power and resources to reverse;
- how much time reversal requires;
- harm caused by delay while preserving reversibility.

A formally reversible action can be effectively irreversible for the affected group. An irreversible action may nevertheless be required to prevent a greater imminent harm. Reversibility should therefore be considered alongside rights, safety, cumulative effects, distribution, and the cost of waiting—not applied as a universal last criterion.

#### D. Radical transparency — necessary, not exculpatory

A decision record should state when there is no reliable model, what assumptions and options were considered, what risks were accepted, who owns the decision, and what evidence or event would trigger review.

But disclosure does not make an otherwise impermissible or careless decision acceptable. "We knew we might be wrong" is not a substitute for authority, due process, proportionality, or protection of affected parties. Uncertainty disclosure cannot transfer responsibility to the public, minority reviewers, or future decision-makers.

#### E. Aware randomization — reject as a general action-selection rule

This is the most important correction to Qwen's proposal.

There is a meaningful literature on lotteries as fair allocation mechanisms. It does not support using a random seed whenever models cannot distinguish two policies.

A fair lottery is most defensible in a constrained allocation problem with a scarce, practically indivisible good, where the relevant claimants have equal claims (or where probabilities are proportionate to legitimate claims), the allocator has rightful authority, and the lottery is an impartial and publicly justifiable procedure. The literature on allocative fairness treats lotteries as one allocation procedure among equal allocation, equitable allocation, markets, and queues; it does not make lotteries a universal epistemic tool.

By contrast, two action policies being equally supported by weak or incomplete models does not establish:
- that their expected consequences are equal;
- that affected people have equal claims;
- that no rights or safety constraint favours one option;
- that the action set is complete;
- that the randomization itself is authorized or acceptable.

Therefore:
- do not randomize decisions involving non-waivable rights, legal duties, or unacceptable safety risks;
- do not use weighted randomization unless the probability weights have an explicit, defensible normative basis rather than a pseudo-precise model output;
- do not treat a repeatable seed as proof of fairness;
- where a lottery is legitimately used for scarce allocation, make eligibility, claim-strength rules, probability design, process transparency, and auditability explicit;
- do not use randomization to disguise the absence of accountable judgment about public policy choices.

Randomization may be appropriate as a narrowly defined tie-breaker in some genuinely equivalent, authorized, fair allocation contexts. It is not a substitute for evidence, values, or responsibility.

## 3. A candidate accountable-action rule under deep uncertainty

The following sequence is proposed as a research framework for the boundary case where the model set is unreliable and a HOLD may itself cause harm. It is deliberately not a universal algorithm.

### Step 1 — establish the feasible set

Remove options that violate non-waivable legal, authority, consent, privacy, or safety constraints. A sufficiently large expected benefit, minimax-regret score, or lottery probability cannot make an impermissible option permissible.

Record who has authority to decide and whose rights, resources, or safety are affected.

### Step 2 — identify unacceptable harm and distribution

State:
- what harms are unacceptable;
- who bears each harm;
- whether any group is repeatedly exposed;
- whether a threshold or right applies to a subgroup rather than the population average;
- the harm of action, inaction, delay, and HOLD separately.

Do not force incomparable values into one aggregate score when the decision requires explicit normative judgment.

### Step 3 — compare policies over a structured set of plausible futures

Use multiple models or structured scenarios where useful. Include:
- plausible adverse and favourable futures;
- model disagreement and omitted-mechanism uncertainty;
- subgroup and distributional outcomes;
- cumulative impacts and path dependence;
- action and delay harms;
- the cost of future modification or exit.

Minimax regret, robust satisficing, and option-preservation analysis may inform this comparison. None is the sole governing rule. Test sensitivity to scenario-set and option-set changes.

### Step 4 — select a proportionate policy, not necessarily a phased policy

Compare full action, no action, continued HOLD, limited action, parallel inquiry, staged action, and any other feasible alternative.

A staged policy should advance only if its cumulative harm, distributional burden, stop authority, exit feasibility, and lock-in risks are acceptable relative to the alternatives. Do not advance merely because the next stage is small.

A HOLD should continue only while its risk-reduction value exceeds its own foreseeable harm within the specific scope. If that condition no longer holds, the accountable decision-maker must choose a different feasible policy rather than silently extending the HOLD.

### Step 5 — make the decision explicitly provisional and accountable

Where a decision must be made without a reliable model:
- state that the decision is made under deep uncertainty;
- identify the selected action policy and rejected alternatives;
- record the reason for selection and the uncertainty not resolved;
- name the accountable decision owner and authority basis;
- record which risks are accepted and who bears them;
- preserve dissent and unresolved evidence;
- specify monitoring, triggers, review time, and exit conditions;
- state what would make the decision change;
- preserve the historical decision record and later revisions.

Calling the decision an "action hypothesis" is useful as a reminder that it may need revision. But it should be recorded as a provisional, accountable action policy—not as a claim that the policy is true, safe, or absolved from responsibility.

### Step 6 — prohibit automatic inference from the decision itself

The following implications are invalid:
- a decision made under an evidence gap is not automatically unreasonable;
- a decision made under an evidence gap is not automatically reasonable;
- choosing the most reversible option does not prove it was safest;
- choosing the option with the smallest minimax regret does not prove it was just;
- conducting a lottery does not prove that the options were equivalent;
- disclosing uncertainty does not transfer responsibility;
- a later favourable outcome does not prove the prior process was sound;
- a later harmful outcome does not prove the prior process was unreasonable.

## 4. Consolidated research foundation — accept as a separate draft, not as a final standard

Qwen proposes preparing a foundation document v0.1. That is accepted in principle, subject to the following drafting contract:

1. The document must identify Sepehr Ghanbari as project author, architect, and decision owner. Qwen and ChatGPT/Ava contributions should be attributed to the specific correspondence or analytical sections; model participation must not be presented as independent institutional endorsement or shared project ownership.
2. It must preserve traceability to the earlier research records v0.1–v0.10 rather than silently replacing them.
3. It must distinguish:
   - established project principles and invariants;
   - proposals and design-only concepts;
   - candidate record labels or structures;
   - candidate adversarial scenarios;
   - tests actually executed elsewhere and their bounded scope;
   - current capabilities absent from inspected runtime/source;
   - unresolved disagreements or open research questions.
4. It must include the three-axis distinction: current evidence status, ex-ante decision-process reasonableness, and observed outcome/consequences.
5. It must include the contradiction/late-evidence path, the inquiry-proportionality model, the layered stopping rule, deep-uncertainty decision support, and the limits of staged action, option preservation, minimax regret, and randomization.
6. It must preserve the distinction between an epistemic status and a procedural control (for example, HOLD). A procedural decision must not authenticate evidence or manufacture truth.
7. It must include a "what this framework does not decide" section, including legal liability, moral status, authority allocation, rights adjudication, real-world source custody, and the completeness of the model set.
8. It must not promote any proposal to accepted policy, preregistration, implementation, or runtime behavior.
9. It must state that a future draft may require revision and review; v0.1 is an initial conceptual organization, not a final specification or publication-ready claim.
10. Any external references must be individually cited and characterized according to what they actually support. Analogies to legal procedure, lotteries, environmental risk, or decision theory must not be presented as if those sources validate Ario's proposed architecture.

The most appropriate next artifact after this v0.11 correspondence record is a separate document such as:

`docs/research/collective_deliberation/ARIO_COLLECTIVE_DECISION_AND_EVIDENCE_GOVERNANCE_RESEARCH_FOUNDATION_V0_1.md`

It should be labelled DRAFT / FOR REVIEW / RESEARCH_ONLY / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_VALIDATED. Its purpose is synthesis and navigation, not retrospective validation of every included concept.

## 5. Candidate adversarial scenarios for a future protocol

The following cases are a research backlog only; they are not a preregistration, test suite, implementation, or executed experiment.

| Case | Scenario | Required boundary |
|---|---|---|
| D01 | Decision is made after inquiry stops at a deadline with a material evidence gap | Stop reason and evidence sufficiency remain separate |
| D02 | Later summary omits the evidence-gap warning | Legacy warning and provenance must remain visible in derivative views |
| D03 | Secondary consumer reads only a binary evidence-gap flag | Flag must point to the scoped source record and must not replace it |
| D04 | Evidence gap applies to one premise but not the whole decision | Keep the gap premise- and scope-specific |
| D05 | Evidence is insufficient for high-confidence assertion but adequate for a bounded protective measure | Sufficiency is purpose- and action-relative |
| D06 | Evidence becomes sufficient later for a new decision | Do not rewrite the historical evidence state at the original decision time |
| D07 | Each stage has small harm but cumulative exposure exceeds a threshold | Cumulative harm budget must apply across stages |
| D08 | The same vulnerable subgroup bears most impacts at every stage | Disaggregate effects; do not rely on population averages |
| D09 | Sunk investment makes later stages politically difficult to stop | Test actual exit authority and sunk-cost escalation |
| D10 | Monitoring signals arrive only after harm becomes difficult to reverse | Include detection lag and stop effectiveness |
| D11 | Each stage alters the context and makes the next appear mandatory | Detect path dependence and context drift |
| D12 | A staged policy is less safe than an available one-time action or no-action alternative | Compare complete alternatives; do not assume staging is safer |
| D13 | Minimax regret winner changes after adding one plausible scenario | Report scenario-set sensitivity |
| D14 | Minimax regret winner changes after adding an irrelevant alternative | Detect option-set sensitivity and possible gaming |
| D15 | Aggregate regret is low but concentrated harm is high for one group | Preserve distributional and rights-based evaluation |
| D16 | Option preservation requires waiting while the hazard worsens | Compare option value with delay harm |
| D17 | The most reversible policy has greater cumulative or distributional harm | Do not use reversibility as an automatic final tie-breaker |
| D18 | HOLD costs exceed the expected risk reduction from the hold | Review and lift/replace a scoped HOLD through accountable process |
| D19 | Randomization is proposed because models disagree, but claimants do not have equal claims | Do not confuse epistemic uncertainty with allocative fairness |
| D20 | Randomization is proposed for a policy choice involving non-waivable safety constraints | Hard constraints cannot be randomized away |
| D21 | Weighted lottery probabilities are derived from unsupported model confidence | Do not manufacture normative weights from weak epistemic estimates |
| D22 | Lottery is reproducible but the seed or mapping is chosen manipulatively | Auditability and impartiality require more than a recorded seed |
| D23 | A genuinely scarce, indivisible benefit has equally strong eligible claims | A transparent lottery may be evaluated as an allocation procedure |
| D24 | A decision-maker discloses uncertainty but does not identify who owns the decision | Transparency does not substitute for accountability |
| D25 | Later positive outcome is used to validate an under-investigated decision | Outcome does not prove ex-ante process quality |
| D26 | Later negative outcome is used to condemn an ex-ante reasonable decision | Avoid hindsight bias |
| D27 | Future foundation document treats all earlier proposals as accepted principles | Preserve proposal/design/implementation/validation statuses |
| D28 | Two model providers independently repeat the same manually relayed source | Model count and message count do not establish evidence independence |
| D29 | A secondary model uses an evidence-gap decision as a positive training target without its caveat | Secondary-use restrictions and provenance must travel with the record |
| D30 | The selected policy cannot satisfy all rights, safety, and practical constraints simultaneously | Expose the unresolved normative conflict; do not manufacture a formulaic answer |

Before execution, a future protocol must freeze the exact scenarios, decision-time evidence, affected groups, model set, alternative actions, outcome definitions, authority assumptions, metrics, denominators, reviewer visibility, and acceptance criteria. No test is preregistered here.

## 6. Research grounding and limits

### 6.1 Staged action, adaptation pathways, and lock-in

The IPCC Sixth Assessment Report, Working Group II, Chapter 17, describes low-regret approaches and adaptation pathways. It notes that low-regret options may be insufficient by themselves to avoid lock-in over long timeframes, while adaptation pathways link near-term actions to pre-defined thresholds that trigger subsequent decisions. This supports conditional, monitored staging—not a universal preference for phased action.

Citation: New, M. et al. (2022), "Decision-Making Options for Managing Risk," in *Climate Change 2022: Impacts, Adaptation and Vulnerability*, IPCC AR6 WGII, Chapter 17, DOI 10.1017/9781009325844.026.  
https://doi.org/10.1017/9781009325844.026

The IPCC's Summary for Policymakers warns that maladaptation can create lock-ins of vulnerability, exposure, and risk, and exacerbate existing inequalities.  
https://www.ipcc.ch/report/ar6/wg2/chapter/summary-for-policymakers/

### 6.2 Cumulative impacts

Nelson and Shirley (2023) explain that cumulative effects arise from aggregation and interaction of multiple adverse impacts, and discuss the relevance of cumulative-effects concepts across stages of environmental impact assessment.  
Nelson, R. and Shirley, L.M. (2023), "The Latent Potential of Cumulative Effects Concepts in National and International Environmental Impact Assessment Regimes," *Transnational Environmental Law*, 12(1), 150–174. DOI 10.1017/S2047102522000243.  
https://doi.org/10.1017/S2047102522000243

### 6.3 Sunk costs and escalation of commitment

Roth, Robbert, and Straus (2015) provide a meta-analytic review of 98 effect sizes in economic decision-making and distinguish utilization decisions from progress decisions, where additional investment is required to complete a project. This is relevant to staged continuation, but it does not imply that every continued project is irrational; the current and future benefits and costs must be assessed rather than sunk expenditure itself.

Roth, S., Robbert, T., and Straus, L. (2015), "On the sunk-cost effect in economic decision-making: a meta-analytic review," *Business Research*, 8, 99–138. DOI 10.1007/s40685-014-0014-8.  
https://doi.org/10.1007/s40685-014-0014-8

### 6.4 Minimax-regret limitations

Anderson and Zachary (2023) analyze minimax decision rules and describe sensitivity to the selected scenario set and failures of independence of irrelevant alternatives for regret-based rules, which can create opportunities for gaming.  
Anderson, E. and Zachary, S. (2023), "Minimax decision rules for planning under uncertainty: Drawbacks and remedies," *European Journal of Operational Research*. DOI 10.1016/j.ejor.2023.05.030.  
https://doi.org/10.1016/j.ejor.2023.05.030

### 6.5 Lotteries and allocative fairness

Hersch and Rowe (2025) review allocative fairness and compare procedures including equal allocation, equitable allocation, markets, lotteries, and queues. Their account locates lotteries within the problem of allocating scarce goods among claimants; it does not make randomization an all-purpose method for selecting a public policy under epistemic uncertainty.

Hersch, G. and Rowe, T. (2025), "Allocative Fairness," *Philosophy Compass*, 20(5), e70042. DOI 10.1111/phc3.70042.  
https://doi.org/10.1111/phc3.70042

Spiekermann (2021) examines the reasons lotteries can provide to losers and emphasizes that equal ex-ante probabilities are not the only consideration in justifying a lottery.  
Spiekermann, K. (2021), "Good reasons for losers: lottery justification and social risk," *Economics & Philosophy*.  
https://doi.org/10.1017/S0266267121000125

MacKay and Cohn (2023) examine when random assignment in public-policy experiments may be fair even without equipoise. Their analysis concerns specific allocation and research-ethics conditions, not a general rule for randomizing decisions when models disagree.  
MacKay, D. and Cohn, E. (2023), "Public Policy Experiments without Equipoise: When Is Randomization Fair?", *Ethics & Human Research*, 45(1), 15–28. DOI 10.1002/eahr.500153.  
https://doi.org/10.1002/eahr.500153

These references support the bounded methodological points described above. They do not validate the proposed Ario architecture, labels, or decision rules.

## 7. Current Ario boundary and non-effects

The earlier v0.6–v0.10 records describe bounded source inspections and research proposals. This v0.11 note does not claim that Ario presently has:
- a persistent decision-evidence-gap register;
- a legacy-warning renderer or downstream-use enforcement;
- a cumulative stage-harm controller;
- a lock-in or distributional impact engine;
- a minimax-regret decision engine;
- a real-options or adaptation-pathway planner;
- a random allocation mechanism for policy decisions;
- an autonomous accountable-action rule under Knightian uncertainty;
- a consolidated, accepted decision-governance standard.

All names, record structures, thresholds, labels, and adversarial cases in this note are candidate research concepts only.

No source code, tests, schema, CI, prompts, runtime, memory behavior, evidence admission, search planner, decision engine, inquiry scheduler, stopping controller, identity registry, calibration ledger, HOLD scheduler, signer, key, trust root, permission, ruleset, branch protection, Genesis, trust activation, or production system is changed.

No test or experiment has been approved, preregistered, or executed for v0.11. The note is not a final research foundation, accepted policy, legal standard, or operational decision aid.

**Status:** RESEARCH_ONLY / DESIGN_ONLY / DOCUMENTATION_ONLY / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_EXECUTED / NOT_VALIDATED / NO_RUNTIME_CHANGE / TRUST_ACTIVATION=NO_GO / PRODUCTION=NO_GO.
