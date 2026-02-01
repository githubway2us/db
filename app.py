import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from core.engine import MigrationEngine
from core.logger import MigrationLogger
from core.adapter import SQLiteAdapter


class MigrationApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Enterprise DB Migration Tool")
        self.geometry("900x600")
        self.configure(bg="#f4f6f9")

        self.src_db = None
        self.dst_db = None
        self.table_vars = {}

        self._build_ui()

    # ================= UI =================
    def _build_ui(self):
        self._header()
        self._file_select()
        self._table_list()
        self._controls()
        self._progress()

    def _header(self):
        tk.Label(
            self,
            text="Enterprise SQLite Migration Tool",
            font=("Segoe UI", 18, "bold"),
            bg="#f4f6f9"
        ).pack(pady=10)

    def _file_select(self):
        f = tk.Frame(self, bg="#f4f6f9")
        f.pack(fill="x", padx=20)

        tk.Button(f, text="เลือก DB ต้นทาง", command=self.select_src).pack(side="left")
        self.src_label = tk.Label(f, text="ยังไม่เลือก", bg="#f4f6f9")
        self.src_label.pack(side="left", padx=10)

        tk.Button(f, text="เลือก DB ปลายทาง", command=self.select_dst).pack(side="left", padx=20)
        self.dst_label = tk.Label(f, text="ยังไม่เลือก", bg="#f4f6f9")
        self.dst_label.pack(side="left", padx=10)

    def _table_list(self):
        self.frame = tk.Frame(self, bg="white", bd=1, relief="solid")
        self.frame.pack(fill="both", expand=True, padx=20, pady=10)

        self.canvas = tk.Canvas(self.frame, bg="white")
        self.scroll = ttk.Scrollbar(self.frame, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg="white")

        self.inner.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scroll.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll.pack(side="right", fill="y")

    def _controls(self):
        f = tk.Frame(self, bg="#f4f6f9")
        f.pack(pady=10)

        tk.Button(f, text="Auto Match", command=self.auto_match).pack(side="left", padx=10)
        tk.Button(f, text="Start Migration", command=self.start_migration).pack(side="left", padx=10)

    def _progress(self):
        self.progress = ttk.Progressbar(self, length=500, mode="determinate")
        self.progress.pack(pady=5)

    # ================= Actions =================
    def select_src(self):
        path = filedialog.askopenfilename(filetypes=[("SQLite DB", "*.db *.sqlite")])
        if path:
            self.src_db = path
            self.src_label.config(text=path.split("/")[-1])
            self.refresh_tables()

    def select_dst(self):
        path = filedialog.askopenfilename(filetypes=[("SQLite DB", "*.db *.sqlite")])
        if path:
            self.dst_db = path
            self.dst_label.config(text=path.split("/")[-1])
            self.refresh_tables()

    def refresh_tables(self):
        for w in self.inner.winfo_children():
            w.destroy()
        self.table_vars.clear()

        if not self.src_db or not self.dst_db:
            return

        src = SQLiteAdapter(self.src_db)
        dst_tables = set(SQLiteAdapter(self.dst_db).tables())

        for table in src.tables():
            var = tk.BooleanVar()
            label = f"{table}  →  {'OK' if table in dst_tables else 'CREATE'}"

            chk = tk.Checkbutton(
                self.inner,
                text=label,
                variable=var,
                bg="white",
                anchor="w"
            )
            chk.pack(fill="x", padx=10, pady=3)

            self.table_vars[table] = var

        src.close()

    def auto_match(self):
        dst_tables = set(SQLiteAdapter(self.dst_db).tables())
        for table, var in self.table_vars.items():
            if table in dst_tables:
                var.set(True)

    def start_migration(self):
        selected = [t for t, v in self.table_vars.items() if v.get()]
        if not selected:
            messagebox.showwarning("แจ้งเตือน", "ยังไม่ได้เลือกตาราง")
            return

        logger = MigrationLogger()
        engine = MigrationEngine(self.src_db, self.dst_db, logger)

        self.progress["maximum"] = len(selected)
        self.progress["value"] = 0

        ok = 0

        for table in selected:
            try:
                engine.migrate_table(
                    table=table,
                    mode="replace",
                    dry_run=False
                )
                ok += 1
            except Exception as e:
                messagebox.showerror("Migration Error", f"{table}\n{str(e)}")

            self.progress["value"] += 1
            self.update_idletasks()

        engine.close()
        logger.close()  # เพิ่มบรรทัดนี้เพื่อให้ log เขียนลงไฟล์ครบ
        messagebox.showinfo("เสร็จสิ้น", f"สำเร็จ {ok}/{len(selected)} ตาราง")


if __name__ == "__main__":
    MigrationApp().mainloop()