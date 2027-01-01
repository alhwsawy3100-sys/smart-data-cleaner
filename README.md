# Data Cleaner & Summarizer | محلل ومُنظّف البيانات الذكي

أداة سطر أوامر بلغة Python تنظّف ملفات CSV وExcel وتُنشئ تقريراً ملخصاً.

**English:** A Python CLI tool that cleans CSV/Excel files (Arabic text supported) and generates a Markdown summary report.

## المزايا
- قراءة CSV (UTF-8 مع بديل cp1256) و XLSX
- إزالة المسافات الزائدة والصفوف المكررة
- تحويل الأرقام العربية (٠-٩) إلى أرقام قابلة للحساب
- معالجة القيم الفارغة: الوسيط أو المتوسط أو الحذف
- تقرير Markdown يقارن البيانات قبل التنظيف وبعده

## الهيكلة
```
data_cleaner/
├── main.py            # نقطة التشغيل وواجهة سطر الأوامر
├── cleaner.py         # القراءة والتنظيف والحفظ
├── analyzer.py        # التحليل والتقرير
├── sample_data.csv    # بيانات تجريبية (وهمية)
├── requirements.txt
├── .gitignore
└── README.md
```

## التثبيت (Windows)
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## الاستخدام | Usage
```powershell
python main.py sample_data.csv
python main.py sample_data.csv --strategy mean
python main.py sample_data.csv --strategy drop -o results
python main.py "C:\data\sales.xlsx" --fill-text "N/A"
python main.py --help
```
المخرجات في مجلد `output`: ملف `cleaned_<اسم الملف>` وملف `summary_report.md`.

## حدود الأداة | Limitations
- تقرأ الورقة الأولى فقط من ملف Excel، ولا تحفظ التنسيقات.
- أعمدة المعرّفات تُكتشف من الاسم (`id`، `*_id`، أو يبدأ بـ «رقم»/«معرف»)، لذا فعمود مثل «رقم المبيعات» لن يُعامل كرقم.
- لا تكتشف القيم الشاذة.
## الواجهة الرسومية | Desktop GUI
![واجهة التطبيق](screenshot.png)

```powershell
venv\Scripts\python.exe ui_app.py
```
