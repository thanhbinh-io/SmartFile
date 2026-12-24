"""Bảng điều khiển, điều hướng và tùy chọn Tk cho SmartFile."""

from datetime import datetime
from ..release import VERSION, model_root, select_models
from pathlib import Path
from queue import Queue, Empty
from threading import Thread
import tkinter as tk
from tkinter import ttk, messagebox
from . import workspace as ws, library, management as mg

NAV, SELECT, ACCENT = "#16213b", "#293858", "#5046ce"
INK, MUTED, BG = "#182541", "#596984", "#f3f5fb"
WHITE, MINT, FONT = "#ffffff", "#b9caff", "Segoe UI"
DARK = {
    BG: "#101828",
    WHITE: "#1c283e",
    INK: "#ecf1ff",
    MUTED: "#b3c1db",
    "#dfe9ed": "#30415e",
    "#e5eff3": "#30415e",
    "#dcebe9": "#30415e",
    "#fbe9e6": "#4b303c",
    "#93372e": "#ffb7af",
    "#9e3933": "#ffb7af",
    "#f4f9fa": "#22334b",
    "#9a3f32": "#ffab9f",
}
CHART = ["#6158df", "#18a998", "#e9a13b", "#e17489", "#8595b7"]


def label(parent, text="", size=10, color=INK, bold=False, **opts):
    return tk.Label(
        parent,
        text=text,
        bg=parent["bg"],
        fg=color,
        anchor="w",
        font=(FONT, size, "bold" if bold else "normal"),
        **opts,
    )


def button(parent, text, action, bg=ACCENT, fg=WHITE):
    return tk.Button(
        parent,
        text=text,
        command=action,
        bg=bg,
        fg=fg,
        bd=0,
        relief="flat",
        cursor="hand2",
        padx=12,
        pady=7,
        highlightthickness=0,
        font=(FONT, 10, "bold"),
        activebackground="#4339b4",
        activeforeground=WHITE,
    )


def paint(widget, dark):
    if isinstance(widget,ttk.Widget):
        return
    if not isinstance(
        widget,
        (
            tk.Toplevel,
            tk.Frame,
            tk.Label,
            tk.Entry,
            tk.Text,
            tk.Listbox,
            tk.Checkbutton,
            tk.Button,
            tk.Radiobutton,
            tk.Tk,
        ),
    ):
        return
    if getattr(widget, "_fixed", False):
        return
    attrs = getattr(widget, "_palette", None)
    if attrs is None:
        keys = widget.keys()
        attrs = {
            k: str(widget[k])
            for k in (
                "background",
                "foreground",
                "insertbackground",
                "activebackground",
                "selectcolor",
            )
            if k in keys
        }
        widget._palette = attrs
    values = dict(attrs)
    if dark:
        for key, value in attrs.items():
            if value.lower() in {"systemwindowtext", "systembuttontext", "systemmenutext"}:
                values[key] = DARK[INK]
                continue
            if value.lower() in {"systemwindow", "systembuttonface", "systemmenu"}:
                values[key] = DARK[WHITE]
                continue
            if key == "foreground" and value == WHITE:
                continue
            if key == "foreground" and value == ACCENT:
                values[key] = "#b3afff"
            else:
                values[key] = DARK.get(value, value)
        if isinstance(widget, (tk.Text, tk.Entry)):
            values.update(insertbackground=DARK[INK])
            if attrs["foreground"] in ("#000000", "black"):
                values["foreground"] = DARK[INK]
        if isinstance(widget, (tk.Checkbutton, tk.Radiobutton)):
            values.update(selectcolor="#263753", activeforeground="#f1f5ff")
    widget.configure(**values)


def icon(c, kind, color, x=13, y=13):
    def line(*coords):
        c.create_line(
            *[v + (x if i % 2 == 0 else y) for i, v in enumerate(coords)],
            fill=color,
            width=2,
            capstyle="round",
            joinstyle="round",
        )

    def box(a, b, d, e):
        c.create_rectangle(x + a, y + b, x + d, y + e, outline=color, width=2)

    if kind == "home":
        for a in (-8, 2):
            for b in (-8, 2):
                box(a, b, a + 6, b + 6)
    elif kind == "folder":
        line(-9, 7, -9, -7, -3, -7, 0, -4, 9, -4, 9, 7, -9, 7)
        line(-9, -1, 9, -1)
    elif kind == "star":
        line(0, -9, 3, -3, 9, -2, 5, 2, 6, 8, 0, 5, -6, 8, -5, 2, -9, -2, -3, -3, 0, -9)
    elif kind == "clock":
        c.create_oval(x - 8, y - 8, x + 8, y + 8, outline=color, width=2)
        line(0, -4, 0, 0, 4, 2)
    elif kind == "search":
        c.create_oval(x - 8, y - 8, x + 4, y + 4, outline=color, width=2)
        line(3, 3, 8, 8)
    elif kind == "settings":
        line(-8, -4, 8, -4)
        line(-8, 4, 8, 4)
        line(-3, -7, -3, -1)
        line(4, 1, 4, 7)
    elif kind == "layers":
        line(-9, -4, 0, -9, 9, -4, 0, 1, -9, -4)
        line(-9, 1, 0, 6, 9, 1)
        line(-9, 5, 0, 10, 9, 5)
    elif kind == "copy":
        box(-4, -4, 8, 8)
        line(-8, 3, -8, -8, 3, -8)
    elif kind == "ai":
        line(0, -10, 3, -3, 9, 0, 3, 3, 0, 10, -3, 3, -9, 0, -3, -3, 0, -10)
    elif kind == "sync":
        line(-8, -1, -5, -6, 1, -7, 7, -4, 8, -1, 8, -7)
        line(8, 2, 4, 7, -2, 7, -8, 3, -8, 1, -8, 7)
    elif kind == "check":
        box(-8, -8, 8, 8)
        line(-4, 0, -1, 4, 5, -4)
    else:
        line(-7, -9, 2, -9, 7, -4, 7, 9, -7, 9, -7, -9)
        line(-3, 0, 3, 0)
        line(-3, 4, 2, 4)


def percentages(counts):
    total = sum(counts)
    if not total:
        return [0] * len(counts)
    values = [100 * n // total for n in counts]
    order = sorted(range(len(counts)), key=lambda i: 100 * counts[i] % total, reverse=True)
    for i in order[:100-sum(values)]:
        values[i] += 1
    return values


class Desktop:
    def setup(self):
        w = self.win
        self.prefs = ws.settings()
        self.page = "home"
        self.stars = set()
        self.recent = {}
        self.metrics = Queue()
        self.measuring = False
        self.metric_id = None
        self.dash_queue = Queue()
        self.pick_id = None
        self.menu = {}
        self.styles = ttk.Style(w)
        self.styles.theme_use("clam")
        w.bind_all("<Map>", self.mapped, add="+")
        w.bind("<Control-k>", self.quick)
        w.bind("<Control-K>", self.quick)
        w.bind("<Control-comma>", lambda e: self.preferences())
        side = tk.Frame(w, bg=NAV, width=206)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        logo = tk.Canvas(side, bg=NAV, height=72, highlightthickness=0)
        logo.pack(fill="x")
        logo.create_polygon(21, 23, 33, 23, 37, 27, 52, 27, 52, 48, 21, 48, fill="#a9a7ff")
        logo.create_polygon(21, 48, 26, 31, 57, 31, 51, 48, fill="#7267ee")
        logo.create_line(32, 37, 47, 37, fill=WHITE, width=2)
        logo.create_line(31, 42, 41, 42, fill=WHITE, width=2)
        logo.create_text(67, 36, text="SmartFile", anchor="w", font=(FONT, 17, "bold"), fill=WHITE)
        compact = True
        headings, icons = [], []

        def resize(event):
            nonlocal compact
            if event.widget != side or compact == (event.height < 740):
                return
            compact = event.height < 740
            for heading in headings:
                heading.pack_configure(pady=(5 if compact else 13, 5))
            for picture in icons:
                picture.pack_configure(pady=2 if compact else 5)

        side.bind("<Configure>", resize)

        def group(text):
            heading = label(side, text, 9, "#9caed2", True)
            headings.append(heading)
            heading.pack(
                anchor="w", padx=21, pady=(5 if compact else 13, 5)
            )

        def link(key, title, pic, func):
            row = tk.Frame(side, bg=NAV, cursor="hand2", takefocus=True)
            row.pack(fill="x", padx=10, pady=1)
            canvas = tk.Canvas(row, width=26, height=26, highlightthickness=0, bg=NAV)
            canvas.pack(side="left", padx=(9, 5), pady=2 if compact else 5)
            icons.append(canvas)
            icon(canvas, pic, "#d8e4ff")
            name = label(row, title, 10, "#ebf1ff")
            name.pack(side="left")

            def tint(color):
                for it in (row, canvas, name):
                    it.configure(bg=color)

            for it in (row, canvas, name):
                it._fixed = True
                it.bind("<Button-1>", lambda e: func())
                it.bind("<Enter>", lambda e: tint(SELECT if key != self.page else ACCENT))
                it.bind("<Leave>", lambda e: tint(NAV if key != self.page else ACCENT))
            row.bind("<Return>", lambda e: func())
            row.bind("<FocusIn>", lambda e: tint(SELECT))
            row.bind("<FocusOut>", lambda e: tint(ACCENT if key == self.page else NAV))
            self.menu[key] = tint

        group("KHÔNG GIAN")
        for key, title, pic in (
            ("home", "Tổng quan", "home"),
            ("files", "Tất cả tệp", "folder"),
            ("stars", "Yêu thích", "star"),
            ("recent", "Mở gần đây", "clock"),
        ):
            link(key, title, pic, lambda k=key: self.goto(k))
        link("history", "Lịch sử tìm kiếm", "search", self.search_history)
        group("CÔNG CỤ")
        link("assistant", "Trợ lý AI", "ai", self.assistant)
        link("folders", "Cấu trúc lưu trữ", "layers", self.organize)
        link("dup", "Tệp trùng", "copy", self.duplicates)
        link("scan", "Quét lại", "sync", self.rescan)
        link("vectors", "Cập nhật vector", "file", self.vectors)
        link("prefs", "Cài đặt", "settings", self.preferences)
        label(side, f"SmartFile   {VERSION}", 9, "#97aacf").pack(side="bottom", pady=12)
        main = tk.Frame(w, bg=BG, padx=22, pady=14)
        main.pack(fill="both", expand=True)
        header = tk.Frame(main, bg=BG)
        header.pack(fill="x")
        self.heading = label(header, "Tổng quan", 19, INK, True)
        self.heading.pack(side="left")
        button(header, "Chọn thư mục", self.pick).pack(side="right")
        button(header, "Tìm nhanh    Ctrl+K", self.quick, WHITE, MUTED).pack(side="right", padx=12)
        self.path = label(main, "Đang đọc thư viện…", color=MUTED)
        self.path.pack(fill="x", pady=(3, 14))
        foot = tk.Frame(main, bg=BG)
        foot.pack(side="bottom", fill="x", pady=(10, 0))
        self.system = label(foot, "", 9, MUTED)
        self.system.pack(side="right")
        self.notice = label(foot, "Đang tải…", 9, ACCENT, True)
        self.notice.pack(fill="x")
        self.home = tk.Frame(main, bg=BG)
        self.home.pack(fill="both", expand=True)
        self.body = tk.Frame(main, bg=BG)
        self.theme()
        self.highlight()
        self.measure()

    def mapped(self, event):
        if isinstance(event.widget, tk.Misc) and not getattr(event.widget, "_mapped9", False):
            event.widget._mapped9 = True
            paint(event.widget, self.prefs.dark)
            if self.prefs.dark and isinstance(event.widget, ttk.Treeview):
                tree = event.widget
                for name, color in (
                    ("even", "#22334b"),
                    ("missing", self.link),
                    ("blocked", "#ffa5ae"),
                ):
                    if name in tree.tk.call(tree._w,"tag","names"):
                        tree.tag_configure(
                            name, **{"background" if name == "even" else "foreground": color}
                        )
            if self.prefs.dark and isinstance(event.widget, tk.Text):
                for name, color in (("+", "#74e1c0"), ("-", "#ffa5ae"), ("heading", self.link)):
                    if name in event.widget.tag_names():
                        event.widget.tag_configure(name, foreground=color)

    def theme(self):
        dark = self.prefs.dark
        self.paper, self.ink, self.muted, self.base = (
            DARK[v] if dark else v for v in (WHITE, INK, MUTED, BG)
        )
        self.link = "#b3afff" if dark else ACCENT
        s = self.styles
        s.configure(
            ".",
            font=(FONT, 10),
            background=self.base,
            foreground=self.ink,
            fieldbackground=self.paper,
            bordercolor=self.base,
            arrowcolor=self.ink,
        )
        s.configure("Horizontal.TProgressbar", thickness=4, background=ACCENT, troughcolor=self.base)
        s.configure("TCombobox", arrowsize=12, padding=5, background=self.paper)
        s.map(
            "TCombobox",
            fieldbackground=[("readonly", self.paper)],
            foreground=[("readonly", self.ink)],
            selectbackground=[("readonly", self.paper)],
            selectforeground=[("readonly", self.link)],
        )
        s.configure("TEntry", insertcolor=self.ink)
        s.configure(
            "Treeview",
            rowheight=38,
            borderwidth=0,
            background=self.paper,
            foreground=self.ink,
            fieldbackground=self.paper,
        )
        s.configure(
            "Treeview.Heading",
            font=(FONT, 10, "bold"),
            padding=7,
            background=self.paper,
            foreground=self.muted,
            relief="flat",
        )
        s.map(
            "Treeview",
            background=[("selected", SELECT if dark else "#e6e5ff")],
            foreground=[("selected", self.link)],
        )
        s.map("Treeview.Heading", background=[("active", self.base)])
        for key, color in (
            ("background", self.paper),
            ("foreground", self.ink),
            ("selectBackground", ACCENT),
            ("selectForeground", WHITE),
        ):
            self.win.option_add("*Listbox." + key, color)

        def redraw(w):
            paint(w, dark)
            for child in w.winfo_children():
                redraw(child)

        redraw(self.win)

    def highlight(self):
        for k, func in self.menu.items():
            func(ACCENT if k == self.page else NAV)

    def goto(self, page, query="", mode=None, pick_id=None):
        if self.busy:
            return
        self.page = page
        self.highlight()
        self.heading.configure(
            text={
                "home": "Tổng quan",
                "files": "Tất cả tệp",
                "stars": "Yêu thích",
                "recent": "Mở gần đây",
            }[page]
        )
        self.home.pack_forget()
        self.body.pack_forget()
        (self.home if page == "home" else self.body).pack(fill="both", expand=True)
        self.kind = next(iter(library.TYPES))
        self.type_var.set(self.kind)
        self.filters = {}
        self.mode.set(mode or mg.MODES[0])
        self.order.set("Liên quan")
        self.query.set(query)
        self.pick_id = pick_id
        self.refresh()
        if page != "home":
            self.entry.focus_set()

    def measure(self):
        if not self.prefs.monitor:
            self.system.configure(text="")
        else:
            try:
                self.system.configure(text=self.metrics.get_nowait())
                self.measuring = False
            except Empty:
                pass
            if not self.measuring:
                self.measuring = True
                Thread(target=lambda: self.metrics.put(ws.resources()), daemon=True).start()
        self.metric_id = self.win.after(
            4000 if self.system["text"] or not self.prefs.monitor else 800, self.measure
        )

    def dashboard(self):
        self.idle_bar()
        self.notice.configure(text="Đang thống kê…")
        token = self.seq

        def task():
            try:
                root = library.active()
                result = (token, root, ws.stats(root), "")
            except Exception as exc:
                result = (token, None, None, str(exc))
            self.dash_queue.put(result)

        Thread(target=task, daemon=True).start()

    def read_dashboard(self):
        while not self.dash_queue.empty():
            token, root, data, error = self.dash_queue.get()
            if token != self.seq or self.page != "home":
                continue
            self.root = root
            self.path.configure(text=str(root) if root else "Chưa chọn thư mục")
            self.notice.configure(
                text="Sẵn sàng    ·    F5 để tải lại" if root else "Cần chọn thư mục"
            )
            for child in self.home.winfo_children():
                child.destroy()
            if error:
                self.empty(error)
            else:
                self.draw(data)

    def empty(self, error):
        box = tk.Frame(self.home, bg=WHITE, padx=28, pady=35)
        box.pack(fill="x")
        label(box, "Mở thư viện của bạn", 16, INK, True).pack(anchor="w")
        label(box, error, color=MUTED, wraplength=530).pack(anchor="w", pady=10)
        button(box, "Chọn thư mục", self.pick).pack(anchor="w", pady=8)

    def draw(self, data):
        self.last_stats = data
        row = tk.Frame(self.home, bg=BG)
        row.pack(fill="x")
        values = [
            ("Tổng số tệp", str(data.count), "file", "#635be1"),
            ("Dung lượng", library.size(data.size), "layers", "#0e998b"),
            ("Đã đọc nội dung", str(data.readable), "check", "#3272c5"),
            ("Yêu thích", str(data.favorites), "star", "#ce8117"),
        ]
        for i, (title, value, pic, color) in enumerate(values):
            row.columnconfigure(i, weight=1, uniform="cards")
            card = tk.Frame(row, bg=WHITE, padx=14, pady=12)
            card.grid(row=0, column=i, sticky="nsew", padx=(0, 10 if i < 3 else 0))
            ic = tk.Canvas(card, bg=self.paper, width=25, height=25, highlightthickness=0)
            ic.pack(anchor="w")
            icon(
                ic, pic, ("#aaa6ff", "#4dd9c3", "#8fc6ff", "#ffc774")[i] if self.prefs.dark else color
            )
            label(card, value, 17, INK, True).pack(anchor="w", pady=(3, 0))
            label(card, title, 10, MUTED).pack(anchor="w")
            if i in (0, 3):
                for control in [card, *card.winfo_children()]:
                    control.configure(cursor="hand2")
                    control.bind(
                        "<Button-1>", lambda e, p="stars" if i == 3 else "files": self.goto(p)
                    )
        area = tk.Frame(self.home, bg=BG)
        area.pack(fill="both", expand=True, pady=(14, 0))
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=4, uniform="cards")
        area.columnconfigure(1, weight=6, uniform="cards")
        chart = tk.Frame(area, bg=WHITE, padx=16, pady=12)
        chart.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        label(chart, "Định dạng tệp", 12, INK, True).pack(fill="x")
        graph = tk.Canvas(chart, highlightthickness=0, bg=self.paper, width=1, height=1)
        graph.pack(expand=True, fill="both")

        def donut(e):
            graph.delete("all")
            width, height = e.width, e.height
            step = min(29, max(16, (height - 90) // max(1, len(data.formats))))
            avail = height - step * len(data.formats)
            cx, cy = width / 2, avail / 2
            R = min(90, avail * 0.41, width * 0.4)
            if R < 14:
                return
            graph.create_oval(cx - R, cy - R, cx + R, cy + R, fill=self.base, outline="")
            angle = 90
            shares = percentages([n for _, n in data.formats])
            for i, (ext, n) in enumerate(data.formats):
                arc = n * 360 / data.count
                if arc == 360:
                    graph.create_oval(cx - R, cy - R, cx + R, cy + R, fill=CHART[i], outline="")
                else:
                    graph.create_arc(
                        cx - R,
                        cy - R,
                        cx + R,
                        cy + R,
                        fill=CHART[i],
                        outline="",
                        start=angle,
                        extent=-arc + min(1.6, arc * 0.1),
                    )
                angle -= arc
                y = avail + (i + 0.5) * step
                graph.create_oval(3, y - 5, 13, y + 5, fill=CHART[i], outline="")
                for x, anchor, t, color in (
                    (24, "w", ext, self.ink),
                    (width - 78, "e", str(n), self.ink),
                    (width - 5, "e", f"{shares[i]}%", self.muted),
                ):
                    graph.create_text(x, y, text=t, anchor=anchor, fill=color, font=(FONT, 10))
            d = R * 0.72
            graph.create_oval(cx - d, cy - d, cx + d, cy + d, fill=self.paper, outline="")
            graph.create_text(
                cx,
                cy - 6,
                text=str(data.count),
                fill=self.ink,
                font=(FONT, 16 if R > 52 else 11, "bold"),
            )
            if R > 43:
                graph.create_text(cx, cy + 15, text="tệp", fill=self.muted, font=(FONT, 9))

        graph.bind("<Configure>", donut)
        files = tk.Frame(area, bg=WHITE, padx=16, pady=12)
        files.grid(row=0, column=1, sticky="nsew")
        head = tk.Frame(files, bg=WHITE)
        head.pack(fill="x")
        label(head, "Mới chỉnh sửa", 12, INK, True).pack(side="left")
        button(head, "Xem tất cả", lambda: self.goto("files"), WHITE, ACCENT).pack(side="right")
        if not data.latest:
            label(
                files, "Chưa có tệp. Thêm tài liệu rồi chọn Quét lại.", color=MUTED, wraplength=280
            ).pack(pady=40)
        for file_id, rel, size, ns in data.latest:
            item = tk.Frame(files, bg=WHITE, cursor="hand2")
            item.pack(fill="x", expand=True)
            ext = Path(rel).suffix[1:].upper()[:4] or "FILE"
            tint = {"PDF": "#c53c52", "DOCX": "#2c6bd3", "TXT": "#078a78", "MD": "#6558ce"}.get(
                ext, "#65758b"
            )
            badge = tk.Canvas(item, width=46, height=38, bg=self.paper, highlightthickness=0)
            badge.pack(side="left", padx=(0, 10))
            badge.create_rectangle(1, 3, 45, 35, fill=tint, outline="")
            badge.create_text(23, 19, text=ext, font=(FONT, 8, "bold"), fill=WHITE)
            try:
                date = datetime.fromtimestamp(ns / 1e9).strftime("%d/%m/%Y")
            except (ValueError, OverflowError, OSError):
                date = "—"
            label(item, date, 9, MUTED).pack(side="right")
            label(item, Path(rel).name, 10, INK, True).pack(fill="x")
            label(item, library.size(size), 9, MUTED).pack(fill="x")
            for element in [item, *item.winfo_children()]:
                element.bind("<Button-1>", lambda e, i=file_id, r=rel: self.locate(i, r))

    def locate(self, file_id, rel):
        self.goto("files", rel, pick_id=file_id)

    def toggle(self):
        hit = self.current()
        if not hit:
            return
        try:
            on = ws.mark(self.root, hit)
        except Exception as exc:
            return messagebox.showerror("Yêu thích", str(exc), parent=self.win)
        if on:
            self.stars.add(hit.id)
        else:
            self.stars.discard(hit.id)
        self.notice.configure(text="Đã thêm vào yêu thích" if on else "Đã bỏ yêu thích")
        if self.page == "stars":
            self.refresh()
        else:
            self.tree.set(str(hit.id), "name", ("★  " if on else "") + hit.path.name)
            self.select()

    def quick(self, event=None):
        if self.busy:
            return "break"
        if not self.root:
            self.pick()
            return "break"
        pop = self.dialog("Tìm nhanh")
        query = tk.StringVar(pop)
        entry = ttk.Entry(pop, width=52, textvariable=query, font=(FONT, 12))
        entry.pack(fill="x", ipady=5)
        label(pop, "Tìm theo tên hoặc đường dẫn   ·   Enter để xem trong thư viện", 9, MUTED).pack(
            anchor="w", pady=8
        )
        box = tk.Listbox(
            pop,
            height=10,
            bd=0,
            highlightthickness=0,
            font=(FONT, 10),
            exportselection=False,
            bg=WHITE,
            fg=INK,
        )
        box.pack(fill="x")
        found = []

        def update(*args):
            box.delete(0, "end")
            found.clear()
            try:
                found.extend(ws.quick(self.root, query.get()))
            except Exception as exc:
                box.insert("end", str(exc))
                return
            for _, path in found:
                box.insert("end", path)
            if found:
                box.selection_set(0)
            else:
                box.insert("end", "Không khớp tên. Nhấn Enter để tìm trong nội dung.")

        def choose(event=None):
            text = query.get().strip()
            index = box.curselection()
            pop.destroy()
            if text:
                self.log_query(text, mg.MODES[0])
            if found and index:
                self.locate(*found[index[0]])
            else:
                self.goto("files", text)
            return "break"

        query.trace_add("write", update)
        update()
        entry.bind("<Down>", lambda e: box.focus_set())
        pop.bind("<Return>", choose)
        box.bind("<Double-1>", choose)
        entry.focus_set()
        return "break"

    def log_query(self, text, mode):
        try:
            if self.root and self.prefs.remember:
                ws.remember(self.root, text, mode)
        except Exception as exc:
            self.notice.configure(text=f"Không lưu lịch sử · {exc}")

    def submit_search(self, event=None):
        self.log_query(self.query.get(), self.mode.get())
        self.refresh()
        return "break"

    def search_history(self):
        if not self.root:
            return messagebox.showinfo("Lịch sử", "Chọn thư mục trước.", parent=self.win)
        try:
            entries = ws.history(self.root)
        except Exception as exc:
            return messagebox.showerror("Lịch sử", str(exc), parent=self.win)
        pop = self.dialog("Lịch sử tìm kiếm")
        label(pop, "Chạy lại trong toàn thư viện, bỏ các bộ lọc trước đó.", color=MUTED).pack(
            anchor="w"
        )
        box = tk.Listbox(
            pop, width=50, height=12, exportselection=False, font=(FONT, 11), bg=BG, fg=INK, bd=0
        )
        box.pack(fill="both", expand=True, pady=12)
        for query, mode in entries:
            box.insert("end", f"{mode}    ·    {query}")
        if entries:
            box.selection_set(0)
        else:
            box.insert("end", "Chưa có truy vấn đã lưu.")

        def replay(event=None):
            if entries and box.curselection():
                text, mode = entries[box.curselection()[0]]
                pop.destroy()
                self.goto("files", text, mode)
                self.log_query(text, mode)

        box.bind("<Double-1>", replay)
        box.bind("<Return>", replay)
        button(pop, "Tìm lại", replay).pack(side="right")
        button(pop, "Đóng", pop.destroy, BG, INK).pack(side="right", padx=6)

    def about(self, parent):
        from tkinter import filedialog
        from importlib.util import find_spec
        import sys
        from ..llm import local
        from ..embeddings import e5
        pop = tk.Toplevel(parent, bg=WHITE, padx=22, pady=20)
        pop.transient(parent)
        pop.title("Giới thiệu SmartFile")
        pop.grab_set()
        def close():
            pop.destroy()
            parent.grab_set()
        pop.protocol("WM_DELETE_WINDOW", close)
        pop.bind("<Escape>", lambda event: close())
        label(pop, f"SmartFile   {VERSION}", 16, ACCENT, True).pack(anchor="w")
        label(pop, "Quản lý và tìm kiếm tài liệu trên máy", 10, MUTED).pack(anchor="w", pady=6)
        ai = all(find_spec(n) is not None for n in ("torch","transformers","huggingface_hub"))
        label(pop, "Thư viện AI có sẵn" if ai else "Bản cơ bản · Chưa có thư viện AI").pack(anchor="w")
        root = model_root()
        label(pop, str(root), 10, MUTED, wraplength=430, justify="left").pack(anchor="w", pady=6)
        try:
            q = bool(local.cached())
            base = root / ("models--" + e5.MODEL_ID.replace("/", "--")) / "snapshots" / e5.REVISION
            e = all((base / f).is_file() for f in e5.MODEL_FILES)
            for name, ready in (("Qwen", q), ("E5", e)):
                label(pop, name + (" · Đã tìm thấy tệp" if ready else " · Chưa đủ tệp")).pack(anchor="w")
        except (OSError, ValueError, UnicodeError):
            label(pop, "Không đọc được thư mục mô hình.").pack(anchor="w")
        def choose():
            folder = filedialog.askdirectory(parent=pop, mustexist=True, title="Chọn thư mục models")
            if folder:
                try:
                    select_models(folder)
                except (OSError, ValueError) as exc:
                    return messagebox.showerror("Mô hình", str(exc), parent=pop)
                messagebox.showinfo("Đã lưu", "Mở lại SmartFile để dùng đường dẫn mới.", parent=pop)
        if getattr(sys, "frozen", False) and ai:
            button(pop, "Chọn thư mục mô hình", choose).pack(anchor="w", pady=10)
        button(pop, "Đóng", close, BG, INK).pack(anchor="e", pady=6)

    def preferences(self):
        pop = self.dialog("Cài đặt")
        button(pop, "Giới thiệu và mô hình", lambda: self.about(pop), BG, INK).pack(fill="x")
        mode = tk.StringVar(pop, "Tối" if self.prefs.dark else "Sáng")
        device = tk.StringVar(pop, self.prefs.device)
        remember = tk.BooleanVar(pop, self.prefs.remember)
        monitor = tk.BooleanVar(pop, self.prefs.monitor)
        for txt, var, vals in [
            ("Giao diện", mode, ("Sáng", "Tối")),
            ("Thiết bị AI mặc định", device, ("auto", "cpu", "cuda")),
        ]:
            row = tk.Frame(pop, bg=WHITE)
            row.pack(fill="x", pady=7)
            label(row, txt, bold=True).pack(side="left")
            ttk.Combobox(row, textvariable=var, values=vals, state="readonly", width=15).pack(
                side="right"
            )
        label(pop, "Áp dụng cho trợ lý, tìm theo nghĩa và cập nhật vector.", 9, MUTED).pack(
            anchor="w", pady=4
        )
        for title, flag in [
            ("Lưu lịch sử mở tệp và tìm kiếm trên máy", remember),
            ("Hiện mức dùng RAM, GPU và VRAM", monitor),
        ]:
            tk.Checkbutton(
                pop,
                text=title,
                variable=flag,
                bg=WHITE,
                fg=INK,
                activebackground=WHITE,
                font=(FONT, 10),
            ).pack(anchor="w", pady=5)

        def clear():
            if self.root and messagebox.askyesno(
                "Xóa lịch sử",
                "Xóa lịch sử mở tệp và tìm kiếm của thư viện hiện tại? Danh sách yêu thích vẫn được giữ.",
                parent=pop,
                default="no",
            ):
                try:
                    ws.forget(self.root)
                    self.refresh()
                    self.notice.configure(text="Đã xóa lịch sử")
                except Exception as exc:
                    messagebox.showerror("Lịch sử", str(exc), parent=pop)

        if self.root:
            button(pop, "Xóa lịch sử thư viện này", clear, "#fbe9e6", "#93372e").pack(
                anchor="w", pady=8
            )

        def save():
            try:
                self.prefs = ws.settings(
                    ws.Preferences(mode.get() == "Tối", device.get(), remember.get(), monitor.get())
                )
            except Exception as exc:
                return messagebox.showerror("Cài đặt", str(exc), parent=pop)
            pop.destroy()
            self.theme()
            self.highlight()
            self.win.after_cancel(self.metric_id)
            self.measure()
            self.refresh()
            self.notice.configure(text="Đã lưu cài đặt")

        button(pop, "Lưu cài đặt", save).pack(side="right", pady=(14, 0))
        button(pop, "Hủy", pop.destroy, BG, INK).pack(side="right", padx=8, pady=(14, 0))
