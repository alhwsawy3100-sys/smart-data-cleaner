# Data Cleaner & Summarizer | محلل ومُنظّف البيانات الذكي

أداة بلغة Python تنظّف ملفات CSV وExcel وتُنشئ تقريراً ملخصاً، مع دعم البيانات العربية. تعمل من **سطر الأوامر** أو من **واجهة رسومية**.

**English:** A Python tool that cleans CSV/Excel files (Arabic text supported) and generates a Markdown summary report. It offers both a command-line interface and a desktop GUI.

![واجهة التطبيق](screenshot.png)

## المزايا | Features
- قراءة CSV (UTF-8 مع بديل cp1256) و XLSX
- إزالة المسافات الزائدة والصفوف المكررة
- تحويل الأرقام العربية (٠-٩) إلى أرقام قابلة للحساب
- معالجة القيم الفارغة: الوسيط أو المتوسط أو الحذف
- تقرير Markdown يقارن البيانات قبل التنظيف وبعده

## الهيكلة | Project Structure
```
smart-data-cleaner/
├── main.py            # تشغيل الأداة من سطر الأوامر
├── ui_app.py          # الواجهة الرسومية (customtkinter)
├── app.pyw            # يشغّل الواجهة دون نافذة سوداء
├── pipeline.py        # يربط خيارات الواجهة بدوال التنظيف والتحليل
├── cleaner.py         # القراءة والتنظيف والحفظ
├── analyzer.py        # التحليل وإنشاء التقرير
├── show_report.py     # عرض التقرير كصفحة HTML عربية
├── sample_data.csv    # بيانات تجريبية (وهمية)
├── screenshot.png     # صورة الواجهة
├── app.ico            # أيقونة التطبيق
├── requirements.txt   # المكتبات المطلوبة
├── .gitignore
└── README.md
```

## التثبيت على Windows | Installation
يتطلب وجود Python. بعد تنزيل المشروع (**Code ← Download ZIP**) وفك ضغطه، أو نسخه بـ Git:

```powershell
git clone https://github.com/alhwsawy3100-sys/smart-data-cleaner.git
cd smart-data-cleaner
```

أنشئ البيئة الافتراضية وفعّلها وثبّت المتطلبات:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

إذا منع PowerShell التفعيل، فتجاوزه وثبّت مباشرة:

```powershell
venv\Scripts\python.exe -m pip install -r requirements.txt
```

وفي هذه الحالة استخدم `venv\Scripts\python.exe` بدلاً من `python` في الأوامر التالية.

## الاستخدام | Usage

### سطر الأوامر | CLI
```powershell
python main.py sample_data.csv
python main.py sample_data.csv --strategy mean
python main.py sample_data.csv --strategy drop -o results
python main.py "C:\data\sales.xlsx" --fill-text "N/A"
python main.py --help
```

لعرض التقرير منسقاً في المتصفح:

```powershell
python show_report.py output\summary_report.md
```

### الواجهة الرسومية | GUI
```powershell
python ui_app.py
```

أو دون نافذة سوداء:

```powershell
venv\Scripts\pythonw.exe app.pyw
```

1. اختر ملف البيانات.
2. حدّد خيارات التنظيف: إزالة المكرر، تنظيف المسافات، ومعالجة القيم الفارغة (الوسيط، المتوسط، الصفر، «غير محدد» للنصوص فقط، أو حذف الصفوف).
3. اختر المخرجات (الملف النظيف، التقرير، أو كلاهما) وصيغة الملف ومجلد الحفظ.
4. اضغط **بدء المعالجة**.

تتوفر في الواجهة معاينة للبيانات، وبطاقات إحصائية، ووضع داكن وفاتح.

### المخرجات | Output
تُحفظ افتراضياً في مجلد `output/`:
- `cleaned_<اسم الملف>` : البيانات بعد التنظيف.
- `summary_report.md` : التقرير الملخص.

## مثال للمخرجات | Sample Output
نتيجة `python main.py sample_data.csv` بالإعدادات الافتراضية (الوسيط).

**أمثلة من البيانات:**

| رقم الطلب | الحالة قبل التنظيف | بعد التنظيف |
|---|---|---|
| 1002 | المدينة `"جدة  "` بمسافات زائدة | `جدة` |
| 1007 | الكمية `٤` والسعر `٢٦٠` | `4` و `260` |
| 1008 | السعر `غير معروف` | `580` (الوسيط) |

**مقتطف من `summary_report.md`:**

| المقياس | قبل | بعد |
|---|---|---|
| عدد الصفوف | 12 | 10 |
| عدد الأعمدة | 7 | 7 |
| الصفوف المكررة | 2 | 0 |
| القيم الفارغة | 5 | 0 |

| العمود | الإجمالي | المتوسط | أعلى قيمة | أقل قيمة |
|---|---|---|---|---|
| الكمية | 22 | 2.20 | 5 | 1 |
| السعر | 13,330 | 1,333 | 3,600 | 80 |

> الإحصائيات تشمل القيم المعوَّضة.

## حدود الأداة | Limitations
- تقرأ الورقة الأولى فقط من ملف Excel، ولا تحفظ التنسيقات.
- أعمدة المعرّفات تُكتشف من الاسم (`id`، `*_id`، أو يبدأ بـ «رقم»/«معرف»)، لذا فعمود مثل «رقم المبيعات» لن يُعامل كرقم.
- لا تكتشف القيم الشاذة.

## التطوير المستقبلي | Roadmap
- دعم أوراق Excel المتعددة.
- اكتشاف القيم الشاذة.
- إضافة رسوم بيانية إلى التقرير.
- إضافة اختبارات آلية بمكتبة `pytest`.
