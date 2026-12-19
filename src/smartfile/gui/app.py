"""Tk chỉ chạy trên luồng chính. Mỗi lần tìm mở kết nối SQLite riêng."""
from datetime import datetime
from queue import Queue, Empty
from threading import Thread
import tkinter as tk
from tkinter import ttk, messagebox

from . import library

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


def worker(requests, results):
    while True:
        job = requests.get()
        while not requests.empty():
            job = requests.get()
        if job is None:
            return
        seq, args = job
        try:
            page = library.load(*args)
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
        style = ttk.Style(win)
        style.theme_use("clam")
        style.configure("Treeview", font=(FONT, 10), rowheight=40, borderwidth=0,
                        background=WHITE, foreground=INK, fieldbackground=WHITE)
        style.configure("Treeview.Heading", font=(FONT, 10, "bold"), padding=7,
                        background="#e3ecf1", foreground=INK, relief="flat")
        style.map("Treeview", background=[("selected", "#d1f4e8")],
                  foreground=[("selected", "#075746")])
        side = tk.Frame(win, bg=NAV, padx=16, pady=22)
        side.pack(side="left", fill="y")
        label(side, "SmartFile", 19, WHITE, True).pack(anchor="w", padx=8)
        label(side, "THƯ VIỆN", 9, MINT, True).pack(anchor="w", padx=8, pady=(40, 10))
        for name in library.TYPES:
            b = button(side, name, lambda k=name: self.choose(k), NAV)
            b.configure(width=14, anchor="w", pady=10)
            b.pack(fill="x", pady=2)
            self.nav[name] = b
        label(side, "Dữ liệu cục bộ", 10, MINT).pack(side="bottom", anchor="w", padx=8)
        body = tk.Frame(win, bg=BG, padx=24, pady=19)
        body.pack(fill="both", expand=True)
        head = tk.Frame(body, bg=BG)
        head.pack(fill="x")
        label(head, "Tài liệu của tôi", 19, INK, True).pack(side="left")
        button(head, "Tải lại   F5", self.refresh, "#dfe9ed", INK).pack(side="right")
        self.path = label(body, color=MUTED)
        self.path.pack(fill="x", pady=(3, 16))
        bar = tk.Frame(body, bg=WHITE, padx=6, pady=5)
        bar.pack(fill="x")
        button(bar, "Tìm kiếm", self.refresh).pack(side="right")
        button(bar, "Xóa lọc", self.reset, WHITE, MUTED).pack(side="right", padx=4)
        self.entry = tk.Entry(bar, textvariable=self.query, bg=WHITE, fg=INK, bd=0,
                              font=(FONT, 12), insertbackground=INK, highlightthickness=0)
        self.entry.pack(side="left", fill="x", expand=True, padx=8)
        self.entry.bind("<Return>", self.refresh)
        self.entry.focus_set()
        tools = tk.Frame(body, bg=BG)
        tools.pack(fill="x", pady=12)
        self.sort = ttk.Combobox(tools, values=list(library.SORT), state="readonly",
                                 textvariable=self.order, width=13, font=(FONT, 10))
        self.sort.pack(side="right")
        self.sort.bind("<<ComboboxSelected>>", self.refresh)
        self.status = label(tools, color=MUTED, bold=True)
        self.status.pack(fill="x")
        info = tk.Frame(body, bg=WHITE, padx=15, pady=12)
        info.pack(side="bottom", fill="x", pady=(12, 0))
        self.open_btn = button(info, "Mở tệp", self.open)
        self.open_btn.pack(side="right")
        self.folder_btn = button(info, "Mở thư mục", lambda: self.open(True), WHITE, ACCENT)
        self.folder_btn.pack(side="right", padx=4)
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
        Thread(target=worker, args=(self.requests, self.results), daemon=True).start()
        self.query.trace_add("write", self.changed)
        self.refresh()
        self.poll()

    def focus(self, event):
        self.entry.focus_set()
        self.entry.select_range(0, "end")
        return "break"

    def choose(self, kind):
        self.kind = kind
        self.refresh()

    def reset(self, event=None):
        self.query.set("")
        self.order.set("Liên quan")
        self.choose(next(iter(library.TYPES)))
        self.entry.focus_set()

    def changed(self, *_):
        self.seq += 1
        if self.timer:
            self.win.after_cancel(self.timer)
        self.timer = self.win.after(320, self.refresh)
        self.clear()

    def clear(self):
        self.hits.clear()
        self.tree.delete(*self.tree.get_children())
        self.select()
        self.status.configure(text="Đang tìm…")

    def refresh(self, event=None):
        if self.timer:
            self.win.after_cancel(self.timer)
            self.timer = None
        self.seq += 1
        self.clear()
        for name, b in self.nav.items():
            b.configure(bg=SELECT if name == self.kind else NAV,
                        fg=MINT if name == self.kind else WHITE)
        self.requests.put((self.seq, (self.query.get(), self.kind, self.order.get())))

    def poll(self):
        try:
            while True:
                seq, page, error = self.results.get_nowait()
                if seq == self.seq:
                    self.display(page, error)
        except Empty:
            pass
        self.poll_id = self.win.after(70, self.poll)

    def display(self, page, error):
        if error:
            self.path.configure(text="Chưa đọc được thư viện")
            self.status.configure(text="Kiểm tra chỉ mục rồi nhấn F5")
            self.title.configure(text="Không thể tải tài liệu")
            self.detail.configure(text=error)
            return
        self.path.configure(text=str(page.root))
        kinds = {"name":"Tên", "path":"Đường dẫn", "content":"Nội dung", "filter":"—"}
        for hit in page.hits:
            key = str(hit.id)
            self.hits[key] = hit
            try:
                date = datetime.fromtimestamp(hit.modified_ns / 1e9).strftime("%d/%m/%Y")
            except (OSError, ValueError, OverflowError, TypeError):
                date = "—"
            self.tree.insert("", "end", iid=key, values=(hit.path.name, kinds[hit.kind],
                                                        library.size(hit.size_bytes), date))
        count = f"{len(page.hits)} tệp" if not page.more else f"{library.LIMIT} tệp đầu tiên · Hãy lọc thêm"
        self.status.configure(text=count if self.hits else "Không có kết quả · Thử từ khóa khác hoặc xóa lọc")
        if self.hits:
            key = next(iter(self.hits))
            self.tree.selection_set(key)
            self.tree.focus(key)
            self.select()

    def current(self):
        return self.hits.get(next(iter(self.tree.selection()), ""))

    def select(self, event=None):
        h = self.current()
        for b in (self.open_btn, self.folder_btn):
            b.configure(state="normal" if h else "disabled")
        self.title.configure(text=h.path.name if h else "Tìm theo tên, đường dẫn hoặc nội dung")
        self.detail.configure(text=(h.snippet or ("Lỗi đọc nội dung" if h.read_error else str(h.path)))
                              if h else "Ctrl+F để tìm nhanh   ·   Esc để xóa lọc")

    def open(self, folder=False):
        h = self.current()
        if h:
            try:
                self.status.configure(text=library.launch(h, folder))
            except Exception as exc:
                messagebox.showerror("Không thể mở", str(exc), parent=self.win)

    def close(self):
        self.requests.put(None)
        self.win.after_cancel(self.poll_id)
        if self.timer:
            self.win.after_cancel(self.timer)
        self.win.destroy()


def main():
    win = tk.Tk()
    App(win)
    win.mainloop()
