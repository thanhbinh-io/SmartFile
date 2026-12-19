"""Tk chỉ chạy trên luồng chính. Mỗi lần tìm mở kết nối SQLite riêng."""
from datetime import datetime
from queue import Queue, Empty
from threading import Thread, Lock
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from . import library, management as mg

NAV, SELECT, ACCENT = "#112939", "#234355", "#096e62"
INK, MUTED, BG = "#172f40", "#536b7b", "#f1f5f7"
WHITE, MINT = "#ffffff", "#74e1c0"
FONT = "Segoe UI"


def label(parent, text="", size=10, color=INK, bold=False, **opts):
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color, anchor="w",
                    font=(FONT, size, "bold" if bold else "normal"), **opts)


def button(parent, text, action, bg=ACCENT, fg=WHITE):
    return tk.Button(parent, text=text, command=action, bg=bg, fg=fg, bd=0,
                     relief="flat", cursor="hand2", padx=14, pady=8, highlightthickness=0,
                     font=(FONT, 10, "bold"), activebackground="#12564f", activeforeground=WHITE)


def worker(requests, results, lock):
    while True:
        job = requests.get()
        while not requests.empty():
            job = requests.get()
        if job is None:
            return
        seq, args = job
        try:
            with lock:
                page = mg.search(*args)
        except Exception as exc:
            results.put((seq, None, str(exc) or type(exc).__name__))
        else:
            results.put((seq, page, ""))


class App:
    def __init__(self, win):
        self.win = win
        win.title("SmartFile  ·  Thư viện tài liệu")
        win.geometry("1120x680")
        win.minsize(880, 540)
        win.configure(bg=BG)
        self.seq, self.timer = 0, None
        self.hits = {}
        self.requests, self.results = Queue(), Queue()
        self.query = tk.StringVar(win)
        self.order = tk.StringVar(win, "Liên quan")
        self.kind = next(iter(library.TYPES))
        self.nav = {}
        self.filters = {}
        self.mode = tk.StringVar(win, mg.MODES[0])
        self.root = None
        self.busy = False
        self.jobs = Queue()
        self.lock = Lock()
        style = ttk.Style(win)
        style.theme_use("clam")
        style.configure("Horizontal.TProgressbar", thickness=4, background=ACCENT,
                        troughcolor=BG, bordercolor=BG, lightcolor=ACCENT, darkcolor=ACCENT)
        style.configure("TCombobox", arrowsize=13, padding=5, bordercolor="#dae6eb")
        style.map("TCombobox", fieldbackground=[("readonly", WHITE)],
                  foreground=[("readonly", INK)], selectbackground=[("readonly", WHITE)],
                  selectforeground=[("readonly", ACCENT)])
        style.configure("Treeview", font=(FONT, 10), rowheight=40, borderwidth=0,
                        background=WHITE, foreground=INK, fieldbackground=WHITE)
        style.configure("Treeview.Heading", font=(FONT, 10, "bold"), padding=7,
                        background="#e3ecf1", foreground=INK, relief="flat")
        style.map("Treeview", background=[("selected", "#d1f4e8")],
                  foreground=[("selected", "#075746")])
        side = tk.Frame(win, bg=NAV, padx=16, pady=22)
        side.pack(side="left", fill="y")
        label(side, "SmartFile", 19, WHITE, True).pack(anchor="w", padx=8)
        label(side, "THƯ VIỆN", 9, MINT, True).pack(anchor="w", padx=8, pady=(18, 8))
        for name in library.TYPES:
            b = button(side, name, lambda k=name: self.choose(k), NAV)
            b.configure(width=14, anchor="w", pady=10)
            b.pack(fill="x", pady=2)
            self.nav[name] = b
        button(side, "Cấu trúc lưu trữ", self.organize, ACCENT).pack(fill="x", pady=(12, 0))
        label(side, "CHỈ MỤC", 9, MINT, True).pack(anchor="w", padx=8, pady=(14, 6))
        for name, action in (("Quét lại", self.rescan), ("Cập nhật vector", self.vectors)):
            button(side, name, action, SELECT).pack(fill="x", pady=3)
        label(side, "Dữ liệu cục bộ", 10, MINT).pack(side="bottom", anchor="w", padx=8)
        body = tk.Frame(win, bg=BG, padx=24, pady=19)
        body.pack(fill="both", expand=True)
        head = tk.Frame(body, bg=BG)
        head.pack(fill="x")
        label(head, "Tài liệu của tôi", 19, INK, True).pack(side="left")
        button(head, "Trợ lý AI", self.assistant, NAV, MINT).pack(side="right", padx=(8, 0))
        button(head, "Chọn thư mục", self.pick).pack(side="right")
        button(head, "Tải lại   F5", self.refresh, "#dfe9ed", INK).pack(side="right", padx=8)
        self.path = label(body, color=MUTED)
        self.path.pack(fill="x", pady=(3, 16))
        bar = tk.Frame(body, bg=WHITE, padx=6, pady=5)
        bar.pack(fill="x")
        button(bar, "Tìm kiếm", self.refresh).pack(side="right")
        button(bar, "Xóa lọc", self.reset, WHITE, MUTED).pack(side="right", padx=4)
        modes = ttk.Combobox(bar, values=mg.MODES, textvariable=self.mode, state="readonly",
                             width=11, font=(FONT, 10))
        modes.pack(side="left", padx=4)
        modes.bind("<<ComboboxSelected>>", self.refresh)
        self.entry = tk.Entry(bar, textvariable=self.query, bg=WHITE, fg=INK, bd=0,
                              font=(FONT, 12), insertbackground=INK, highlightthickness=0)
        self.entry.pack(side="left", fill="x", expand=True, padx=8)
        self.entry.bind("<Return>", self.refresh)
        self.entry.focus_set()
        self.progress = ttk.Progressbar(body, mode="indeterminate", length=200)
        self.progress.pack(fill="x", pady=(4, 0))
        self.progress.configure(mode="determinate")
        tools = tk.Frame(body, bg=BG)
        tools.pack(fill="x", pady=12)
        self.sort = ttk.Combobox(tools, values=list(library.SORT), state="readonly",
                                 textvariable=self.order, width=13, font=(FONT, 10))
        self.sort.pack(side="right")
        self.sort.bind("<<ComboboxSelected>>", self.refresh)
        self.filter_btn = button(tools, "Bộ lọc", self.filter_dialog, "#dfe9ed", INK)
        self.filter_btn.pack(side="right", padx=8)
        button(tools, "Tệp trùng", self.duplicates, NAV).pack(side="right", padx=4)
        self.status = label(tools, color=MUTED, bold=True)
        self.status.pack(fill="x")
        info = tk.Frame(body, bg=WHITE, padx=15, pady=12)
        info.pack(side="bottom", fill="x", pady=(12, 0))
        self.open_btn = button(info, "Mở tệp", self.open)
        self.open_btn.pack(side="right")
        self.folder_btn = button(info, "Mở thư mục", lambda: self.open(True), WHITE, ACCENT)
        self.folder_btn.pack(side="right", padx=4)
        self.info_btn = button(info, "Chi tiết và nhãn", self.details, "#dfe9ed", INK)
        self.info_btn.pack(side="right", padx=3)
        self.title = label(info, bold=True)
        self.title.pack(fill="x")
        self.detail = label(info, color=MUTED, justify="left", height=3, wraplength=500)
        self.detail.pack(fill="x")
        self.detail.bind("<Configure>", lambda e: self.detail.configure(wraplength=max(100, e.width-8)))
        frame = tk.Frame(body, bg=WHITE)
        frame.pack(expand=True, fill="both")
        self.tree = ttk.Treeview(frame, columns=("name", "match", "size", "date"),
                                 show="headings", selectmode="browse", height=4)
        for key, text, width in (("name", "Tên tệp", 230), ("match", "Khớp theo", 112),
                                 ("size", "Dung lượng", 116), ("date", "Ngày sửa", 123)):
            self.tree.heading(key, text=text, anchor="w")
            self.tree.column(key, width=width, minwidth=90, stretch=key=="name")
        scroll = ttk.Scrollbar(frame, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.select)
        self.tree.bind("<Return>", lambda e: self.open())
        self.tree.bind("<Double-1>", lambda e: self.open() if self.tree.identify_row(e.y) else None)
        win.bind("<Control-f>", self.focus)
        win.bind("<F5>", self.refresh)
        win.bind("<Escape>", self.reset)
        win.protocol("WM_DELETE_WINDOW", self.close)
        Thread(target=worker, args=(self.requests, self.results, self.lock), daemon=True).start()
        self.query.trace_add("write", self.changed)
        self.refresh()
        self.poll()

    def organize(self):
        from .structure import Editor
        if not self.root:
            return messagebox.showinfo("SmartFile", "Chọn thư mục và đợi quét xong trước.", parent=self.win)
        try:
            return Editor(self.win, self.root)
        except Exception as exc:
            messagebox.showerror("Cấu trúc lưu trữ", str(exc), parent=self.win)

    def duplicates(self):
        if self.busy:
            return
        if not self.root:
            messagebox.showinfo("Tệp trùng", "Hãy chọn thư mục và quét trước.", parent=self.win)
            return
        from .duplicates import Review
        return Review(self)

    def assistant(self):
        from .panel import Panel
        if not self.busy:
            return Panel(self)

    def dialog(self, title):
        pop = tk.Toplevel(self.win, bg=WHITE, padx=20, pady=18)
        pop.title(title)
        pop.transient(self.win)
        pop.geometry(f"+{self.win.winfo_rootx()+90}+{self.win.winfo_rooty()+65}")
        pop.grab_set()
        pop.bind("<Escape>", lambda e: pop.destroy())
        label(pop, title, 15, INK, True).pack(anchor="w", pady=(0, 10))
        return pop

    def start(self, title, action, reset=False):
        if self.busy:
            return
        self.busy = True
        self.seq += 1
        self.clear()
        self.modal = self.dialog(title)
        self.modal.unbind("<Escape>")
        self.modal.protocol("WM_DELETE_WINDOW", self.win.bell)
        bar = ttk.Progressbar(self.modal, mode="indeterminate", length=330)
        bar.pack(pady=8)
        bar.start(14)
        self.status.configure(text=title)

        def task():
            try:
                with self.lock:
                    self.jobs.put((action(), "", reset))
            except Exception as exc:
                self.jobs.put(("", str(exc) or type(exc).__name__, reset))

        Thread(target=task, daemon=False).start()

    def pick(self):
        path = filedialog.askdirectory(parent=self.win, title="Chọn thư mục tài liệu", mustexist=True)
        if path and messagebox.askyesno("Quét thư mục",
                f"{path}\n\nLập chỉ mục các thư mục con và chọn phạm vi này cho cả GUI và CLI? "
                "Hãy dừng watch cũ trước khi chuyển.", parent=self.win):
            self.start("Đang lập chỉ mục…", lambda: mg.scan(path), True)

    def rescan(self):
        root = self.root
        if not root:
            return self.pick()
        if messagebox.askyesno("Quét lại", f"Cập nhật chỉ mục cho thư mục này?\n{root}", parent=self.win):
            self.start("Đang quét lại…", lambda: mg.scan(root))

    def vectors(self):
        root = self.root
        if not root:
            return messagebox.showinfo("SmartFile", "Hãy chọn thư mục trước.", parent=self.win)
        self.start("Đang cập nhật vector E5…", lambda: mg.build(root))

    def filter_dialog(self):
        pop = self.dialog("Bộ lọc nâng cao")
        label(pop, "Ngày sửa theo giờ máy · YYYY-MM-DD", color=MUTED).pack(anchor="w")
        entries = {}
        for key, title in mg.FIELDS.items():
            row = tk.Frame(pop, bg=WHITE)
            row.pack(fill="x", pady=5)
            label(row, title, width=18).pack(side="left")
            entry = ttk.Entry(row, width=25, font=(FONT, 10))
            entry.pack(side="right")
            entry.insert(0, self.filters.get(key, ""))
            entries[key] = entry

        def apply(event=None):
            values = {k: e.get().strip() for k, e in entries.items() if e.get().strip()}
            try:
                mg.options(self.kind, values)
            except ValueError as exc:
                return messagebox.showerror("Bộ lọc", str(exc), parent=pop)
            self.filters = values
            pop.destroy()
            self.refresh()

        pop.bind("<Return>", apply)
        button(pop, "Áp dụng", apply).pack(anchor="e", pady=(10, 0))
        entries["tag"].focus_set()

    def details(self):
        hit = self.current()
        if not hit:
            return
        try:
            current, catalog = mg.details(hit)
        except Exception as exc:
            return messagebox.showerror("Chi tiết", str(exc), parent=self.win)
        pop = self.dialog("Chi tiết và nhãn")
        label(pop, str(hit.path), 10, INK, True, wraplength=475, justify="left").pack(anchor="w")
        label(pop, f"Mã {hit.id}   ·   {library.size(hit.size_bytes)}", color=MUTED).pack(anchor="w", pady=6)
        if hit.snippet:
            preview = tk.Text(pop, width=52, height=4, wrap="word", font=(FONT, 10),
                              bg=BG, fg=INK, relief="flat", padx=8, pady=4)
            preview.insert("1.0", hit.snippet)
            preview.configure(state="disabled")
            preview.pack(fill="x", pady=5)
        label(pop, "Nhãn đã gắn", bold=True).pack(anchor="w")
        box = tk.Listbox(pop, height=6, width=50, font=(FONT, 11), exportselection=False)
        box.pack(fill="x", pady=6)
        if current:
            box.insert("end", *current)
        name = ttk.Combobox(pop, values=catalog, font=(FONT, 11))
        name.pack(fill="x", pady=6)
        actions = tk.Frame(pop, bg=WHITE)
        actions.pack(fill="x", pady=6)

        def commit(remove):
            if remove and not box.curselection():
                return messagebox.showinfo("Nhãn", "Chọn nhãn muốn gỡ trong danh sách.", parent=pop)
            value = box.get(box.curselection()[0]) if remove else name.get().strip()
            if not value:
                return messagebox.showinfo("Nhãn", "Nhập hoặc chọn một nhãn.", parent=pop)
            if remove and not messagebox.askyesno("Gỡ nhãn", f"Gỡ “{value}” khỏi {hit.path.name}?", parent=pop):
                return
            try:
                labels = mg.change(hit, value, remove)
            except Exception as exc:
                return messagebox.showerror("Nhãn", str(exc), parent=pop)
            box.delete(0, "end")
            if labels:
                box.insert("end", *labels)
            name.configure(values=sorted(set(catalog).union(labels)))
            name.set("")
            self.refresh()

        button(actions, "Gỡ nhãn", lambda: commit(True), "#fbe9e6", "#93372e").pack(side="left")
        button(actions, "Gắn nhãn", lambda: commit(False)).pack(side="right")
        button(actions, "Xong", pop.destroy, WHITE, ACCENT).pack(side="right")
        name.focus_set()

    def focus(self, event):
        self.entry.focus_set()
        self.entry.select_range(0, "end")
        return "break"

    def choose(self, kind):
        self.kind = kind
        self.refresh()

    def reset(self, event=None):
        self.filters = {}
        self.mode.set(mg.MODES[0])
        self.query.set("")
        self.order.set("Liên quan")
        self.choose(next(iter(library.TYPES)))
        self.entry.focus_set()

    def changed(self, *_):
        self.seq += 1
        if self.timer:
            self.win.after_cancel(self.timer)
        self.timer = None
        self.clear()
        if self.mode.get() == mg.MODES[0] or not self.query.get().strip():
            self.timer = self.win.after(320, self.refresh)
        else:
            self.idle_bar()
            self.status.configure(text="Nhấn Enter để tìm bằng E5")

    def idle_bar(self):
        self.progress.stop()
        self.progress.configure(mode="determinate", value=0)

    def clear(self):
        self.hits.clear()
        self.tree.delete(*self.tree.get_children())
        self.select()
        self.status.configure(text="Đang tìm…")

    def refresh(self, event=None):
        if self.busy:
            return
        if self.timer:
            self.win.after_cancel(self.timer)
            self.timer = None
        self.seq += 1
        self.clear()
        for name, b in self.nav.items():
            b.configure(bg=SELECT if name == self.kind else NAV,
                        fg=MINT if name == self.kind else WHITE)
        self.filter_btn.configure(text=f"Bộ lọc ({len(self.filters)})" if self.filters else "Bộ lọc")
        self.progress.configure(mode="indeterminate")
        self.progress.start(12)
        self.requests.put((self.seq, (self.query.get(), self.kind, self.order.get(),
                                      self.mode.get(), dict(self.filters))))

    def poll(self):
        try:
            while True:
                seq, page, error = self.results.get_nowait()
                if seq == self.seq:
                    self.display(page, error)
        except Empty:
            pass
        if not self.jobs.empty():
            result, error, reset = self.jobs.get()
            self.busy = False
            self.modal.destroy()
            self.idle_bar()
            if error:
                messagebox.showerror("SmartFile", error, parent=self.win)
            else:
                messagebox.showinfo("SmartFile", result, parent=self.win)
            if reset and not error:
                self.reset()
            else:
                self.refresh()
        self.poll_id = self.win.after(70, self.poll)

    def display(self, page, error):
        self.idle_bar()
        if error:
            self.path.configure(text=str(self.root) if self.root else "Chưa đọc được thư viện")
            self.status.configure(text="Chọn thư mục hoặc kiểm tra chỉ mục")
            self.title.configure(text="Không thể tải tài liệu")
            self.detail.configure(text=error)
            return
        self.root = page.root
        self.path.configure(text=str(page.root))
        ai = self.mode.get() != mg.MODES[0] and self.query.get().strip()
        self.tree.heading("match", text="Điểm" if ai else "Khớp theo")
        kinds = {"name":"Tên", "path":"Đường dẫn", "content":"Nội dung", "filter":"—"}
        for hit in page.hits:
            key = str(hit.id)
            self.hits[key] = hit
            try:
                date = datetime.fromtimestamp(hit.modified_ns / 1e9).strftime("%d/%m/%Y")
            except (OSError, ValueError, OverflowError, TypeError):
                date = "—"
            self.tree.insert("", "end", iid=key, values=(hit.path.name, kinds.get(hit.kind, hit.kind),
                                                        library.size(hit.size_bytes), date))
        count = f"{len(page.hits)} tệp" if not page.more else f"{library.LIMIT} tệp đầu tiên · Hãy lọc thêm"
        count = count if self.hits else "Không có kết quả"
        if page.pending:
            count += f" · {page.pending} tệp cần cập nhật vector"
        self.status.configure(text=count)
        if self.hits:
            key = next(iter(self.hits))
            self.tree.selection_set(key)
            self.tree.focus(key)
            self.select()

    def current(self):
        return self.hits.get(next(iter(self.tree.selection()), ""))

    def select(self, event=None):
        h = self.current()
        for b in (self.open_btn, self.folder_btn, self.info_btn):
            b.configure(state="normal" if h else "disabled")
        self.title.configure(text=h.path.name if h else "Tìm theo tên, đường dẫn hoặc nội dung")
        snippet = (h.snippet or "") if h else ""
        snippet = mg.preview(snippet, self.query.get())
        self.detail.configure(text=(snippet or ("Lỗi đọc nội dung" if h.read_error else str(h.path)))
                              if h else "Ctrl+F để tìm nhanh   ·   Esc để xóa lọc")

    def open(self, folder=False):
        h = self.current()
        if h:
            try:
                self.status.configure(text=library.launch(h, folder))
            except Exception as exc:
                messagebox.showerror("Không thể mở", str(exc), parent=self.win)

    def close(self):
        if self.busy:
            self.win.bell()
            return
        self.requests.put(None)
        self.win.after_cancel(self.poll_id)
        if self.timer:
            self.win.after_cancel(self.timer)
        self.win.destroy()


def main():
    win = tk.Tk()
    App(win)
    win.mainloop()
