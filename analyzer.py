"""دوال التحليل الإحصائي وإنشاء التقرير."""
import os

import pandas as pd

from cleaner import is_identifier


def summarize_numeric(df: pd.DataFrame) -> pd.DataFrame:
    """الإجمالي والمتوسط والأعلى والأقل لكل عمود رقمي."""
    columns = [c for c in df.select_dtypes(include="number").columns
               if not is_identifier(c)]
    if not columns or df.empty:
        return pd.DataFrame()
    summary = df[columns].agg(["sum", "mean", "max", "min"]).T
    summary.columns = ["الإجمالي", "المتوسط", "أعلى قيمة", "أقل قيمة"]
    return summary.round(2)


def summarize_categorical(df: pd.DataFrame, top: int = 5) -> dict:
    """القيم الأكثر تكراراً في كل عمود نصي."""
    result = {}
    for col in df.select_dtypes(exclude="number").columns:
        counts = df[col].value_counts()
        # نتجاهل المعرّفات والأعمدة التي لا تتكرر فيها أي قيمة
        if is_identifier(col) or counts.empty or counts.iloc[0] == 1:
            continue
        result[col] = counts.head(top)
    return result


def _table(headers: list, rows: list) -> list:
    """بناء جدول Markdown."""
    def cell(value):
        if isinstance(value, float):
            value = f"{value:,.2f}"
        return str(value).replace("|", "\\|").replace("\n", " ")

    lines = ["| " + " | ".join(map(cell, headers)) + " |",
             "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(map(cell, row)) + " |" for row in rows]
    return lines + [""]


def generate_report(before: dict, after: dict, df: pd.DataFrame, invalid: dict,
                    strategy: str, output_dir: str) -> str:
    """إنشاء ملف summary_report.md وإرجاع مساره."""
    lines = ["# تقرير تنظيف وتحليل البيانات", "", "## قبل التنظيف وبعده", ""]
    lines += _table(["المقياس", "قبل", "بعد"], [
        ["عدد الصفوف", before["rows"], after["rows"]],
        ["عدد الأعمدة", before["columns"], after["columns"]],
        ["الصفوف المكررة", before["duplicates"], after["duplicates"]],
        ["القيم الفارغة", sum(before["missing"].values()),
         sum(after["missing"].values())],
    ])
    lines += [f"طريقة معالجة القيم الفارغة: `{strategy}`", "",
              "## القيم الفارغة في كل عمود (قبل التنظيف)", ""]
    lines += _table(["العمود", "العدد"], list(before["missing"].items()))

    if invalid:
        lines += ["## قيم غير رقمية عوملت كقيم مفقودة", ""]
        lines += _table(["العمود", "القيم"],
                        [[c, "، ".join(v)] for c, v in invalid.items()])

    lines += ["## ملخص الأعمدة الرقمية", ""]
    numeric = summarize_numeric(df)
    if numeric.empty:
        lines += ["لا توجد أعمدة رقمية.", ""]
    else:
        lines += _table(["العمود", *numeric.columns],
                        [[i, *row] for i, row in zip(numeric.index, numeric.values.tolist())])
        if strategy != "drop":
            lines += ["> ملاحظة: الإحصائيات تشمل القيم المعوَّضة.", ""]

    lines += ["## القيم الأكثر تكراراً", ""]
    categorical = summarize_categorical(df)
    if not categorical:
        lines += ["لا توجد قيم متكررة.", ""]
    for col, counts in categorical.items():
        lines += [f"### {col}", ""]
        lines += _table(["القيمة", "التكرار"], list(counts.items()))

    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "summary_report.md")
    with open(path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))
    return path
