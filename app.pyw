"""مشغّل الأيقونة: يفتح الواجهة دون نافذة سوداء ويعرض أي خطأ."""
try:
    import ui_app
    ui_app.main()
except Exception as exc:
    from tkinter import messagebox
    messagebox.showerror("تعذر تشغيل التطبيق", str(exc))
