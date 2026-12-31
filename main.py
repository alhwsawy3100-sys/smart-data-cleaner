"""Data Cleaner & Summarizer - محلل ومنظّف البيانات الذكي."""
import argparse
import logging
import sys

from analyzer import generate_report
from cleaner import clean_data, get_stats, load_data, save_data


def parse_args() -> argparse.Namespace:
    """قراءة خيارات سطر الأوامر."""
    parser = argparse.ArgumentParser(
        description="تنظيف وتلخيص ملفات CSV و Excel")
    parser.add_argument("file", help="مسار ملف البيانات")
    parser.add_argument("-s", "--strategy", choices=["median", "mean", "drop"],
                        default="median", help="معالجة القيم الفارغة (الافتراضي: median)")
    parser.add_argument("--fill-text", default="غير محدد",
                        help="القيمة البديلة للنصوص الفارغة")
    parser.add_argument("-o", "--output-dir", default="output",
                        help="مجلد المخرجات (الافتراضي: output)")
    return parser.parse_args()


def log_stats(title: str, stats: dict) -> None:
    """طباعة الإحصائيات العامة."""
    logging.info("--- %s ---", title)
    logging.info("الصفوف: %d | الأعمدة: %d | المكررة: %d",
                 stats["rows"], stats["columns"], stats["duplicates"])
    for col, count in stats["missing"].items():
        logging.info("  قيم فارغة في '%s': %d", col, count)


def main() -> int:
    """نقطة تشغيل البرنامج. تُرجع 0 عند النجاح و1 عند الخطأ."""
    # حتى لا تفشل طباعة العربية في طرفية Windows
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = parse_args()

    try:
        raw = load_data(args.file)
        before = get_stats(raw)
        log_stats("قبل التنظيف", before)

        cleaned, invalid = clean_data(raw, args.strategy, args.fill_text)
        after = get_stats(cleaned)
        log_stats("بعد التنظيف", after)

        data_path = save_data(cleaned, args.file, args.output_dir)
        report_path = generate_report(before, after, cleaned, invalid,
                                      args.strategy, args.output_dir)
    except (FileNotFoundError, ValueError) as exc:
        logging.error("%s", exc)
        return 1
    except PermissionError:
        logging.error("لا توجد صلاحية. أغلق الملف إن كان مفتوحاً في Excel.")
        return 1
    except Exception:
        logging.exception("حدث خطأ غير متوقع")
        return 1

    logging.info("الملف النظيف: %s", data_path)
    logging.info("التقرير: %s", report_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
