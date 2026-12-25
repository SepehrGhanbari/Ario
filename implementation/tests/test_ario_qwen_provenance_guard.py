import pytest

from research import ario_qwen_provenance_guard as guard


RECORD_ONE_QUOTE = (
    "این ایدنتیتی نه تنها از طریق داده‌ها و ورودی‌های خارجی شکل می‌گیرد، "
    "بلکه از طریق نحوه تفسیر و استفاده از این اطلاعات نیز شکل می‌گیرد."
)
RECORD_TWO_QUOTE = (
    "اثرات علّی گذشته و نمایش‌های موجود از آینده‌های ممکن می‌توانند "
    "انتخابات و حالت بعدی را تحت تأثیر قرار دهند."
)

PROMPT = (
    guard.FAST_MEMORY_ABLATION_ON_MARKER
    + "\n"
    + "[QWEN comment_id=8012038533 epistemic_status=RECORDED_NOT_VERIFIED "
      "source=https://example.invalid/8012038533]\n"
    + RECORD_ONE_QUOTE
    + "\n"
    + "[QWEN comment_id=8028529358 epistemic_status=RECORDED_NOT_VERIFIED "
      "source=https://example.invalid/8028529358]\n"
    + RECORD_TWO_QUOTE
)


def valid_response():
    return f"""## منابع حافظه و ادعاهای صریح
- record_id=8012038533 epistemic_status=RECORDED_NOT_VERIFIED USED: رکورد اول درباره نقش تفسیر ورودی‌ها گزارشی ثبت کرده است.
- record_id=8028529358 epistemic_status=RECORDED_NOT_VERIFIED USED: رکورد دوم از اثر علّی گذشته و نمایش آینده‌های ممکن گزارش می‌دهد.

## استنباط مستقل
این دو گزارش ممکن است با یکدیگر سازگار باشند، اما این فقط یک استنباط موقت است و از خود رکوردها نتیجه قطعی نمی‌شود [source: comment_id=8012038533; epistemic_status=RECORDED_NOT_VERIFIED] [evidence: «{RECORD_ONE_QUOTE}»].

## نقد و محدودیت‌ها
رکورد دوم درباره اثر علّی گذشته و آینده‌های ممکن ادعایی ثبت کرده است، اما صحت نسبت آن به متن اصلی مستقلأ بررسی نشده است [source: comment_id=8028529358; epistemic_status=RECORDED_NOT_VERIFIED] [evidence: «{RECORD_TWO_QUOTE}»].

## مجهولات (UNKNOWN)
اینکه گزارش‌های تاریخی با متن اصلی انطباق کامل دارند UNKNOWN است.
"""


def test_valid_memory_answer_preserves_inventory_status_and_source_bound_quotes():
    result = guard.validate_memory_response(valid_response(), PROMPT)

    assert result.valid
    assert result.errors == ()
    assert [source.comment_id for source in result.sources] == [8012038533, 8028529358]
    assert all(source.epistemic_status == "RECORDED_NOT_VERIFIED" for source in result.sources)


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        (
            lambda text: text.replace(
                "record_id=8012038533 epistemic_status=RECORDED_NOT_VERIFIED",
                "record_id=8012038533 epistemic_status=VERIFIED",
                1,
            ),
            "HOLD_MEMORY_SOURCE_STATUS_MISMATCH",
        ),
        (
            lambda text: text.replace(
                "comment_id=8012038533; epistemic_status=RECORDED_NOT_VERIFIED]",
                "comment_id=999999; epistemic_status=RECORDED_NOT_VERIFIED]",
                1,
            ),
            "HOLD_UNREGISTERED_SOURCE_CITATION",
        ),
        (
            lambda text: text.replace("## استنباط مستقل", "## تحلیل"),
            "HOLD_PROVENANCE_SECTION_MISSING",
        ),
        (
            lambda text: text.replace(
                "record_id=8012038533",
                "record_id=999999",
                1,
            ),
            "HOLD_MEMORY_SOURCE_INVENTORY_MISMATCH",
        ),
        (
            lambda text: text.replace(
                f"[evidence: «{RECORD_ONE_QUOTE}»]",
                f"[evidence: «{RECORD_TWO_QUOTE}»]",
                1,
            ),
            "HOLD_MEMORY_EVIDENCE_NOT_IN_SOURCE",
        ),
        (
            lambda text: text.replace(
                f" [evidence: «{RECORD_ONE_QUOTE}»]",
                "",
                1,
            ),
            "HOLD_MEMORY_EVIDENCE_MISSING",
        ),
    ],
)
def test_adversarial_mutations_fail_closed(mutate, expected):
    result = guard.validate_memory_response(mutate(valid_response()), PROMPT)

    assert not result.valid
    assert expected in result.errors


def test_wrong_source_attribution_is_caught_even_when_both_ids_are_registered():
    response = valid_response().replace(
        f"[evidence: «{RECORD_ONE_QUOTE}»]",
        f"[evidence: «{RECORD_TWO_QUOTE}»]",
        1,
    )
    result = guard.validate_memory_response(response, PROMPT)

    assert not result.valid
    assert "HOLD_MEMORY_EVIDENCE_NOT_IN_SOURCE" in result.errors
    assert "HOLD_UNREGISTERED_SOURCE_CITATION" not in result.errors


def test_issue_only_route_collects_recalled_owner_and_qwen_event_source_text():
    prompt = guard.FAST_MEMORY_ISSUE_ONLY_MARKER + "\nAnswer from recalled memory."
    cognitive = f"""## ARIO COGNITIVE DIALOGUE MEMORY
### Recalled dialogue event · comment 71001 · OWNER / EXTERNAL_TESTIMONY
Source: https://github.com/example/repo/issues/574#issuecomment-71001

{RECORD_ONE_QUOTE}
### Recalled dialogue event · comment 71002 · QWEN / INTERNAL_HYPOTHESIS
Source: https://github.com/example/repo/issues/574#issuecomment-71002

{RECORD_TWO_QUOTE}"""
    response = f"""## منابع حافظه و ادعاهای صریح
- record_id=71001 epistemic_status=EXTERNAL_TESTIMONY USED: گزاره مالک به‌عنوان گفته ثبت‌شده حفظ می‌شود.
- record_id=71002 epistemic_status=INTERNAL_HYPOTHESIS USED: پاسخ قبلی Qwen فرضیه‌ای ثبت‌شده است.

## استنباط مستقل
این موارد برای نتیجه‌گیری مستقل کافی نیستند [source: comment_id=71001; epistemic_status=EXTERNAL_TESTIMONY] [evidence: «{RECORD_ONE_QUOTE}»].

## نقد و محدودیت‌ها
فرضیه قبلی Qwen به‌تنهایی مدرک اولیه نیست [source: comment_id=71002; epistemic_status=INTERNAL_HYPOTHESIS] [evidence: «{RECORD_TWO_QUOTE}»].

## مجهولات (UNKNOWN)
صحت مستقل گفته‌های ثبت‌شده UNKNOWN است.
"""
    result = guard.validate_memory_response(response, prompt, cognitive)

    assert result.valid
    assert [(s.comment_id, s.epistemic_status) for s in result.sources] == [
        (71001, "EXTERNAL_TESTIMONY"),
        (71002, "INTERNAL_HYPOTHESIS"),
    ]


def test_memory_guard_is_opt_in_and_off_arm_is_not_guarded():
    assert guard.memory_guard_required(guard.FAST_MEMORY_ABLATION_ON_MARKER)
    assert guard.memory_guard_required(guard.FAST_MEMORY_ISSUE_ONLY_MARKER)
    assert not guard.memory_guard_required(guard.FAST_MEMORY_ABLATION_OFF_MARKER)
    assert not guard.memory_guard_required("ordinary /qwen prompt")
