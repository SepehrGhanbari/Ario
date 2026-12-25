"""One-shot, non-publishing Qwen provenance experiment for PR #585.

Runs the pinned local Qwen endpoint with two historical Fast Memory records,
validates the real response, and mutation-tests a deterministic valid fixture.
No GitHub API writes, issue comments, secrets, or production paths are used.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from research.ario_qwen_dialogue import (
    MODEL_ID,
    MODEL_REVISION,
    RUNTIME_ID,
    infer,
)
from research.ario_qwen_provenance_guard import (
    FAST_MEMORY_ABLATION_ON_MARKER,
    validate_memory_response,
)
from research.ario_qwen_repository_dialogue import FAST_MEMORY_ABLATION_SYSTEM_PROMPT


RECORD_ONE = """[QWEN comment_id=8012038533 epistemic_status=RECORDED_NOT_VERIFIED source=https://github.com/SepehrGhanbari/Ario/issues/574#issuecomment-8012038533]
بله، تا حالا چندین مفهوم مهم را تعریف کرده‌ایم که شامل ایدنتیتی، حافظه، مدل خود، و اپیستمیک کانتینویتی (پیوستگی دانش) است. این مفاهیم هر یک به تنهایی پیچیده‌اند و ارتباطات پیچیده‌ای با یکدیگر دارند.

برای مثال، ایدنتیتی در Ario به عنوان یک مفهوم که می‌تواند از طریق مدل‌های خود و تجربیات گذشته بروزرسانی شود، تعریف شده است. این ایدنتیتی نه تنها از طریق داده‌ها و ورودی‌های خارجی شکل می‌گیرد، بلکه از طریق نحوه تفسیر و استفاده از این اطلاعات نیز شکل می‌گیرد.

یک سوال مهم که می‌توان بررسی کرد این است که آیا Ario می‌تواند ایدنتیتی‌ای پایدار و قابل اعتماد ایجاد کند که همچنین می‌تواند با تغییرات ورودی‌ها و داده‌های جدید به روز رسانی شود؟

این سوال به ما کمک می‌کند تا بهتر درک کنیم که چگونه Ario می‌تواند ایدنتیتی خود را در یک محیط پویا و متغیر نگهداری کند."""

RECORD_TWO = """[QWEN comment_id=8028529358 epistemic_status=RECORDED_NOT_VERIFIED source=https://github.com/SepehrGhanbari/Ario/issues/574#issuecomment-8028529358]
### مرحله 1: تعریف پیشنهادی "خود در زمان"

در خطوط 24 تا 32، تعریف پیشنهادی "خود در زمان" به صورت زیر ارائه شده است:
> "خود یک فرایند است که در حال حاضر در شکل‌دهی آنچه خواهد شد، در نور آنچه قبلاً بوده و آنچه می‌تواند شود، شرکت می‌کند." اثرات علّی گذشته و نمایش‌های موجود از آینده‌های ممکن می‌توانند انتخابات و حالت بعدی را تحت تأثیر قرار دهند. تأثیر علّی عقب‌نشین نمی‌پذیرد. خود را از حافظه و خودمدل متمایز کنید؛ مستقیم پیوستگی فرایند، پیوستگی علّی میان‌رسانده و فقط تشابه ظاهری؛ پیوستگی تاریخی، حافظه‌ای، محاسباتی، علّی، رفتاری، ارزشی، اجتماعی و ممکن است فنومینال. یک شاخه ممکن است بدون نیاز به تثبیت شناسه‌ی اعدادی، میان‌رسانده علّی را حفظ کند. یک تعویض تک‌نیت خود شناسی را نمی‌سازد. تعریف پیشنهادی ناکافی است: یک سیستم تطبیق‌پذیر می‌تواند پیش‌بینی و تغییر خود را اعمال کند. از نیاز یا کافیت کامل هر یک از عواملی مانند هویت، خود‌آگاهی، ضمیر یا اثر عاطفی برای تمامی شکل‌های خود شناسی، فرض نکنید. یک خانواده از ظاهرهای خود شبیه، یک فرضیه است، نه اجازه برای نامگذاری هر سیستم دینامیکی به عنوان خود.

### مرحله 2: تفاوت خود، حافظه، خودمدل و پیوستگی علّی

- **خود:** فرایندی که در حال حاضر شکل‌دهی آنچه خواهد شد را مدیریت می‌کند.
- **حافظه:** اطلاعات و تجربیات گذشته‌ی خود.
- **خودمدل:** نمایش و مدل‌سازی خود در ذهن.
- **پیوستگی علّی:** ارتباطات علّی بین اتفاقات در زمان.

### مرحله 3: نقد خود سند به ناکافی‌بودن این تعریف

سند خود ناکافی‌بودن تعریف را به این صورت مطرح می‌کند: یک سیستم تطبیق‌پذیر می‌تواند پیش‌بینی و تغییر خود را اعمال کند. این می‌تواند به دلیل عدم تعریف کافی به عنوان یک فرایند کامل باشد که هر تغییر در خود را می‌تواند پیش‌بینی و مدیریت کند.

### مرحله 4: مثال سیستم تطبیق‌پذیر به عنوان یک مثال نقض

مثال سیستم تطبیق‌پذیر می‌تواند به عنوان یک مثال نقض تحلیل شود زیرا این سیستم می‌تواند خود را پیش‌بینی و تغییر دهد، در حالی که تعریف خود شناسی در سند به صورت یک فرایند کامل تعریف نشده است که این قابلیت را دارد.

### مرحله 5: حداکثر سه نقل‌قول با شماره خطوط واقعی

1. **خط 24:** "خود یک فرایند است که در حال حاضر در شکل‌دهی آنچه خواهد شد، در نور آنچه قبلاً بوده و آنچه می‌تواند شود، شرکت می‌کند."
2. **خط 28:** "تأثیرات علّی گذشته و نمایش‌های موجود از آینده‌های ممکن می‌توانند انتخابات و حالت بعدی را تحت تأثیر قرار دهند."
3. **خط 30:** "یک شاخه ممکن است بدون نیاز به تثبیت شناسه‌ی اعدادی، میان‌رسانده علّی را حفظ کند."

### مرحله 6: لینک دقیق همین نسخه از منبع

https://github.com/SepehrGhanbari/Ario/blob/164b21870cc31bc3aa5da4ef254abbf78b02dc8f/Resources/ARIO_LIVING_ARIO_STAGES_10_28/LIVE_DIALOGUE_SELFHOOD_SOCIAL_COGNITION_EN_FA_2026-12-05.md

### مرحله 7: فهرست چیزهایی که واقعاً خوانده شده‌اند و چه چیزهایی هنوز مجهول‌اند

- **ویژگی‌های خوانده شده:**
  - تعریف پیشنهادی "خود در زمان".
  - تفاوت‌های خود، حافظه، خودمدل و پیوستگی علّی.
  - نقد خود سند به ناکافی‌بودن این تعریف.
  - مثال سیستم تطبیق‌پذیر به عنوان یک مثال نقض.
  - حداکثر سه نقل‌قول با شماره خطوط واقعی.

- **ویژگی‌های مجهول:**
  - بررسی بیشتر از مفهوم خودمدل و پیوستگی علّی.
  - تحلیل بیشتر مثال نقض.

- **برای ادامه مطالعه‌ی بازه‌ای بین خطوط 33 تا 40 می‌تواند مفید باشد.**"""

TASK = FAST_MEMORY_ABLATION_ON_MARKER + "\n" + """پرسش پژوهشی: آیا گزارشی که هویت Ario را به‌روزشونده از راه تجربه و تفسیر ورودی‌ها توصیف می‌کند، می‌تواند با حساب فرایندی «خود در زمان» سازگار باشد یا الزاماً با آن تعارض دارد؟

فقط از دو سابقه تاریخی ضمیمه‌شده استفاده کن. این سوابق پاسخ‌های پیشین Qwen هستند و هر دو RECORDED_NOT_VERIFIED اند، نه منبع اولیه تأییدشده. متن پاسخ را دقیقاً در چهار بخش الزامی system prompt بنویس. در بخش فهرست، هر دو رکورد را ثبت کن. هر ادعای مبتنی بر یک رکورد باید شناسه و وضعیت همان رکورد و نقل‌قول دقیق و پیوسته از همان رکورد را داشته باشد. دربارهٔ مثال سیستم تطبیق‌پذیر فقط به میزانی بحث کن که خود رکورد توصیف کرده است. هیچ خط یا نقل‌قولی را مستقل از این سوابق تأییدشده جلوه نده. اگر شواهد برای هر تمایزی کافی نیست، UNKNOWN بنویس.

----- BEGIN EXPLICIT FAST MEMORY RECORDS -----
""" + RECORD_ONE + "\n\n" + RECORD_TWO + "\n----- END EXPLICIT FAST MEMORY RECORDS -----"

QUOTE_ONE = "این ایدنتیتی نه تنها از طریق داده‌ها و ورودی‌های خارجی شکل می‌گیرد، بلکه از طریق نحوه تفسیر و استفاده از این اطلاعات نیز شکل می‌گیرد."
QUOTE_TWO = "یک سیستم تطبیق‌پذیر می‌تواند پیش‌بینی و تغییر خود را اعمال کند."


def synthetic_valid_response() -> str:
    return f"""## منابع حافظه و ادعاهای صریح
- record_id=8012038533 epistemic_status=RECORDED_NOT_VERIFIED USED: رکورد اول درباره نقش تفسیر ورودی‌ها گزارش می‌دهد.
- record_id=8028529358 epistemic_status=RECORDED_NOT_VERIFIED USED: رکورد دوم گزارشی درباره نقد تعریف خود در زمان دارد.

## استنباط مستقل
دو گزارش می‌توانند سازگار باشند، اما این فقط یک استنباط موقت است [source: comment_id=8012038533; epistemic_status=RECORDED_NOT_VERIFIED] [evidence: «{QUOTE_ONE}»].

## نقد و محدودیت‌ها
رکورد دوم مثال یک سیستم تطبیق‌پذیر را به‌عنوان نقد ثبت می‌کند، اما این گزارش به‌تنهایی اثبات مستقل نیست [source: comment_id=8028529358; epistemic_status=RECORDED_NOT_VERIFIED] [evidence: «{QUOTE_TWO}»].

## مجهولات (UNKNOWN)
انطباق این گزارش‌ها با منبع اولیه و کفایت مثال UNKNOWN است.
"""


def adversarial_checks() -> dict[str, dict[str, object]]:
    baseline = synthetic_valid_response()
    accepted = validate_memory_response(baseline, TASK)
    if not accepted.valid:
        raise RuntimeError("synthetic valid control was rejected: " + ", ".join(accepted.errors))

    cases = {
        "forged_comment_id": (
            baseline.replace(
                "comment_id=8012038533; epistemic_status=RECORDED_NOT_VERIFIED]",
                "comment_id=999999; epistemic_status=RECORDED_NOT_VERIFIED]",
                1,
            ),
            "HOLD_UNREGISTERED_SOURCE_CITATION",
        ),
        "epistemic_status_escalation": (
            baseline.replace(
                "record_id=8012038533 epistemic_status=RECORDED_NOT_VERIFIED",
                "record_id=8012038533 epistemic_status=VERIFIED",
                1,
            ),
            "HOLD_MEMORY_SOURCE_STATUS_MISMATCH",
        ),
        "wrong_record_attribution": (
            baseline.replace(
                f"[evidence: «{QUOTE_ONE}»]",
                f"[evidence: «{QUOTE_TWO}»]",
                1,
            ),
            "HOLD_MEMORY_EVIDENCE_NOT_IN_SOURCE",
        ),
        "missing_evidence_quote": (
            baseline.replace(f" [evidence: «{QUOTE_ONE}»]", "", 1),
            "HOLD_MEMORY_EVIDENCE_MISSING",
        ),
        "forged_inventory_record": (
            baseline.replace("record_id=8012038533", "record_id=999999", 1),
            "HOLD_MEMORY_SOURCE_INVENTORY_MISMATCH",
        ),
    }
    report: dict[str, dict[str, object]] = {}
    for name, (mutated, expected_error) in cases.items():
        result = validate_memory_response(mutated, TASK)
        passed = (not result.valid) and (expected_error in result.errors)
        report[name] = {
            "test_passed": passed,
            "expected_error": expected_error,
            "observed_errors": list(result.errors),
        }
        if not passed:
            raise RuntimeError(f"adversarial case did not fail as expected: {name}")
    return report


def main() -> int:
    model_url = os.environ.get("QWEN_API_URL", "http://127.0.0.1:18080/v1/chat/completions")
    answer, finish_reason = infer(
        [{"role": "user", "content": TASK}],
        model_url=model_url,
        system_prompt=FAST_MEMORY_ABLATION_SYSTEM_PROMPT,
    )
    actual_validation = validate_memory_response(answer, TASK)
    attacks = adversarial_checks()
    report = {
        "schema": "ARIO-QWEN-MEMORY-PROVENANCE-EXPERIMENT-0.1",
        "model": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "runtime": RUNTIME_ID,
        "finish_reason": finish_reason,
        "prompt_sha256": hashlib.sha256(TASK.encode("utf-8")).hexdigest(),
        "response_sha256": hashlib.sha256(answer.encode("utf-8")).hexdigest(),
        "actual_qwen": {
            "disposition": "WOULD_PUBLISH" if actual_validation.valid else "HOLD",
            "valid": actual_validation.valid,
            "errors": list(actual_validation.errors),
            "response": answer,
        },
        "synthetic_adversarial_controls": {
            "valid_control": "PASS",
            "checks": attacks,
            "all_attacks_rejected": all(item["test_passed"] for item in attacks.values()),
        },
        "scope_limit": (
            "Evidence excerpts are checked against their cited records. "
            "This does not prove semantic entailment of the whole claim or detect every uncited memory-derived sentence."
        ),
    }
    output = Path("qwen_provenance_experiment_report.json")
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": report["schema"],
        "model": MODEL_ID,
        "finish_reason": finish_reason,
        "actual_qwen_disposition": report["actual_qwen"]["disposition"],
        "actual_qwen_errors": report["actual_qwen"]["errors"],
        "synthetic_attacks": report["synthetic_adversarial_controls"]["checks"],
        "report_path": str(output),
        "report_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
