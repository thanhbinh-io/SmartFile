"""Cửa sổ duyệt bản trùng. Chỉ luồng chính cập nhật Tk."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from queue import Queue, Empty
from threading import Thread
from difflib import unified_diff
from textwrap import wrap
from .. import duplicates as dup, folders
from . import library
from .app import button, label, BG, WHITE, INK, MUTED, ACCENT, NAV


class Review:
    def __init__(self, app):
        self.app, self.root = app, app.root
        self.result = None
        self.running = False
        w = self.win = tk.Toplevel(app.win, bg=BG, padx=20, pady=16)
        w._job_owner = self
        w.title("SmartFile   •   Kiểm tra trùng lặp")
        w.geometry(f"{min(1080,w.winfo_screenwidth()-50)}x{min(704,w.winfo_screenheight()-90)}")
        w.minsize(850, 510)
        w.transient(app.win)
        w.grab_set()
        w.protocol("WM_DELETE_WINDOW", self.close)
        w.bind("<Escape>", self.close)
        header = tk.Frame(w, bg=BG)
        header.pack(fill="x")
        label(header,"Kiểm tra trùng lặp",18,INK,True).pack(side="left")
        button(header,"Kiểm tra lại",self.scan).pack(side="right")
        button(header,"Xuất CSV",self.export,"#dcebe9",ACCENT).pack(side="right",padx=8)
        label(w,str(self.root),color=MUTED).pack(fill="x",pady=(2,12))
        self.status = label(w,"",11,ACCENT,True)
        self.status.pack(fill="x",pady=(0,10))
        nav = tk.Frame(w,bg=BG)
        nav.pack(fill="x",pady=(0,8))
        self.tabs = []
        for i, title in enumerate(("Trùng hoàn toàn","Gần giống","Bỏ qua")):
            b = button(nav,title,lambda k=i:self.show(k))
            b.pack(side="left",padx=(0,5))
            self.tabs.append(b)
        self.threshold = ttk.Combobox(nav,values=["50%","65%","80%","90%"],width=6,state="readonly")
        self.threshold.current(1)
        self.threshold.pack(side="right")
        self.threshold.bind("<<ComboboxSelected>>",lambda e:self.scan())
        label(nav,"Ngưỡng gần giống  ",color=MUTED).pack(side="right")
        self.footer = tk.Frame(w,bg=BG)
        self.footer.pack(side="bottom",fill="x",pady=(8,0))
        self.note = label(w,color=MUTED,wraplength=815,justify="left")
        self.note.pack(side="bottom",fill="x",pady=(8,0))
        box = tk.Frame(w,bg=WHITE)
        box.pack(fill="both",expand=True)
        self.tree = ttk.Treeview(box,columns=("a","b","c"),show="headings",selectmode="extended")
        scroll = ttk.Scrollbar(box,command=self.tree.yview)
        scroll.pack(side="right",fill="y")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(fill="both",expand=True)
        self.tree.bind("<Double-1>",lambda e:self.inspect())
        self.tree.tag_configure("even",background="#f4f9fa")
        self.mode = 0
        self.scan()

    def run(self, task, moving=False):
        if self.running:
            return
        self.running = True
        self.threshold.configure(state="disabled")
        self.status.configure(text="Đang chuyển…" if moving else "Đang so sánh các tệp trong chỉ mục…")
        q = Queue()
        def worker():
            try:
                with self.app.lock:
                    value = task()
                q.put((value,None))
            except Exception as exc:
                q.put((None,str(exc) or type(exc).__name__))
        def poll():
            try:
                value,error = q.get_nowait()
            except Empty:
                self.win.after(75,poll)
                return
            self.running = False
            self.threshold.configure(state="readonly")
            if error:
                self.status.configure(text="Hãy kiểm tra thư viện rồi thử lại.")
                messagebox.showerror("SmartFile",error,parent=self.win)
            if moving:
                if not error:
                    messagebox.showinfo("Đã chuyển",f"{len(value)} tệp. Bản sao vẫn nằm trong thư viện nên vẫn được đếm. Hoàn tác từng tệp trong Trợ lý AI → Lịch sử di chuyển.",parent=self.win)
                self.app.refresh()
                self.scan()
            elif not error:
                self.result,self.dirs = value
                self.show(self.mode)
        Thread(target=worker,daemon=False).start()
        self.win.after(75,poll)

    def scan(self):
        if self.running:
            return
        threshold = int(self.threshold.get()[:-1])/100
        self.result = None
        self.tree.delete(*self.tree.get_children())
        self.run(lambda:(dup.scan(self.root,threshold),
                         [p for p in folders.ordered(folders.load(self.root))
                          if folders.inspect(self.root,p)=="exists"]))

    def show(self, mode):
        r = self.result
        if self.running or not r:
            return
        self.mode = mode
        for i,b in enumerate(self.tabs):
            b.configure(bg=NAV if i==mode else self.app.paper,fg=WHITE if i==mode else self.app.ink)
        for child in self.footer.winfo_children():
            child.destroy()
        self.status.configure(text=f"{r.checked} mục  ·  {len(r.groups)} nhóm trùng  ·  "
                              f"{library.size(r.extra_bytes)} bản dư  ·  {len(r.pairs)} cặp gần giống  ·  {len(r.errors)} bỏ qua")
        self.tree.delete(*self.tree.get_children())
        heads = [("Nhóm","Đường dẫn trong thư viện","Dung lượng"),
                 ("Độ giống","Tài liệu A","Tài liệu B"),("Trạng thái","Đường dẫn","Lý do")][mode]
        for col,title,width in zip("abc",heads,(100,460,155 if not mode else 350)):
            self.tree.heading(col,text=title,anchor="w")
            self.tree.column(col,width=width,stretch=col!="a",minwidth=80)
        self.rows = {}
        def add(values, item, n):
            key = self.tree.insert("","end",values=values,tags=("even" if n%2==0 else "odd",))
            self.rows[key] = item
        if mode==0:
            for n,g in enumerate(r.groups,1):
                for f in g:
                    add((f"#{n:02}",f.rel,library.size(f.size)),f,n)
            note = "Ctrl + nhấp để chọn nhiều bản cần chuyển. Giữ lại ít nhất một tệp mỗi nhóm. Chuyển tệp không giải phóng dung lượng."
            button(self.footer,"Xem lại và chuyển",self.move).pack(side="right")
            self.dest = ttk.Combobox(self.footer,values=self.dirs,state="readonly",width=28)
            self.dest.pack(side="right",padx=8)
            label(self.footer,"Chuyển đến").pack(side="right")
            if not self.dirs:
                note = "Hãy lưu và tạo thư mục đích ở Cấu trúc lưu trữ trước khi chuyển."
            button(self.footer,"Mở thư mục",self.inspect,NAV).pack(side="left")
        elif mode==1:
            for n,(score,a,b) in enumerate(r.pairs):
                add((f"{score:.1%}",a.rel,b.rel),(a,b),n)
            note = f"So sánh cụm 3 từ trên {r.compared} văn bản. Chỉ dùng phần đầu. " + ("Đã giới hạn 200 văn bản." if r.limited else "")
            button(self.footer,"Xem khác biệt",self.inspect).pack(side="left")
        else:
            for n,(path,error) in enumerate(r.errors):
                add(("Bỏ qua",path,error),None,n)
            note = "Quét lại ở cửa sổ chính sau khi cập nhật tài liệu."
        self.note.configure(text=note if self.rows else "Không có kết quả ở mục này. "+note)

    def inspect(self):
        if self.running or not self.result or not self.tree.selection() or self.mode==2:
            return
        item = self.rows[self.tree.selection()[0]]
        if not self.mode:
            try:
                library.launch(item,folder=True)
            except Exception as exc:
                messagebox.showerror("Mở thư mục",str(exc),parent=self.win)
            return
        a,b = item
        def lines(f):
            return wrap(" ".join(f.text.split()),90)
        diff = list(unified_diff(lines(a),lines(b),fromfile=a.rel,tofile=b.rel,lineterm=""))
        from tkinter.scrolledtext import ScrolledText
        pop = tk.Toplevel(self.win,bg=BG)
        pop.title("Đối chiếu văn bản trong chỉ mục")
        pop.transient(self.win)
        label(pop,f"A   {a.rel}\nB   {b.rel}",bold=True,justify="left",wraplength=740).pack(anchor="w",padx=12,pady=10)
        view = ScrolledText(pop,bg=BG,fg=INK,width=90,height=24,wrap="word",padx=12,pady=10)
        view.pack(fill="both",expand=True)
        view.tag_configure("+",foreground=ACCENT)
        view.tag_configure("-",foreground="#9a3f32")
        for line in diff or ["Phần văn bản chuẩn hóa giống nhau. Kiểm tra định dạng và nội dung còn lại ở bản gốc."]:
            view.insert("end",line+"\n",line[:1])
        view.configure(state="disabled")

    def move(self):
        if self.running or not self.result:
            return
        ids = [self.rows[k].id for k in self.tree.selection()]
        if len(ids)>10:
            messagebox.showwarning("Duyệt tệp","Chọn tối đa 10 tệp mỗi lần.",parent=self.win)
            return
        try:
            actions = dup.plan(self.result,ids,self.dest.get())
        except Exception as exc:
            messagebox.showwarning("Kiểm tra lựa chọn",str(exc),parent=self.win)
            return
        msg = "\n\n".join(f"{p.old} → {p.new}\nGiữ tại chỗ: {k.rel}" for p,k in actions)
        if messagebox.askyesno("Chuyển bản trùng",msg+"\n\nChuyển từng tệp? Nếu gặp lỗi, các tệp đã chuyển vẫn ở đích.",
                               default="no",parent=self.win):
            self.run(lambda:dup.execute(actions),True)

    def export(self):
        if self.running or not self.result:
            return
        path = filedialog.asksaveasfilename(parent=self.win,defaultextension=".csv",initialfile="SmartFile_duplicates.csv",confirmoverwrite=False)
        if path:
            try:
                dup.export(self.result,path)
                self.note.configure(text="Đã lưu "+path)
            except FileExistsError:
                messagebox.showwarning("CSV","Chọn tên tệp mới để tránh ghi đè.",parent=self.win)
            except OSError as exc:
                messagebox.showerror("CSV",str(exc),parent=self.win)

    def close(self,event=None):
        if not self.running:
            self.win.destroy()
