"""دوال قراءة البيانات وتنظيفها."""
import logging
import os

import pandas as pd

SUPPORTED_EXTENSIONS = (".csv", ".xlsx")
# الأرقام العربية والفاصلة العشرية العربية -> صيغة يفهمها بايثون
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.", "٬,")


def load_data(path: str) -> pd.DataFrame:
    """قراءة ملف CSV أو Excel (الورقة الأولى) مع التحقق من صحته."""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"الملف غير موجود: {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"صيغة غير مدعومة '{ext}'. المدعوم: CSV و XLSX")
    if os.path.getsize(path) == 0:
        raise ValueError("الملف فارغ.")

    try:
        if ext == ".xlsx":
            df = pd.read_excel(path, dtype=object, engine="openpyxl")
        else:
            df = _read_csv(path)
    except pd.errors.EmptyDataError as exc:
        raise ValueError("الملف لا يحتوي على بيانات.") from exc

    if df.empty:
        raise ValueError("الملف لا يحتوي على صفوف بيانات.")
    return df


def _read_csv(path: str) -> pd.DataFrame:
    """قراءة CSV كنصوص (للحفاظ على الأصفار البادئة) مع ترميز عربي."""
    try:
        return pd.read_csv(path, encoding="utf-8-sig", dtype=str)
    except UnicodeDecodeError:
        # ملفات Excel العربية القديمة على Windows تستخدم cp1256 غالباً
        logging.warning("الملف ليس بترميز UTF-8، ستتم قراءته بترميز cp1256.")
        return pd.read_csv(path, encoding="cp1256", dtype=str)


def get_stats(df: pd.DataFrame) -> dict:
    """إحصائيات عامة: الأبعاد والتكرار والقيم الفارغة."""
    return {
        "rows": len(df),
        "columns": df.shape[1],
        # يُحسب التكرار بعد إزالة المسافات حتى يطابق ما سيُحذف فعلاً
        "duplicates": int(strip_text(df).duplicated().sum()),
        "missing": {col: int(n) for col, n in df.isna().sum().items()},
    }


def strip_text(df: pd.DataFrame) -> pd.DataFrame:
    """إزالة المسافات الزائدة، وتحويل النص الفارغ إلى قيمة مفقودة."""
    def clean(value):
        if isinstance(value, str):
            value = value.strip()
            return value if value else None
        return value

    df = df.copy()
    df.columns = [str(col).strip() for col in df.columns]
    for col in df.columns:
        df[col] = df[col].map(clean)
    return df


def is_identifier(name: str) -> bool:
    """أعمدة المعرّفات (رقم الطلب، id ...) لا تُعامل كأرقام حسابية."""
    name = name.lower()
    return name == "id" or name.endswith("_id") or name.startswith(("رقم", "معرف", "معرّف"))


def convert_numeric(df: pd.DataFrame, threshold: float = 0.8) -> tuple:
    """تحويل العمود إلى رقمي إذا كانت أغلب قيمه (80% فأكثر) أرقاماً.

    Returns:
        البيانات بعد التحويل، وقاموس بالقيم غير الرقمية التي أصبحت مفقودة.
    """
    df = df.copy()
    invalid = {}
    for col in df.columns:
        values = df[col].dropna()
        if is_identifier(col) or values.empty:
            continue
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            continue
        text = values.map(lambda v: v.translate(ARABIC_DIGITS) if isinstance(v, str) else v)
        # القيم التي تبدأ بصفر (مثل أرقام الجوال) تبقى نصوصاً
        if text.astype(str).str.match(r"0\d").any():
            continue
        numbers = pd.to_numeric(text, errors="coerce")
        if numbers.notna().mean() >= threshold:
            bad = values[numbers.isna()].astype(str).tolist()
            if bad:
                invalid[col] = bad
            df[col] = numbers.reindex(df.index)
    return df, invalid


def handle_missing(df: pd.DataFrame, strategy: str = "median",
                   fill_text: str = "غير محدد") -> pd.DataFrame:
    """معالجة القيم الفارغة: median أو mean للأرقام، أو drop لحذف الصفوف."""
    if strategy == "drop":
        return df.dropna()

    df = df.copy()
    for col in df.columns:
        if not df[col].isna().any():
            continue
        if pd.api.types.is_numeric_dtype(df[col]):
            value = df[col].median() if strategy == "median" else df[col].mean()
            df[col] = df[col].fillna(round(float(value), 2))
        else:
            df[col] = df[col].astype(object).fillna(fill_text)
    return df


def clean_data(df: pd.DataFrame, strategy: str, fill_text: str) -> tuple:
    """تنفيذ خطوات التنظيف بالترتيب."""
    # تنظيف النصوص أولاً حتى تُكتشف التكرارات المختلفة بالمسافات فقط
    df = strip_text(df)
    df = df.dropna(how="all")
    df, invalid = convert_numeric(df)
    before = len(df)
    df = df.drop_duplicates()
    logging.info("تم حذف %d صف مكرر.", before - len(df))
    df = handle_missing(df, strategy, fill_text)
    # الأعمدة التي كل قيمها صحيحة تُحفظ 2 بدلاً من 2.0
    for col in df.select_dtypes(include="number").columns:
        if (df[col].dropna() % 1 == 0).all():
            df[col] = df[col].astype("Int64")
    return df.reset_index(drop=True), invalid


def save_data(df: pd.DataFrame, source_path: str, output_dir: str) -> str:
    """حفظ البيانات النظيفة بنفس صيغة الملف الأصلي."""
    os.makedirs(output_dir, exist_ok=True)
    name = os.path.basename(source_path)
    out_path = os.path.join(output_dir, f"cleaned_{name}")
    if name.lower().endswith(".xlsx"):
        df.to_excel(out_path, index=False, engine="openpyxl")
    else:
        # utf-8-sig يجعل Excel يعرض العربية بشكل صحيح
        df.to_csv(out_path, index=False, encoding="utf-8-sig")
    return out_path
