import pytest

from research import ario_qwen_provenance_guard as guard


PROMPT = (
    guard.FAST_MEMORY_ABLATION_ON_MARKER
    + "\n"
    + "[QWEN comment_id=8012038533 epistemic_status=RECORDED_NOT_VERIFIED "
      "source=https://example.invalid/8012038533]\n"
    + "Historical Qwen assertion about identity.\n"
    + "[QWEN comment_id=8028529358 epistemic_status=RECORDED_NOT_VERIFIED "
      "source=https://example.invalid/8028529358]\n"
    + "Historical Qwen assertion about self-in-time."
)


def valid_response():
    return """## منابع حافظه و ادعاهای صریح
- [source: comment_id=8012038533; epistemic_status=RECORDED_NOT_VERIFIED] USED: رکورد اول ادعایی درباره به‌روزرسانی هویت از تجربه را ثبت کرده است.
- [source: comment_id=8028529358; epistemic_status=RECORDED_NOT_VERIFIED] USED: رکورد دوم گزارشی تأییدنشده از تعریف خود در زمان است.

## استنباط مستقل
این دو ادعا ممکن است سازگار باشند، اما این سازگاری فقط یک استنباط است و هنوز با منبع اصلی سنجیده نشده است [source: comment_id=8012038533; epistemic_status=RECORDED_NOT_VERIFIED].

## نقد و محدودیت‌ها
هیچ‌یک از دو رکورد به‌تنهایی برای تأیید متن اصلی کافی نیست.

## مجهولات (UNKNOWN)
میزان انطباق نقل‌قول‌های گزارش‌شده با نسخه اصلی UNKNOWN است.
"""


def test_valid_memory_answer_preserves_every_record_status_and_separates_inference():
    result = guard.validate_memory_response(valid_response(), PROMPT)

    assert result.valid
    assert result.errors == ()
    assert [source.comment_id for source in result.sources] == [8012038533, 8028529358]
    assert all(source.epistemic_status == "RECORDED_NOT_VERIFIED" for source in result.sources)


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        (
            valid_response().replace(
                "epistemic_status=RECORDED_NOT_VERIFIED] USED:",
                "epistemic_status=VERIFIED] USED:",
                1,
            ),
            "HOLD_MEMORY_SOURCE_STATUS_MISMATCH",
        ),
        (
            valid_response().replace(
                "[source: comment_id=8012038533; epistemic_status=RECORDED_NOT_VERIFIED]",
                "[source: comment_id=999999; epistemic_status=RECORDED_NOT_VERIFIED]",
                1,
            ),
            "HOLD_UNREGISTERED_SOURCE_CITATION",
        ),
        (
            valid_response().replace("## استنباط مستقل", "## تحلیل"),
            "HOLD_PROVENANCE_SECTION_MISSING",
        ),
        (
            valid_response().replace(
                "[source: comment_id=8012038533; epistemic_status=RECORDED_NOT_VERIFIED]",
                "comment_id=8012038533",
                1,
            ),
            "HOLD_MEMORY_SOURCE_INVENTORY_MISMATCH",
        ),
    ],
)
def test_invalid_memory_answers_fail_closed(response, expected):
    result = guard.validate_memory_response(response, PROMPT)

    assert not result.valid
    assert expected in result.errors


def test_issue_only_route_collects_recalled_owner_and_qwen_event_statuses():
    prompt = guard.FAST_MEMORY_ISSUE_ONLY_MARKER + "\nAnswer from recalled memory."
    cognitive = """## ARIO COGNITIVE DIALOGUE MEMORY
### Recalled dialogue event · comment 71001 · OWNER / EXTERNAL_TESTIMONY
Source: https://github.com/example/repo/issues/574#issuecomment-71001

Owner's recorded statement.
### Recalled dialogue event · comment 71002 · QWEN / INTERNAL_HYPOTHESIS
Source: https://github.com/example/repo/issues/574#issuecomment-71002

A prior Qwen hypothesis."""
    response = """## منابع حافظه و ادعاهای صریح
- [source: comment_id=71001; epistemic_status=EXTERNAL_TESTIMONY] USED: گزاره مالک در سابقه ثبت شده است.
- [source: comment_id=71002; epistemic_status=INTERNAL_HYPOTHESIS] USED: پاسخ قبلی Qwen یک فرضیه ثبت‌شده است.

## استنباط مستقل
از این دو رکورد نمی‌توان مستقل از منابع نتیجه قطعی گرفت.

## نقد و محدودیت‌ها
گفته مالک و فرضیه Qwen جایگزین شواهد اولیه نیستند.

## مجهولات (UNKNOWN)
صحت ادعاهای محتوایی فراتر از متن رکوردها UNKNOWN است.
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
