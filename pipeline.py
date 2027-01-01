"""منطق المعالجة الذي تستخدمه الواجهة، مبني على cleaner.py و analyzer.py."""
import os
import re
from pathlib import Path

import pandas as pd

from analyzer import generate_report, summarize_categorical, summarize_numeric
from cleaner import convert_numeric, get_stats, load_data, save_data, strip_text


def read_file(path: str) -> pd.DataFrame:
    """قراءة الملف وتوحيد أسماء الأعمدة."""
    df = load_data(path)
    names = [str(c).strip() for c in df.columns]
    if len(set(names)) != len(names):
        raise ValueError("توجد أعمدة بالاسم نفسه. غيّر أسماءها ثم أعد المحاولة.")
    df.columns = names
    return df


def clean(raw: pd.DataFrame, options: dict, progress=lambda *a: None) -> dict:
    """تنظيف البيانات حسب خيارات المستخدم، على الأعمدة المحددة فقط."""
    cols = options["columns"]
    if not cols:
        raise ValueError("اختر عموداً واحداً على الأقل من قسم التنظيف.")
    progress(0.35, "جاري التنظيف...")
    before = get_stats(raw)
    df = raw.copy()

    if options["strip"]:
        part = strip_text(df[cols])
        for col in cols:
            df[col] = part[col]
    for col in cols:
        if options["spaces"]:
            df[col] = df[col].map(lambda v: re.sub(r"\s+", " ", v) if isinstance(v, str) else v)
        if options["lower"]:
            df[col] = df[col].map(lambda v: v.lower() if isinstance(v, str) else v)

    df = df.dropna(how="all")
    part, invalid = convert_numeric(df[cols])
    for col in cols:
        df[col] = part[col]

    removed = 0
    if options["duplicates"]:
        count = len(df)
        df = df.drop_duplicates()
        removed = count - len(df)
    else:
        before["duplicates"] = int(raw.duplicated().sum())

    if options["drop_missing"]:
        df = df.dropna(subset=cols)
    else:
        _fill(df, cols, options["number_fill"], options["text_fill"])

    after = get_stats(df)
    after["duplicates"] = int(df.duplicated().sum())
    return {"df": df.reset_index(drop=True), "before": before, "after": after,
            "invalid": invalid, "removed": removed}


def _fill(df: pd.DataFrame, cols: list, number_fill: str, text_fill) -> None:
    """تعويض القيم الفارغة وترتيب الأعداد الصحيحة."""
    for col in cols:
        numeric = pd.api.types.is_numeric_dtype(df[col])
        if df[col].isna().any():
            if numeric and number_fill != "keep" and df[col].notna().any():
                value = {"median": df[col].median, "mean": df[col].mean,
                         "zero": lambda: 0}[number_fill]()
                value = round(float(value), 2)
                if not value.is_integer():
                    df[col] = df[col].astype(float)
                df[col] = df[col].fillna(int(value) if value.is_integer() else value)
            elif not numeric and text_fill is not None:
                df[col] = df[col].astype(object).fillna(text_fill)
        if numeric and (df[col].dropna() % 1 == 0).all():
            df[col] = df[col].astype("Int64")


def export(result: dict, source: str, options: dict) -> dict:
    """حفظ الملف النظيف و/أو التقرير حسب الاختيار."""
    folder, files = options["folder"], {}
    if options["output"] in ("both", "data"):
        ext = options["format"] or Path(source).suffix.lower()
        target = str(Path(source).with_suffix(ext))
        out = os.path.join(folder, "cleaned_" + os.path.basename(target))
        if os.path.abspath(out) == os.path.abspath(source):
            raise ValueError("ملف الناتج سيستبدل الملف الأصلي. اختر مجلداً آخر.")
        files["data"] = save_data(result["df"], target, folder)
    if options["output"] in ("both", "report"):
        note = "drop" if options["drop_missing"] else options["number_fill"]
        files["report"] = generate_report(
            result["before"], result["after"], result["df"], result["invalid"],
            note, folder)
    return files


def summary_text(result: dict) -> str:
    """ملخص نصي يظهر داخل التطبيق."""
    before, after = result["before"], result["after"]
    lines = [f"الصفوف: {before['rows']}  ←  {after['rows']}",
             f"الصفوف المكررة المحذوفة: {result['removed']}",
             f"القيم الفارغة: {sum(before['missing'].values())}  ←  {sum(after['missing'].values())}"]
    for col, values in result["invalid"].items():
        lines.append(f"قيم غير رقمية في «{col}»: {'، '.join(values[:5])}")
    numeric = summarize_numeric(result["df"])
    if not numeric.empty:
        lines += ["", "── الأعمدة الرقمية ──"]
        for name, row in numeric.iterrows():
            lines.append(f"{name}:  " + " | ".join(f"{k} {v:,.2f}" for k, v in row.items()))
    categories = summarize_categorical(result["df"])
    if categories:
        lines += ["", "── الأكثر تكراراً ──"]
        for name, counts in categories.items():
            lines.append(f"{name}:  " + "، ".join(f"{k} ({v})" for k, v in counts.items()))
    return "\n".join(lines)
