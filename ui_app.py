"""واجهة Bento لتطبيق Data Cleaner & Summarizer (المعالجة في pipeline.py)."""
import os
import queue
import sys
import threading
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

import pipeline
from show_report import to_html

APP = Path(__file__).resolve().parent
# كل لون: (الوضع الفاتح، الوضع الداكن)
BG, CARD, SOFT = ("#EEF2F7", "#12161F"), ("#FFFFFF", "#1B212E"), ("#F5F7FB", "#232B3B")
BORDER, TEXT, MUTED = ("#E2E8F0", "#2A3346"), ("#1E293B", "#E6EAF2"), ("#64748B", "#94A0B8")
ACCENT, HOVER = ("#0F766E", "#2F9E8F"), ("#115E59", "#277F74")
OK, ERR = ("#15803D", "#6CC79B"), ("#B91C1C", "#E08A8A")
MISSING = {"الوسيط": "median", "المتوسط": "mean", "الصفر": "zero",
           "«غير محدد» للنصوص فقط": "keep", "حذف الصفوف الفارغة": "drop"}
OUTPUTS = {"كلاهما": "both", "الملف": "data", "التقرير": "report"}
FORMATS = {"مثل الأصل": None, "CSV": ".csv", "Excel": ".xlsx"}


def font(size=13, bold=False):
    return ctk.CTkFont("Segoe UI", size, "bold" if bold else "normal")


def label(parent, text="", size=13, color=TEXT, bold=False, anchor="e"):
    return ctk.CTkLabel(parent, text=text, font=font(size, bold), text_color=color,
                        anchor=anchor, justify="right")


def button(parent, text, command, primary=False, **kw):
    kw.setdefault("height", 36)
    return ctk.CTkButton(parent, text=text, command=command, font=font(13, True),
                         corner_radius=10, fg_color=ACCENT if primary else SOFT,
                         hover_color=HOVER if primary else BORDER,
                         text_color="#FFFFFF" if primary else TEXT, **kw)


def box(parent, **kw):
    return ctk.CTkFrame(parent, fg_color=CARD, border_color=BORDER,
                        border_width=1, corner_radius=16, **kw)


def card(parent, title):
    frame = box(parent)
    frame.pack(fill="x", pady=(0, 8), padx=2)
    label(frame, title, 15, bold=True).pack(fill="x", padx=16, pady=(8, 2))
    return frame


def segmented(parent, values, variable):
    ctk.CTkSegmentedButton(parent, values=list(values)[::-1], variable=variable, font=font(12),
                           fg_color=SOFT, unselected_color=SOFT, selected_color=ACCENT,
                           selected_hover_color=HOVER, text_color=("#0F172A", "#FFFFFF"),
                           unselected_hover_color=BORDER).pack(fill="x", padx=16, pady=(0, 6))


class App(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=BG)
        self.title("Data Cleaner & Summarizer")
        self.geometry("1120x650")
        self.minsize(980, 600)
        if os.name == "nt" and (APP / "app.ico").exists():
            self.after(300, lambda: self.iconbitmap(APP / "app.ico"))
        if os.name == "nt":
            self.after(100, lambda: self.state("zoomed"))  # تكبير النافذة حتى تظهر كل البطاقات
        self.path = self.raw = None
        self.files, self.busy, self.messages = {}, False, queue.Queue()
        self.duplicates, self.strip, self.dark = (ctk.BooleanVar(value=True) for _ in range(3))
        self.missing, self.output, self.format = (ctk.StringVar() for _ in range(3))
        self.folder = ctk.StringVar()

        self._header()
        self._footer()
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16)
        self._settings(body)
        self._results(body)
        self.reset()
        self.apply_theme()
        self.after(100, self._poll)

    # ---------- بناء الواجهة ----------
    def _header(self):
        head = box(self)
        head.pack(fill="x", padx=18, pady=(14, 10))
        titles = ctk.CTkFrame(head, fg_color="transparent")
        titles.pack(side="right", padx=18, pady=8)
        label(titles, "منظف وملخص البيانات", 22, bold=True).pack(fill="x")
        label(titles, "نظّف بياناتك ولخّصها في خطوات بسيطة", 12, MUTED).pack(fill="x")
        ctk.CTkSwitch(head, text="الوضع الداكن", variable=self.dark, command=self.apply_theme,
                      font=font(), text_color=TEXT, progress_color=ACCENT).pack(side="left", padx=18)
        self.reset_button = button(head, "إعادة ضبط", self.reset, width=110)
        self.reset_button.pack(side="left")

    def _footer(self):
        foot = box(self)
        foot.pack(side="bottom", fill="x", padx=18, pady=12)
        self.start_button = button(foot, "▶  بدء المعالجة", self.process, True, width=220, height=46)
        self.start_button.pack(side="right", padx=14, pady=10)
        side = ctk.CTkFrame(foot, fg_color="transparent")
        side.pack(side="right", fill="x", expand=True, padx=14)
        self.status = label(side)
        self.status.pack(fill="x")
        self.progress = ctk.CTkProgressBar(side, progress_color=ACCENT, fg_color=SOFT, height=10)
        self.progress.pack(fill="x", pady=4)

    def _settings(self, body):
        column = ctk.CTkScrollableFrame(body, width=340, fg_color="transparent")
        column.pack(side="right", fill="y", padx=(10, 0))

        frame = card(column, "الملف")
        self.choose_button = button(frame, "اختر ملف البيانات", self.choose, True)
        self.choose_button.pack(fill="x", padx=16)
        self.info = label(frame, color=MUTED)
        self.info.configure(wraplength=290)
        self.info.pack(fill="x", padx=16, pady=(2, 6))

        frame = card(column, "التنظيف")
        for text, variable in (("إزالة الصفوف المكررة", self.duplicates),
                               ("تنظيف المسافات الزائدة", self.strip)):
            ctk.CTkSwitch(frame, text=text, variable=variable, font=font(), text_color=TEXT,
                          progress_color=ACCENT).pack(anchor="e", padx=16, pady=2)
        label(frame, "القيم الفارغة", 12, MUTED).pack(fill="x", padx=16, pady=(6, 2))
        ctk.CTkOptionMenu(frame, values=list(MISSING), variable=self.missing, font=font(),
                          dropdown_font=font(), anchor="e", corner_radius=10, fg_color=SOFT,
                          text_color=TEXT, button_color=ACCENT,
                          button_hover_color=HOVER).pack(fill="x", padx=16, pady=(0, 10))

        frame = card(column, "التصدير")
        segmented(frame, OUTPUTS, self.output)
        segmented(frame, FORMATS, self.format)
        path = label(frame, size=11, color=MUTED)
        path.configure(textvariable=self.folder, wraplength=290)
        path.pack(fill="x", padx=16)
        row = ctk.CTkFrame(frame, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(4, 8))
        button(row, "فتح المجلد", self.open_folder, width=130).pack(side="right")
        button(row, "تغيير", self.choose_folder, width=90).pack(side="left")

    def _results(self, body):
        area = ctk.CTkFrame(body, fg_color="transparent")
        area.pack(side="left", fill="both", expand=True)
        row = ctk.CTkFrame(area, fg_color="transparent")
        row.pack(fill="x")
        self.kpis = {}
        for i, name in enumerate(("القيم الفارغة", "المكرر المحذوف", "الأعمدة", "الصفوف")):
            row.columnconfigure(i, weight=1, uniform="kpi")
            tile = box(row)
            tile.grid(row=0, column=i, padx=4, sticky="nsew")
            label(tile, name, 12, MUTED, anchor="center").pack(fill="x", padx=8, pady=(8, 0))
            self.kpis[name] = label(tile, "—", 26, ACCENT, True, "center")
            self.kpis[name].pack(fill="x", padx=8, pady=(0, 8))

        panel = box(area)
        panel.pack(fill="both", expand=True, pady=(10, 0), padx=4)
        self.tabs = ctk.CTkTabview(panel, fg_color=CARD, segmented_button_selected_color=ACCENT,
                                   segmented_button_selected_hover_color=HOVER)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=(2, 4))
        preview, report = self.tabs.add("معاينة البيانات"), self.tabs.add("التقرير")
        scroll = ctk.CTkScrollbar(preview, orientation="horizontal")
        scroll.pack(side="bottom", fill="x")
        self.table = ttk.Treeview(preview, show="headings", xscrollcommand=scroll.set)
        scroll.configure(command=self.table.xview)
        self.table.pack(fill="both", expand=True)
        self.summary = ctk.CTkTextbox(report, font=font(), fg_color=SOFT, text_color=TEXT,
                                      corner_radius=10, wrap="word")
        self.summary.tag_config("rtl", justify="right")
        self.summary.pack(fill="both", expand=True)
        actions = ctk.CTkFrame(panel, fg_color="transparent")
        actions.pack(fill="x", padx=14, pady=(0, 12))
        self.data_button = button(actions, "فتح الملف النظيف", lambda: self.open_file("data"))
        self.report_button = button(actions, "فتح التقرير", lambda: self.open_file("report"))
        self.data_button.pack(side="right")
        self.report_button.pack(side="right", padx=8)

    # ---------- الأحداث ----------
    def apply_theme(self):
        dark = self.dark.get()
        ctk.set_appearance_mode("dark" if dark else "light")
        i = 1 if dark else 0
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", background=CARD[i], fieldbackground=CARD[i], foreground=TEXT[i],
                        rowheight=28, borderwidth=0, bordercolor=CARD[i], lightcolor=CARD[i], darkcolor=CARD[i], font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=SOFT[i], foreground=TEXT[i],
                        relief="flat", font=("Segoe UI", 10, "bold"))
        style.map("Treeview.Heading", background=[("active", BORDER[i])])

    def reset(self):
        self.duplicates.set(True)
        self.strip.set(True)
        self.missing.set("الوسيط")
        self.output.set("كلاهما")
        self.format.set("مثل الأصل")
        self.folder.set(str(APP / "output"))
        self.progress.set(0)
        self.set_status("جاهز. الإعدادات افتراضية", MUTED)
        self._buttons()

    def set_status(self, text, color):
        self.status.configure(text=text, text_color=color)

    def choose_folder(self):
        folder = filedialog.askdirectory(initialdir=self.folder.get())
        if folder:
            self.folder.set(folder)

    def choose(self):
        path = filedialog.askopenfilename(filetypes=[("CSV و Excel", "*.csv *.xlsx")])
        if path:
            self.load(path)

    def load(self, path):
        self.path, self.raw, self.files = None, None, {}
        self.table.delete(*self.table.get_children())
        self.summary.delete("1.0", "end")
        self.info.configure(text="")
        for value in self.kpis.values():
            value.configure(text="—")
        self.run(lambda report: ("loaded", path, pipeline.read_file(path)), "جاري القراءة...")

    def process(self):
        if self.raw is None:
            messagebox.showinfo("تنبيه", "اختر ملفاً أولاً.")
            return
        method = MISSING[self.missing.get()]
        options = {"duplicates": self.duplicates.get(), "strip": self.strip.get(),
                   "spaces": False, "lower": False, "drop_missing": method == "drop",
                   "number_fill": "keep" if method == "drop" else method,
                   "text_fill": "غير محدد", "columns": list(self.raw.columns),
                   "output": OUTPUTS[self.output.get()], "format": FORMATS[self.format.get()],
                   "folder": self.folder.get()}
        raw, path = self.raw, self.path

        def task(report):
            result = pipeline.clean(raw, options, report)
            report(0.65, "جاري التحليل...")
            text = pipeline.summary_text(result)
            report(0.85, "جاري الحفظ...")
            return ("done", result, text, pipeline.export(result, path, options))

        self.files = {}
        self.run(task, "جاري التنظيف...")

    def run(self, task, message):
        """تشغيل العملية في خيط منفصل حتى لا تتجمد الواجهة."""
        self.busy = True
        self._buttons()
        self.progress.set(0.1)
        self.set_status(message, MUTED)

        def worker():
            try:
                self.messages.put(task(lambda v, t: self.messages.put(("progress", v, t))))
            except PermissionError:
                self.messages.put(("error", "أغلق الملف في Excel ثم أعد المحاولة."))
            except Exception as exc:
                self.messages.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _poll(self):
        while not self.messages.empty():
            kind, *data = self.messages.get()
            if kind == "progress":
                self.progress.set(data[0])
                self.set_status(data[1], MUTED)
                continue
            self.busy = False
            if kind == "error":
                self.progress.set(0)
                self.set_status(f"✖ {data[0]}", ERR)
                messagebox.showerror("خطأ", data[0])
            elif kind == "loaded":
                self._show_file(*data)
            else:
                self._show_result(*data)
            self._buttons()
        self.after(100, self._poll)

    def _buttons(self):
        state = "disabled" if self.busy else "normal"
        for item in (self.start_button, self.choose_button, self.reset_button):
            item.configure(state=state)
        self.data_button.configure(state="normal" if "data" in self.files else "disabled")
        self.report_button.configure(state="normal" if "report" in self.files else "disabled")

    def _fill_table(self, df):
        order = list(df.columns)[::-1]  # العمود الأول في اليمين
        self.table.delete(*self.table.get_children())
        self.table.configure(columns=[str(i) for i in range(len(order))])
        for i, name in enumerate(order):
            self.table.heading(str(i), text=name)
            self.table.column(str(i), width=110, anchor="e")
        shown = df[order].head(50).astype(object)
        for row in shown.where(shown.notna(), "—").itertuples(index=False):
            self.table.insert("", "end", values=[str(v) for v in row])

    def _show_file(self, path, df):
        self.path, self.raw = path, df
        self.info.configure(text=f"{Path(path).name}")
        self.kpis["الصفوف"].configure(text=f"{len(df):,}")
        self.kpis["الأعمدة"].configure(text=str(df.shape[1]))
        self.kpis["القيم الفارغة"].configure(text=str(int(df.isna().sum().sum())))
        self._fill_table(df)
        self.tabs.set("معاينة البيانات")
        self.progress.set(0.2)
        self.set_status("تمت القراءة. اضبط الخيارات ثم ابدأ المعالجة", OK)

    def _show_result(self, result, text, files):
        self.files = files
        df, after = result["df"], result["after"]
        self.kpis["الصفوف"].configure(text=f"{len(df):,}")
        self.kpis["المكرر المحذوف"].configure(text=str(result["removed"]))
        self.kpis["القيم الفارغة"].configure(text=str(sum(after["missing"].values())))
        self._fill_table(df)
        self.summary.delete("1.0", "end")
        self.summary.insert("1.0", text, "rtl")
        self.tabs.set("التقرير")
        self.progress.set(1)
        self.set_status("✔ تمت المعالجة والحفظ بنجاح", OK)

    def open_folder(self):
        os.makedirs(self.folder.get(), exist_ok=True)
        self._start(os.path.abspath(self.folder.get()))

    def open_file(self, kind):
        if kind == "data":
            self._start(os.path.abspath(self.files["data"]))
            return
        source = Path(self.files["report"]).resolve()
        page = source.with_suffix(".html")
        page.write_text(to_html(source.read_text(encoding="utf-8")), encoding="utf-8")
        webbrowser.open(page.as_uri())

    def _start(self, target):
        try:
            os.startfile(target)
        except OSError as exc:
            messagebox.showerror("خطأ", str(exc))


def main():
    if os.name == "nt":
        import ctypes  # حتى تظهر أيقونة التطبيق في شريط المهام
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("data.cleaner")
    app = App()
    if len(sys.argv) > 1:
        app.after(300, app.load, sys.argv[1])
    app.mainloop()


if __name__ == "__main__":
    main()
