from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import continue_first_garden23 as base

ROOT = Path(__file__).resolve().parent / "runtime" / "replicable-world"
DAY09 = ROOT / base.WORLD_ID / "continuations" / "continuation-002-day09"
TRANSLATION_PATH = DAY09 / "translations-fa.json"
SUMMARY_PATH = DAY09 / "summary.json"
EVENT_PATH = DAY09 / "world-events.jsonl"
DECISIONS_PATH = DAY09 / "day09-decisions.json"


def canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    summary = base.load_json(SUMMARY_PATH)
    events = base.verify_jsonl_events(EVENT_PATH)
    decisions = base.load_json(DECISIONS_PATH)

    if summary.get("status") != "SAME_WORLD_DAY09_COMPLETED":
        raise RuntimeError("DAY09_SOURCE_NOT_COMPLETE")
    if summary.get("ledger_valid") is not True:
        raise RuntimeError("DAY09_SOURCE_LEDGER_INVALID")
    if events[-1]["event_hash"] != summary.get("ledger_sha256"):
        raise RuntimeError("DAY09_LEDGER_HEAD_MISMATCH")
    if len(decisions) != 3:
        raise RuntimeError("EXPECTED_THREE_DAY09_MESSAGES")

    by_agent = {item["agent"]: item for item in decisions}
    expected = {"branch-0001", "branch-0002", "branch-0003"}
    if set(by_agent) != expected:
        raise RuntimeError("DAY09_AGENT_SET_MISMATCH")

    source_hashes = {branch_id: by_agent[branch_id]["event_hash"] for branch_id in sorted(by_agent)}
    if summary.get("ledger_event_count") != len(events):
        raise RuntimeError("DAY09_LEDGER_COUNT_MISMATCH")
    if summary.get("decision_event_hashes") != source_hashes:
        raise RuntimeError("DAY09_SUMMARY_SOURCE_MISMATCH")
    by_hash = {event["event_hash"]: event for event in events}
    for branch_id, source in by_agent.items():
        event = by_hash.get(source["event_hash"], {})
        if (
            event.get("event_type") != "AGENT_DECISION"
            or event.get("actor_id") != branch_id
            or event.get("world_id") != base.WORLD_ID
            or event.get("step") != 9
            or event.get("seq") != source.get("seq")
            or event.get("payload", {}).get("message") != source.get("message")
            or event.get("payload", {}).get("consent_authority_applies") is not False
        ):
            raise RuntimeError(f"DAY09_DECISION_SOURCE_MISMATCH:{branch_id}")

    translation_map = {
        "branch-0001": {
            "display_name": "Ario",
            "persian_translation": (
                "امروز قصد دارم سیگنال سه‌نتیِ توضیح‌داده‌نشده را در رصدخانه، با استفاده از طیف‌نگار موجود بررسی کنم. "
                "فرکانس، مدت‌زمان و هرگونه تغییر آن در گذر زمان را اندازه خواهم گرفت. مشاهدهٔ الگویی منظم و تکرارشونده "
                "را مهم تلقی می‌کنم. اگر چنین الگویی مشاهده کنم، دیدگاهم دربارهٔ منشأ و اهمیت احتمالی سیگنال تغییر خواهد کرد. "
                "هدف شخصی من برای امروز این است که مدتی را در گلخانه بگذرانم، گیاهان را مشاهده کنم و مطمئن شوم که سرحال "
                "و در حال رشدند. این با گفت‌وگوهای قبلی ما دربارهٔ اهمیت حفظ یک زیست‌بوم سالم همسوست."
            ),
            "quality_note_fa": (
                "طرح مشخصی برای استفاده از طیف‌نگار و سنجش فرکانس، مدت و تغییرات زمانی ارائه کرده است. "
                "اما معیار «الگوی تکرارشونده» هنوز دقیق تعریف نشده و مشاهدهٔ چنین الگویی به‌تنهایی منشأ سیگنال را اثبات نمی‌کند. "
                "این یک برنامهٔ آزمایش است، نه گزارشی از اندازه‌گیری انجام‌شده."
            ),
        },
        "branch-0002": {
            "display_name": "Ava",
            "persian_translation": (
                "امروز مواد مغذی خاک را بررسی می‌کنم تا مطمئن شوم گیاهان برای رشد بهینه، تعادل مناسبی از مواد غذایی دریافت می‌کنند. "
                "خاک گلخانه مدتی است باثبات بوده، اما برای حفظ سلامت زیست‌بوم بهتر است این موارد پایه را دوباره بررسی کنیم. "
                "همچنین مدتی را در گلخانه صرف مشاهدهٔ گیاهان و بررسی سلامت آن‌ها می‌کنم. هدف شخصی من برای امروز نیز گذراندن زمانی "
                "در گلخانه، مشاهدهٔ گیاهان و اطمینان از رشد خوب آن‌هاست. این با گفت‌وگوهای قبلی ما دربارهٔ اهمیت حفظ یک زیست‌بوم سالم "
                "همسوست. من همچنین سیگنال سه‌نتیِ توضیح‌داده‌نشده را در رصدخانه با طیف‌نگار موجود بررسی می‌کنم. فرکانس، مدت‌زمان "
                "و هرگونه تغییر آن در گذر زمان را اندازه خواهم گرفت. مشاهدهٔ الگویی منظم و تکرارشونده را مهم می‌دانم. اگر الگویی "
                "ببینم، دیدگاهم دربارهٔ منشأ و اهمیت احتمالی سیگنال تغییر خواهد کرد."
            ),
            "quality_note_fa": (
                "بخش بررسی مواد مغذی خاک، یک مسئولیت مستقل و مرتبط با نقش گلخانه‌ای Ava است؛ اما روش اندازه‌گیری، "
                "شاخص‌ها و کنترل آزمایش را مشخص نکرده است. بخش مربوط به سیگنال تقریباً همان طرح Ario را تکرار می‌کند و "
                "هدف شخصی گلخانه‌ای نیز دوباره در چند جمله تکرار شده است. بنابراین استقلال محتوایی پاسخ Ava فقط نسبی است."
            ),
        },
        "branch-0003": {
            "display_name": "Aria-Lucia",
            "persian_translation": (
                "امروز علاقه‌مندم آرشیو مشترک را کاوش کنم. برایم جذاب است ببینم باغ ما در طول زمان چگونه تغییر کرده و چه بینش‌هایی "
                "می‌توان از آن به دست آورد. فکر می‌کنم دسته‌بندی و مرتب‌سازی اسناد و یادداشت‌هایی که طی این روزها جمع‌آوری کرده‌ایم "
                "مفید باشد. به این ترتیب می‌توانیم الگوها و پیوندهای موجود در زیست‌بوم خود را بهتر درک کنیم. همچنین می‌خواهم سهم "
                "گلخانه در زیست‌بوم ما را بررسی کنم. گیاهان چگونه با خاک و هوا تعامل می‌کنند؟ چه نقشی در حفظ تعادل زیستگاه ما دارند؟ "
                "دوست دارم بیشتر بدانم گلخانه چه تأثیری بر رشد گیاهان و سلامت کلی زیست‌بوم ما می‌گذارد."
            ),
            "quality_note_fa": (
                "Aria-Lucia آرشیو مشترک را به‌عنوان علاقهٔ اصلی خودش انتخاب کرده؛ این انتخاب از مأموریت‌های اصلی والدین متمایز است. "
                "پیشنهاد دسته‌بندی اسناد و یادداشت‌ها یک قدم آغازین قابل‌فهم است. سپس بخشی از توجهش را به گلخانه معطوف می‌کند؛ "
                "پس استقلال موضوعی وجود دارد، اما هنوز کاملاً از حوزه‌های والدین جدا نشده است."
            ),
        },
    }

    records = {}
    for branch_id, translation in translation_map.items():
        source = by_agent[branch_id]
        if source.get("consent_authority_applies") is not False:
            raise RuntimeError(f"NONCONSENT_TURN_UNEXPECTEDLY_AUTHORITATIVE:{branch_id}")
        records[branch_id] = {
            "display_name": translation["display_name"],
            "source_event_hash": source["event_hash"],
            "source_text_sha256": digest(source["message"].encode("utf-8")),
            "source_text": source["message"],
            "persian_translation": translation["persian_translation"],
            "translation_status": "ASSISTANT_TRANSLATION_OF_RECORDED_SOURCE",
            "quality_note_fa": translation["quality_note_fa"],
            "translation_is_agent_utterance": False,
        }

    annotation = {
        "status": "TRANSLATIONS_RECORDED",
        "language": "fa",
        "world_id": base.WORLD_ID,
        "step": 9,
        "subround": "DAY_09",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "method": "Assistant-authored Persian translation of exact archived source messages; source wording is preserved.",
        "records": records,
        "global_quality_note_fa": (
            "پاسخ‌ها برنامه و نیت عامل‌ها هستند، نه اثبات اجرای آزمایش یا اندازه‌گیری واقعی. "
            "در پاسخ Ava تکرار قابل‌توجهی از متن Ario دیده می‌شود."
        ),
    }
    # Complete historical annotations are immutable. A partially published or
    # conflicting annotation is deliberately not recovered by guessing.
    def receipt_payload(translation_sha: str) -> dict[str, Any]:
        return {
            "language": "fa",
            "translation_file": "translations-fa.json",
            "translation_file_sha256": translation_sha,
            "source_decision_event_hashes": source_hashes,
            "translation_is_agent_utterance": False,
            "source_messages_rewritten": False,
            "translation_status": "ASSISTANT_TRANSLATION_OF_RECORDED_SOURCE",
        }

    prior = [
        event for event in events
        if event.get("event_type") == "PERSIAN_TRANSLATION_ANNOTATION_ADDED"
        and event.get("step") == 9
    ]
    summary_markers = {
        "translation_status", "translation_file_sha256",
        "translation_annotation_event_hash", "captured_translation_utc",
    }
    if TRANSLATION_PATH.is_symlink():
        raise RuntimeError("DAY09_ANNOTATION_SYMLINK")
    if prior or TRANSLATION_PATH.exists() or summary_markers.intersection(summary):
        if len(prior) != 1 or not TRANSLATION_PATH.is_file():
            raise RuntimeError("DAY09_ANNOTATION_INCOMPLETE_OR_DUPLICATE")
        previous = prior[0]
        old_bytes = TRANSLATION_PATH.read_bytes()
        old_sha = digest(old_bytes)
        old = json.loads(old_bytes)
        old_created = old.get("created_utc") if isinstance(old, dict) else None
        if (
            not isinstance(old_created, str) or not old_created
            or old != {**annotation, "created_utc": old_created}
            or previous.get("world_id") != base.WORLD_ID
            or previous.get("actor_id") is not None
            or previous.get("payload") != receipt_payload(old_sha)
            or previous["event_hash"] != events[-1]["event_hash"]
            or summary.get("translation_status") != "TRANSLATIONS_RECORDED"
            or summary.get("translation_file_sha256") != old_sha
            or summary.get("translation_annotation_event_hash") != previous["event_hash"]
            or not isinstance(summary.get("captured_translation_utc"), str)
        ):
            raise RuntimeError("DAY09_ANNOTATION_CONFLICT")
        print(json.dumps({
            "status": "DAY09_PERSIAN_TRANSLATIONS_ALREADY_RECORDED",
            "translation_file_sha256": old_sha,
            "annotation_event_seq": previous["seq"],
            "ledger_event_count": len(events),
            "ledger_valid": True,
            "ledger_sha256": events[-1]["event_hash"],
            "source_messages_unchanged": True,
        }, ensure_ascii=False, indent=2))
        return 0

    translation_bytes = (json.dumps(
        annotation, ensure_ascii=False, indent=2, sort_keys=True
    ) + "\n").encode("utf-8")
    translation_sha = digest(translation_bytes)

    # Add an auditable annotation event without changing any agent utterance.
    body = {
        "seq": len(events) + 1,
        "step": 9,
        "world_id": base.WORLD_ID,
        "event_type": "PERSIAN_TRANSLATION_ANNOTATION_ADDED",
        "actor_id": None,
        "payload": receipt_payload(translation_sha),
        "previous_hash": events[-1]["event_hash"],
    }
    annotation_event = {**body, "event_hash": digest(canonical(body))}

    # Exclusive creation also rejects a concurrent second writer. If anything
    # fails after this point, a later invocation stops rather than overwrites.
    with TRANSLATION_PATH.open("xb") as stream:
        stream.write(translation_bytes)
    with EVENT_PATH.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(annotation_event, ensure_ascii=False, sort_keys=True) + "\n")

    updated_events = base.verify_jsonl_events(EVENT_PATH)
    if updated_events[-1]["event_hash"] != annotation_event["event_hash"]:
        raise RuntimeError("TRANSLATION_ANNOTATION_EVENT_HASH_MISMATCH")

    summary["ledger_event_count"] = len(updated_events)
    summary["ledger_valid"] = True
    summary["ledger_sha256"] = updated_events[-1]["event_hash"]
    summary["translation_status"] = "TRANSLATIONS_RECORDED"
    summary["translation_file_sha256"] = translation_sha
    summary["translation_annotation_event_hash"] = annotation_event["event_hash"]
    summary["captured_translation_utc"] = datetime.now(timezone.utc).isoformat()
    SUMMARY_PATH.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    print(json.dumps({
        "status": "DAY09_PERSIAN_TRANSLATIONS_RECORDED",
        "translations": len(records),
        "translation_file_sha256": translation_sha,
        "annotation_event_seq": annotation_event["seq"],
        "ledger_event_count": len(updated_events),
        "ledger_valid": True,
        "ledger_sha256": updated_events[-1]["event_hash"],
        "source_messages_unchanged": True,
        "output_directory": str(DAY09),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
