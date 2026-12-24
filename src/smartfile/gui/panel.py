"""Cửa sổ trợ lý. Không gọi Tk từ luồng chạy mô hình."""

from functools import partial
from dataclasses import dataclass
from queue import Queue, Empty
from threading import Thread
from time import perf_counter
import tkinter as tk
from tkinter import ttk, messagebox

from . import assistant as ai, library
from .app import label, button, NAV, SELECT, MINT, WHITE, FONT, INK, MUTED, BG, ACCENT

MODES = {
    "rag": (
        "Hỏi tài liệu",
        "Hỏi",
        "Câu trả lời sẽ kèm đoạn nguồn nếu có bằng chứng. "
        "Phạm vi gồm cả thư mục, kể cả các tệp ngoài bộ lọc của thư viện.",
    ),
    "summary": (
        "Tóm tắt",
        "Tóm tắt",
        "Xem những đoạn quan trọng trong tệp đang chọn. "
        "Có thể yêu cầu Qwen viết thêm bản nháp để so sánh.",
    ),
    "classify": (
        "Phân loại và nhãn",
        "Phân tích",
        "Xem loại tài liệu, từ khóa và bằng chứng. Chọn từng nhãn muốn gắn và xác nhận trước khi lưu.",
    ),
    "organize": (
        "Gợi ý lưu trữ",
        "Đề xuất",
        "Chọn tệp ở thư viện trước khi mở trợ lý. "
        "SmartFile so sánh nội dung với các thư mục đã lưu và đã tạo. "
        "Xem lại tên và thư mục trước khi xác nhận di chuyển.",
    ),
    "chat": (
        "Chat Qwen",
        "Gửi",
        "Qwen chỉ nhận hội thoại bạn nhập. Giữ tối đa ba lượt gần nhất trong cửa sổ này.",
    ),
}


@dataclass(frozen=True)
class Proposal(ai.Output):
    preview: object = None


def organize(hit, root, rules_only, device):
    from ..organization import suggest

    result = suggest(hit, root, rules_only, device)
    sections = [("Tên đề xuất", result.filename + "   ·   " + result.evidence)]
    for i, choice in enumerate(result.choices, 1):
        note = choice.reason
        if choice.warning:
            note += "\n" + choice.warning
        sections.append((f"{i}.  {choice.path}     ·     {choice.score:.3f}", note))
    if not result.choices:
        sections.append(("Chưa đủ căn cứ", "Hãy bổ sung mô tả thư mục hoặc thử dùng E5."))
    if result.skipped:
        sections.append(("Đã bỏ qua", f"{result.skipped} thư mục chưa tạo hoặc bị chặn."))
    sections.append(("Từ khóa", " · ".join(result.keywords) or "Chưa xác định"))
    return Proposal(
        tuple(sections), f"{result.engine} · Chỉ xem trước", (("Mở bản gốc", hit),), preview=result
    )


def run_job(lock, queue, action):
    try:
        with lock:
            output = action()
        queue.put((output, ""))
    except Exception as exc:
        queue.put((None, str(exc) or type(exc).__name__))


class Panel:
    def __init__(self, app):
        self.app, self.hit, self.root = app, app.current(), app.root
        self.history, self.queue = (), Queue()
        self.chat_cache = {}
        self.running = self.saved = False
        self.questions = {"rag": "", "chat": ""}
        self.mode = None
        w = self.win = tk.Toplevel(app.win, bg=BG)
        w._job_owner = self
        w.title("SmartFile  ·  Trợ lý AI")
        w.transient(app.win)
        width = min(1040, w.winfo_screenwidth() - 40)
        height = min(690, w.winfo_screenheight() - 90)
        w.geometry(
            f"{width}x{height}+{(w.winfo_screenwidth() - width) // 2}+{(w.winfo_screenheight() - height) // 2}"
        )
        w.minsize(810, 500)
        w.protocol("WM_DELETE_WINDOW", self.close)
        w.bind("<Escape>", self.close)
        w.grab_set()
        side = tk.Frame(w, bg=NAV, padx=16, pady=20)
        side.pack(side="left", fill="y")
        label(side, "SmartFile", 18, WHITE, True).pack(anchor="w", padx=6)
        label(side, "TRỢ LÝ AI", 9, MINT, True).pack(anchor="w", padx=6, pady=(26, 9))
        self.nav = {}
        for key, (title, _, _) in MODES.items():
            b = button(side, title, partial(self.switch, key), NAV)
            b.configure(width=17, anchor="w")
            b.pack(fill="x", pady=3)
            self.nav[key] = b
        self.log_button = button(side, "Lịch sử di chuyển", self.move_history, SELECT)
        self.log_button.pack(fill="x", pady=(14, 0))
        button(side, "Về thư viện", self.close, SELECT).pack(side="bottom", fill="x")
        label(side, "Xử lý tại máy", 10, MINT).pack(side="bottom", pady=10)
        body = tk.Frame(w, bg=BG, padx=22, pady=18)
        body.pack(fill="both", expand=True)
        head = tk.Frame(body, bg=BG)
        head.pack(fill="x")
        self.device = ttk.Combobox(head, values=("auto", "cpu", "cuda"), state="readonly", width=7)
        self.device.set(app.prefs.device)
        self.device.pack(side="right")
        label(head, "Thiết bị  ", color=MUTED).pack(side="right")
        self.title = label(head, size=17, bold=True)
        self.title.pack(fill="x")
        self.scope = label(body, color=MUTED, justify="left")
        self.scope.pack(fill="x", pady=(4, 12))
        self.scope.bind(
            "<Configure>", lambda e: self.scope.configure(wraplength=max(160, e.width - 8))
        )
        self.status = label(body, color=ACCENT, bold=True)
        self.status.pack(side="bottom", fill="x", pady=(6, 0))
        self.progress = ttk.Progressbar(body)
        self.progress.pack(side="bottom", fill="x", pady=(7, 0))
        bar = tk.Frame(body, bg=WHITE, padx=7, pady=7)
        bar.pack(side="bottom", fill="x", pady=(9, 0))
        self.go = button(bar, "", self.submit)
        self.go.pack(side="right")
        self.clear = button(bar, "Xóa chat", self.clear_chat, WHITE, MUTED)
        self.entry = tk.Entry(bar, bd=0, font=(FONT, 11), fg=INK, bg=WHITE)
        self.entry.bind("<Return>", self.submit)
        self.flag = tk.BooleanVar(w)
        self.option = tk.Checkbutton(
            bar,
            variable=self.flag,
            font=(FONT, 10),
            bg=WHITE,
            activebackground=WHITE,
            fg=INK,
            anchor="w",
        )
        self.extra = tk.Frame(body, bg=BG)
        self.extra.pack(side="bottom", fill="x")
        frame = tk.Frame(body, bg=WHITE)
        frame.pack(fill="both", expand=True)
        self.text = tk.Text(
            frame,
            wrap="word",
            width=30,
            height=5,
            bg=WHITE,
            fg=INK,
            bd=0,
            highlightthickness=0,
            padx=18,
            pady=12,
            font=(FONT, 11),
            spacing2=4,
        )
        scroll = ttk.Scrollbar(frame, command=self.text.yview)
        scroll.pack(side="right", fill="y")
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(fill="both", expand=True)
        self.text.tag_configure(
            "heading", font=(FONT, 11, "bold"), foreground=self.app.link, spacing1=8, spacing3=5
        )
        self.switch("rag")

    def render(self, sections):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        for title, body in sections:
            self.text.insert("end", title + "\n", "heading")
            self.text.insert("end", body + "\n\n")
        self.text.configure(state="disabled")
        self.text.yview_moveto(0)
        if self.mode == "chat":
            self.text.see("end")

    def clear_chat(self):
        self.history = ()
        self.switch("chat")

    def switch(self, key):
        if self.running:
            return
        if self.mode in self.questions:
            self.questions[self.mode] = self.entry.get()
        if key != "chat":
            ai.release_chat(self.chat_cache)
        self.mode = key
        title, action, hint = MODES[key]
        for k, b in self.nav.items():
            b.configure(bg=SELECT if k == key else NAV, fg=MINT if k == key else WHITE)
        self.title.configure(text=title)
        self.go.configure(text=action)
        self.status.configure(text="Sẵn sàng")
        self.clear.pack_forget()
        self.entry.pack_forget()
        self.option.pack_forget()
        self.flag.set(False)
        self.reset_extra()
        if key in self.questions:
            if key == "chat":
                self.clear.pack(side="right")
            self.entry.delete(0, "end")
            self.entry.insert(0, self.questions[key])
            self.entry.pack(side="left", fill="x", expand=True, padx=6)
            self.entry.focus_set()
            scope = (
                "Hội thoại riêng · Không tra cứu tệp"
                if key == "chat"
                else str(self.root or "Chưa chọn thư mục")
            )
        else:
            scope = str(self.hit.path) if self.hit else "Hãy chọn một tệp tại thư viện trước."
            self.option.configure(
                text="Viết thêm bản nháp Qwen" if key == "summary" else "Chỉ dùng quy tắc"
            )
            self.option.pack(side="left", fill="x", expand=True)
        self.scope.configure(text=scope)
        if key == "organize" and self.hit and self.hit.path.parent == self.root:
            button(self.extra, "Đổi tên tại gốc", lambda: self.edit_move(None)).pack(side="right")
        if key == "chat" and self.history:
            self.render([(k, v) for q, t in self.history for k, v in (("Bạn", q), ("Qwen", t))])
        else:
            self.render([("Cách dùng", hint)])

    def reset_extra(self):
        for child in self.extra.winfo_children():
            child.destroy()
        self.checks = []

    def submit(self, event=None):
        if self.running:
            return
        question = self.entry.get().strip()
        if self.mode in self.questions and not question:
            self.status.configure(text="Hãy nhập câu hỏi.")
            self.entry.focus_set()
            return
        device = self.device.get()
        if self.mode == "rag":
            action = partial(ai.ask, question, self.root, device)
        elif self.mode == "organize":
            action = partial(organize, self.hit, self.root, self.flag.get(), device)
        elif self.mode == "chat":
            action = partial(ai.chat, question, self.history, device, self.chat_cache)
        else:
            action = partial(ai.document, self.hit, self.mode, self.flag.get(), device)
        self.start(action)

    def start(self, action, saving=False):
        self.running = True
        self.saving = saving
        self.reset_extra()
        for item in [self.entry, self.go, self.clear, self.option, self.device, *self.nav.values()]:
            item.configure(state="disabled")
        self.progress.configure(mode="indeterminate")
        self.progress.start(15)
        self.status.configure(text="Đang lưu nhãn…" if saving else "Đang xử lý tại máy…")
        self.render([("Đang xử lý", "Lần đầu nạp mô hình có thể mất một lúc.")])
        self.started = perf_counter()
        Thread(target=run_job, args=(self.app.lock, self.queue, action), daemon=False).start()
        self.win.after(80, self.poll)

    def poll(self):
        try:
            output, error = self.queue.get_nowait()
        except Empty:
            self.win.after(80, self.poll)
            return
        self.running = False
        self.progress.stop()
        self.progress.configure(mode="determinate", value=0)
        for item in [self.entry, self.go, self.clear, self.option, *self.nav.values()]:
            item.configure(state="normal")
        self.device.configure(state="readonly")
        if error:
            self.render([("Không thể hoàn tất", error)])
            self.status.configure(text="Kiểm tra dữ liệu và thử lại.")
            return
        if self.saving:
            self.saved = True
        if self.mode == "chat":
            self.history = output.history
            self.entry.delete(0, "end")
            self.entry.focus_set()
        self.render(output.sections)
        self.status.configure(text=f"{output.status}   ·   {perf_counter() - self.started:.2f} giây")
        for title, hit in output.sources:
            button(self.extra, title[:32], partial(self.open, hit), "#dcebe9", ACCENT).pack(
                side="left", pady=(7, 0), padx=(0, 5)
            )
        if isinstance(output, Proposal):
            button(self.extra, "Chọn nơi lưu", partial(self.edit_move, output.preview)).pack(
                side="right", pady=(7, 0)
            )
        if output.analysis and output.analysis.suggestions:
            self.labels(output.analysis)

    def edit_move(self, result):
        from .. import folders

        try:
            items = folders.load(self.root)
            choices = [c.path for c in result.choices] if result else []
            paths = [
                p
                for p in dict.fromkeys(choices + folders.ordered(items))
                if p in items and folders.inspect(self.root, p) == "exists"
            ]
            if result is None:
                paths = ["."]
            elif self.hit.path.parent == self.root:
                paths.append(".")
            if not paths:
                raise ValueError("Hãy tạo thư mục đích trước.")
        except Exception as exc:
            messagebox.showerror("Thư mục đích", str(exc), parent=self.win)
            return
        w = self.dialog("Sắp xếp tài liệu")
        label(w, "Tệp hiện tại", color=MUTED).pack(anchor="w")
        label(w, str(self.hit.path), wraplength=540).pack(anchor="w", pady=(2, 14))
        label(w, "Thư mục đích (dấu . để đổi tên tại gốc)", bold=True).pack(anchor="w")
        folder = ttk.Combobox(w, values=paths, state="readonly", font=(FONT, 11))
        folder.current(0)
        folder.pack(fill="x", pady=(6, 14))
        label(w, "Tên tệp mới", bold=True).pack(anchor="w")
        name = ttk.Entry(w, font=(FONT, 11))
        name.insert(0, result.filename if result else self.hit.path.name)
        name.pack(fill="x", pady=(6, 12))
        label(w, "Giữ nguyên đuôi tệp. SmartFile sẽ hỏi lại trước khi chuyển.", color=MUTED).pack(
            anchor="w"
        )

        def review():
            from .. import moves

            try:
                plan = moves.prepare(self.root, self.hit, folder.get(), name.get())
            except Exception as exc:
                messagebox.showerror("Kiểm tra lại", str(exc), parent=w)
                return
            self.confirm(w, plan)

        self.actions(w, "Xem lại", review)

    def dialog(self, title):
        w = tk.Toplevel(self.win, bg=WHITE, padx=22, pady=20)
        w.transient(self.win)
        w.title(title)
        w.geometry(f"+{self.win.winfo_rootx() + 90}+{self.win.winfo_rooty() + 55}")
        w.protocol("WM_DELETE_WINDOW", lambda: self.dismiss(w))
        w.bind("<Escape>", lambda e: self.dismiss(w))
        w.grab_set()
        label(w, title, 16, ACCENT, True, width=36).pack(anchor="w", pady=(0, 16))
        return w

    def dismiss(self, w):
        w.destroy()
        self.win.grab_set()

    def actions(self, w, title, action):
        row = tk.Frame(w, bg=WHITE)
        row.pack(fill="x", pady=(18, 0))
        if action:
            button(row, title, action).pack(side="right")
        button(row, "Đóng", lambda: self.dismiss(w), BG, INK).pack(side="right", padx=8)

    def move_history(self):
        from .. import moves

        if self.running:
            return
        try:
            rows = moves.history(self.root)
        except Exception as exc:
            messagebox.showerror("Lịch sử", str(exc), parent=self.win)
            return
        plans = list(moves.reversible(self.root, rows))
        w = self.dialog("Lịch sử di chuyển")
        from tkinter.scrolledtext import ScrolledText

        text = ScrolledText(
            w, width=60, height=14, wrap="word", font=(FONT, 10), bg=BG, fg=INK, bd=0, padx=10, pady=8
        )
        text.pack(fill="both", expand=True)
        if not rows:
            text.insert("end", "Chưa có thao tác trong thư viện này.")
        for row in rows:
            status = "Đã hoàn tác" if row["undone"] else "Đã chuyển"
            text.insert(
                "end", f"{row['created']} UTC   ·   {status}\n{row['old']}\n→ {row['new']}\n\n"
            )
        text.configure(state="disabled")
        if plans:
            label(w, "Chọn thao tác độc lập để hoàn tác", bold=True).pack(anchor="w", pady=5)
            choices = ttk.Combobox(w, state="readonly", values=[
                f"#{p.undo_id}   {p.old} → {p.new}" for p in plans])
            choices.pack(fill="x")
            choices.current(0)
        self.actions(w, "Hoàn tác mục đã chọn",
                     (lambda: self.confirm(w, plans[choices.current()])) if plans else None)

    def confirm(self, w, plan):
        from .. import moves

        title = "Hoàn tác" if plan.undo_id else "Di chuyển"
        if not messagebox.askyesno(
            title,
            f"Từ\n{plan.root / plan.old}\n\n"
            f"Đến\n{plan.root / plan.new}\n\n"
            "Chuyển tệp gốc và giữ các nhãn?",
            parent=w,
            default="no",
        ):
            return
        try:
            with self.app.lock:
                target = moves.apply(plan)
        except Exception as exc:
            messagebox.showerror("Không thể chuyển", str(exc), parent=w)
            return
        self.dismiss(w)
        self.saved = True
        self.hit = None
        self.switch("organize")
        self.render(
            [
                ("Đã hoàn tác" if plan.undo_id else "Đã di chuyển", str(target)),
                ("Lịch sử di chuyển", "Xem lịch sử hoặc về thư viện để chọn tệp tiếp theo."),
            ]
        )
        self.status.configure(text="Đã cập nhật chỉ mục và nhãn.")

    def labels(self, result):
        self.reset_extra()
        button(self.extra, "Gắn nhãn đã chọn", partial(self.save, result)).pack(side="right", padx=4)
        grid = tk.Frame(self.extra, bg=BG)
        grid.pack(side="left", pady=5, fill="x", expand=True)
        for i, item in enumerate(result.suggestions):
            var = tk.BooleanVar(self.win)
            self.checks.append(var)
            grid.columnconfigure(i % 2, weight=1, uniform="tags")
            tk.Checkbutton(
                grid,
                text=f"{i + 1}. " + (item.name[:17] + "…" if len(item.name) > 18 else item.name),
                fg=INK,
                variable=var,
                bg=BG,
                anchor="w",
                font=(FONT, 10),
            ).grid(row=i // 2, column=i % 2, sticky="ew")

    def save(self, result):
        indexes = [i for i, v in enumerate(self.checks, 1) if v.get()]
        if not indexes:
            self.status.configure(text="Chọn ít nhất một nhãn để gắn.")
            return
        names = " · ".join(result.suggestions[i - 1].name for i in indexes)
        if messagebox.askyesno(
            "Xác nhận gắn nhãn", f"{result.document.path}\n\n{names}", parent=self.win
        ):
            self.start(partial(ai.save, result, indexes), saving=True)

    def open(self, hit):
        try:
            library.launch(hit)
            self.app.track(hit)
        except Exception as exc:
            messagebox.showerror("Không mở được tệp", str(exc), parent=self.win)

    def close(self, event=None):
        if self.running:
            self.status.configure(text="Vui lòng chờ xử lý xong trước khi đóng.")
            return
        ai.release_chat(self.chat_cache)
        self.progress.stop()
        self.win.destroy()
        if self.saved:
            self.app.refresh()
