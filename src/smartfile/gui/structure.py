"""Trình soạn cấu trúc lưu trữ của thư viện hiện tại."""
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
import tkinter as tk

from .app import label, button, INK, WHITE, MUTED, ACCENT, BG, NAV, MINT, FONT
from .. import folders


class Editor:
    def __init__(self, parent, root):
        self.root = root
        self.saved = folders.load(root)
        self.items = dict(self.saved)
        plan = folders.preview(root, self.items)
        w = self.win = tk.Toplevel(parent, bg=BG)
        w.title("SmartFile · Cấu trúc lưu trữ")
        w.transient(parent)
        w.geometry("1000x620")
        w.minsize(870, 540)
        w.protocol("WM_DELETE_WINDOW", self.close)
        w.bind("<Escape>", self.close)
        w.grab_set()
        header = tk.Frame(w, bg=NAV, padx=22, pady=15)
        header.pack(fill="x")
        label(header, "Cấu trúc lưu trữ", 17, WHITE, True).pack(anchor="w")
        label(header, str(root), 10, MINT).pack(fill="x")
        foot = tk.Frame(w, bg=BG, padx=20, pady=14)
        foot.pack(side="bottom", fill="x")
        button(foot, "Xem trước và tạo", self.create).pack(side="right")
        button(foot, "Lưu cấu trúc", self.save, NAV).pack(side="right", padx=8)
        self.status = label(foot, color=ACCENT, bold=True)
        self.status.pack(fill="x", pady=6)
        area = tk.Frame(w, bg=BG, padx=20)
        area.pack(fill="both", expand=True, pady=(18, 0))
        form = tk.Frame(area, bg=WHITE, padx=16, pady=12)
        form.pack(side="right", fill="y", padx=(14, 0))
        label(form, "Thêm hoặc sửa", 13, bold=True).pack(anchor="w")
        label(form, "Đường dẫn từ thư viện", bold=True).pack(anchor="w", pady=(12, 3))
        self.entry = ttk.Entry(form, font=(FONT, 11), width=30)
        self.entry.pack(fill="x", ipady=3)
        label(form, "Ví dụ  Học tập/Trí tuệ nhân tạo", 9, MUTED).pack(anchor="w", pady=4)
        label(form, "Mô tả tài liệu nên lưu", bold=True).pack(anchor="w", pady=(8, 4))
        self.note = tk.Text(form, width=31, height=3, wrap="word", font=(FONT, 10),
                            bg=BG, fg=INK, relief="flat", padx=6, pady=5)
        self.note.pack(fill="x")
        button(form, "Cập nhật bản nháp", self.update).pack(fill="x", pady=(10, 6))
        button(form, "Chọn thư mục có sẵn", self.pick, "#e5eff3", INK).pack(fill="x")
        button(form, "Gỡ nhánh khỏi cấu trúc", self.remove, WHITE, "#9e3933").pack(fill="x", pady=4)
        label(form, "Gỡ nhánh chỉ thay đổi danh sách. Tệp và thư mục trên ổ đĩa vẫn giữ nguyên.",
              9, MUTED, justify="left", wraplength=250).pack(anchor="w")
        left = tk.Frame(area, bg=WHITE)
        left.pack(fill="both", expand=True)
        tools = tk.Frame(left, bg=WHITE, pady=8, padx=8)
        tools.pack(fill="x")
        button(tools, "+ Cấp đầu", self.new, WHITE, ACCENT).pack(side="left")
        button(tools, "+ Cấp con", self.child, WHITE, ACCENT).pack(side="left")
        button(tools, "Tải lại", self.reload, BG, INK).pack(side="right")
        self.tree = ttk.Treeview(left, columns=("state",), height=5, selectmode="browse")
        self.tree.heading("#0", text="Tên thư mục", anchor="w")
        self.tree.heading("state", text="Trên ổ đĩa", anchor="w")
        self.tree.column("#0", minwidth=150, width=270)
        self.tree.column("state", width=135, stretch=False)
        v = ttk.Scrollbar(left, command=self.tree.yview)
        v.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=v.set)
        self.tree.pack(fill="both", expand=True)
        self.tree.tag_configure("missing", foreground=ACCENT)
        self.tree.tag_configure("blocked", foreground="#9e3933")
        self.tree.bind("<<TreeviewSelect>>", self.select)
        self.paint(plan)

    def paint(self, plan, selected=None):
        self.tree.delete(*self.tree.get_children())
        missing, blocked = set(plan.missing), set(plan.blocked)
        for path in plan.paths:
            parent, _, name = path.rpartition("/")
            key = "blocked" if path in blocked else "missing" if path in missing else "exists"
            state = {"blocked":"Xung đột", "missing":"Chưa tạo", "exists":"Đã có"}[key]
            self.tree.insert(parent, "end", iid=path, text=name, values=(state,), tags=(key,), open=True)
        if selected:
            self.tree.selection_set(selected)
            self.tree.see(selected)
        mark = "Chưa lưu" if self.items != self.saved else "Đã lưu"
        self.status.configure(text=f"{mark}   ·   {len(plan.paths)} mục   ·   {len(missing)} chưa tạo   ·   {len(blocked)} xung đột")

    def selected(self):
        return next(iter(self.tree.selection()), "")

    def fill(self, path, note=""):
        self.entry.delete(0, "end")
        self.entry.insert(0, path)
        self.entry.xview_moveto(1)
        self.note.delete("1.0", "end")
        self.note.insert("1.0", note)
        self.entry.focus_set()

    def select(self, event):
        path = self.selected()
        if path:
            self.fill(path, self.items[path])

    def new(self):
        self.tree.selection_remove(*self.tree.selection())
        self.fill("")

    def child(self):
        if not self.selected():
            return self.error("Chọn một thư mục cha trước.")
        self.fill(self.selected()+"/")

    def error(self, exc):
        messagebox.showerror("Cấu trúc lưu trữ", str(exc), parent=self.win)

    def pick(self):
        path = filedialog.askdirectory(parent=self.win, initialdir=str(self.root), mustexist=True)
        if not path:
            return
        target = Path(path)
        if target == self.root or not target.is_relative_to(self.root):
            return self.error("Chọn thư mục con bên trong thư viện hiện tại.")
        rel = target.relative_to(self.root).as_posix()
        try:
            if folders.inspect(self.root, rel) != "exists":
                return self.error("Không thể thêm đường dẫn này.")
            key = next((p for p in self.items if p.casefold() == rel.casefold()), rel)
            self.fill(key, self.items.get(key, ""))
        except Exception as exc:
            self.error(exc)

    def update(self):
        try:
            path = folders.normalize(self.entry.get())
            items = folders.add(self.items, path, self.note.get("1.0", "end-1c"))
            plan = folders.preview(self.root, items)
            self.items = items
            self.paint(plan, next(p for p in items if p.casefold() == path.casefold()))
        except Exception as exc:
            self.error(exc)

    def remove(self):
        path = self.selected()
        if not path:
            return self.error("Chọn nhánh cần gỡ trong cây.")
        if messagebox.askyesno("Gỡ khỏi cấu trúc", f"Gỡ {path} và các mục con khỏi bản nháp?\nThư mục thật vẫn giữ nguyên.", parent=self.win):
            self.items = folders.remove(self.items, path)
            self.new()
            self.reload()

    def reload(self):
        try:
            self.paint(folders.preview(self.root, self.items), self.selected() or None)
        except Exception as exc:
            self.error(exc)

    def pending(self):
        path = self.entry.get().replace(chr(92), "/")
        note = self.note.get("1.0", "end-1c").strip()
        if not path and not note:
            return False
        key = next((p for p in self.items if p.casefold() == path.casefold()), None)
        return key is None or self.items[key] != note

    def save(self):
        if self.pending():
            return self.error("Nhấn Cập nhật bản nháp để thêm thay đổi vào cây trước khi lưu.")
        try:
            folders.save(self.root, self.items, self.saved)
            self.saved = dict(self.items)
            self.reload()
        except Exception as exc:
            self.error(exc)

    def create(self):
        if self.pending():
            return self.error("Hãy cập nhật bản nháp và lưu cấu trúc trước.")
        if self.items != self.saved:
            return self.error("Hãy lưu cấu trúc trước khi tạo thư mục.")
        try:
            plan = folders.preview(self.root, self.items)
            self.paint(plan)
            if plan.blocked:
                return self.error("Có đường dẫn trùng tệp, liên kết hoặc vùng dữ liệu ứng dụng. Hãy gỡ nhánh xung đột.")
            if not plan.missing:
                return messagebox.showinfo("SmartFile", "Không có thư mục mới cần tạo.", parent=self.win)
        except Exception as exc:
            return self.error(exc)
        pop = tk.Toplevel(self.win, bg=WHITE, padx=16, pady=15)
        pop.transient(self.win)
        pop.title("Xác nhận tạo thư mục")
        label(pop, f"Tạo {len(plan.missing)} thư mục trong thư viện", 13, bold=True).pack(anchor="w")
        label(pop, str(self.root), color=MUTED, wraplength=540, justify="left").pack(anchor="w", pady=6)
        from tkinter.scrolledtext import ScrolledText
        view = ScrolledText(pop, width=60, height=12, font=(FONT, 10), relief="flat", bg=BG, fg=INK, wrap="word")
        view.pack(fill="both", expand=True, pady=8)
        view.insert("1.0", "\n".join(plan.missing))
        view.configure(state="disabled")
        def cancel():
            pop.destroy()
            self.win.grab_set()
        def confirm():
            cancel()
            try:
                count = folders.apply(plan)
                messagebox.showinfo("SmartFile", f"Đã tạo {count} thư mục.", parent=self.win)
            except Exception as exc:
                self.error(exc)
            self.reload()
        button(pop, "Xác nhận tạo", confirm).pack(side="right")
        button(pop, "Hủy", cancel, WHITE, INK).pack(side="right")
        pop.protocol("WM_DELETE_WINDOW", cancel)
        pop.bind("<Escape>", lambda e: cancel())
        pop.grab_set()

    def close(self, event=None):
        if (self.items == self.saved and not self.pending()) or messagebox.askyesno("Đóng", "Bỏ thay đổi chưa lưu trong bản nháp?", parent=self.win):
            self.win.destroy()
