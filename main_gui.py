"""
main_gui.py
===========
Tkinter GUI – Facial Recognition Attendance System
----------------------------------------------------
Features:
  • Admin login (username: admin / password: admin123)
  • Dashboard with buttons for all core modules
  • Real-time attendance table viewer
  • Export attendance to Excel (.xlsx)
  • Status bar with live feedback

Usage:
    python main_gui.py
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import subprocess
import threading
import os
import csv
import sys
from datetime import datetime

# ─────────────────────────────────────────────
# Admin credentials (change these as needed)
# ─────────────────────────────────────────────
ADMIN_USER     = "admin"
ADMIN_PASS     = "admin123"
ATTENDANCE_CSV = "attendance.csv"

# ─────────────────────────────────────────────
# Colour palette
# ─────────────────────────────────────────────
BG_DARK    = "#0d1117"
BG_PANEL   = "#161b22"
BG_CARD    = "#21262d"
ACCENT     = "#238636"
ACCENT2    = "#1f6feb"
DANGER     = "#da3633"
WARN       = "#d29922"
TEXT_MAIN  = "#f0f6fc"
TEXT_SUB   = "#8b949e"
BTN_HOVER  = "#2ea043"
BORDER     = "#30363d"


# ═══════════════════════════════════════════════════════════════
#  LOGIN WINDOW
# ═══════════════════════════════════════════════════════════════
class LoginWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Admin Login – Attendance System")
        self.root.geometry("400x480")
        self.root.configure(bg=BG_DARK)
        self.root.resizable(False, False)
        self._center_window(400, 480)
        self._build_ui()

    def _center_window(self, w, h):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x  = (sw - w) // 2
        y  = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _build_ui(self):
        # Header
        header = tk.Frame(self.root, bg=BG_DARK)
        header.pack(pady=(40, 10))

        tk.Label(header, text="🎓", font=("Segoe UI Emoji", 48), bg=BG_DARK).pack()
        tk.Label(header, text="Attendance System",
                 font=("Segoe UI Semibold", 20), bg=BG_DARK, fg=TEXT_MAIN).pack()
        tk.Label(header, text="Admin Login",
                 font=("Segoe UI", 12), bg=BG_DARK, fg=TEXT_SUB).pack(pady=(4, 0))

        # Card
        card = tk.Frame(self.root, bg=BG_PANEL, highlightbackground=BORDER,
                        highlightthickness=1, padx=30, pady=30)
        card.pack(pady=24, padx=40, fill="x")

        # Username
        tk.Label(card, text="Username", font=("Segoe UI", 10),
                 bg=BG_PANEL, fg=TEXT_SUB).pack(anchor="w")
        self.user_entry = tk.Entry(card, font=("Segoe UI", 12),
                                   bg=BG_CARD, fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                                   relief="flat", bd=0, highlightthickness=1,
                                   highlightbackground=BORDER, highlightcolor=ACCENT2)
        self.user_entry.pack(fill="x", ipady=8, pady=(4, 14))

        # Password
        tk.Label(card, text="Password", font=("Segoe UI", 10),
                 bg=BG_PANEL, fg=TEXT_SUB).pack(anchor="w")
        self.pass_entry = tk.Entry(card, show="•", font=("Segoe UI", 12),
                                   bg=BG_CARD, fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                                   relief="flat", bd=0, highlightthickness=1,
                                   highlightbackground=BORDER, highlightcolor=ACCENT2)
        self.pass_entry.pack(fill="x", ipady=8, pady=(4, 0))

        # Login button
        self.login_btn = tk.Button(card, text="Login →",
                                   font=("Segoe UI Semibold", 12),
                                   bg=ACCENT, fg=TEXT_MAIN, activebackground=BTN_HOVER,
                                   activeforeground=TEXT_MAIN, relief="flat", bd=0,
                                   cursor="hand2", command=self._authenticate)
        self.login_btn.pack(fill="x", pady=(20, 0), ipady=10)

        # Status label
        self.status_lbl = tk.Label(card, text="", font=("Segoe UI", 10),
                                   bg=BG_PANEL, fg=DANGER)
        self.status_lbl.pack(pady=(10, 0))

        # Bindings
        self.user_entry.bind("<Return>", lambda e: self.pass_entry.focus())
        self.pass_entry.bind("<Return>", lambda e: self._authenticate())
        self.user_entry.focus()

    def _authenticate(self):
        username = self.user_entry.get().strip()
        password = self.pass_entry.get().strip()

        if username == ADMIN_USER and password == ADMIN_PASS:
            self.root.destroy()
            # Open main dashboard
            main_root = tk.Tk()
            app = DashboardWindow(main_root)
            main_root.mainloop()
        else:
            self.status_lbl.config(text="❌ Invalid credentials. Try again.")
            self.pass_entry.delete(0, tk.END)


# ═══════════════════════════════════════════════════════════════
#  DASHBOARD WINDOW
# ═══════════════════════════════════════════════════════════════
class DashboardWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Facial Recognition Attendance System")
        self.root.geometry("1000x680")
        self.root.configure(bg=BG_DARK)
        self.root.resizable(True, True)
        self._center_window(1000, 680)
        self._build_ui()
        self._refresh_table()

    def _center_window(self, w, h):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x  = (sw - w) // 2
        y  = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    # ── Build entire UI ──────────────────────────────────────
    def _build_ui(self):
        # ── Top navbar ──────────────────────────────────────
        navbar = tk.Frame(self.root, bg=BG_PANEL, height=56,
                          highlightbackground=BORDER, highlightthickness=1)
        navbar.pack(fill="x", side="top")
        navbar.pack_propagate(False)

        tk.Label(navbar, text="🎓  Facial Recognition Attendance System",
                 font=("Segoe UI Semibold", 14), bg=BG_PANEL, fg=TEXT_MAIN
                 ).pack(side="left", padx=20, pady=14)

        today_str = datetime.now().strftime("%A, %d %B %Y  •  %I:%M %p")
        tk.Label(navbar, text=today_str,
                 font=("Segoe UI", 10), bg=BG_PANEL, fg=TEXT_SUB
                 ).pack(side="right", padx=20)

        # ── Main body: sidebar + content ────────────────────
        body = tk.Frame(self.root, bg=BG_DARK)
        body.pack(fill="both", expand=True)

        # Sidebar
        sidebar = tk.Frame(body, bg=BG_PANEL, width=220,
                           highlightbackground=BORDER, highlightthickness=1)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="ACTIONS", font=("Segoe UI Semibold", 9),
                 bg=BG_PANEL, fg=TEXT_SUB).pack(anchor="w", padx=16, pady=(24, 8))

        buttons = [
            ("📷  Capture Faces",    ACCENT2,  self._run_capture),
            ("🧠  Train Model",       WARN,     self._run_train),
            ("🎥  Start Recognition", ACCENT,   self._run_recognize),
            ("🔄  Refresh Table",     "#6e7681", self._refresh_table),
            ("📤  Export to Excel",   "#8957e5", self._export_excel),
        ]

        self.sidebar_btns = []
        for label, color, cmd in buttons:
            btn = tk.Button(sidebar, text=label,
                            font=("Segoe UI", 11), bg=color, fg=TEXT_MAIN,
                            activebackground=color, activeforeground=TEXT_MAIN,
                            relief="flat", bd=0, cursor="hand2",
                            anchor="w", padx=16, pady=10,
                            command=cmd)
            btn.pack(fill="x", padx=12, pady=4)
            self.sidebar_btns.append(btn)

        # Logout button at bottom of sidebar
        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill="x", pady=(20, 0))
        tk.Button(sidebar, text="🚪  Logout",
                  font=("Segoe UI", 11), bg=BG_PANEL, fg=DANGER,
                  activebackground=BG_CARD, activeforeground=DANGER,
                  relief="flat", bd=0, cursor="hand2",
                  anchor="w", padx=16, pady=10,
                  command=self._logout).pack(fill="x", padx=12, pady=8)

        # ── Right Panel ─────────────────────────────────────
        right = tk.Frame(body, bg=BG_DARK)
        right.pack(side="left", fill="both", expand=True, padx=16, pady=16)

        # Stats row
        stats_row = tk.Frame(right, bg=BG_DARK)
        stats_row.pack(fill="x", pady=(0, 12))

        self.stat_vars = {
            "total":   tk.StringVar(value="–"),
            "today":   tk.StringVar(value="–"),
            "students": tk.StringVar(value="–"),
        }
        stat_items = [
            ("Total Records",     self.stat_vars["total"],   ACCENT2),
            ("Present Today",     self.stat_vars["today"],   ACCENT),
            ("Registered IDs",    self.stat_vars["students"], WARN),
        ]
        for title, var, color in stat_items:
            card = tk.Frame(stats_row, bg=BG_PANEL, highlightbackground=color,
                            highlightthickness=2, padx=16, pady=12)
            card.pack(side="left", fill="x", expand=True, padx=6)
            tk.Label(card, textvariable=var, font=("Segoe UI Semibold", 28),
                     bg=BG_PANEL, fg=color).pack()
            tk.Label(card, text=title, font=("Segoe UI", 10),
                     bg=BG_PANEL, fg=TEXT_SUB).pack()

        # Attendance table
        table_frame = tk.Frame(right, bg=BG_PANEL, highlightbackground=BORDER,
                               highlightthickness=1)
        table_frame.pack(fill="both", expand=True)

        tk.Label(table_frame, text="📋  Attendance Log",
                 font=("Segoe UI Semibold", 12), bg=BG_PANEL, fg=TEXT_MAIN,
                 anchor="w").pack(fill="x", padx=16, pady=(12, 6))

        # Treeview
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Custom.Treeview",
                         background=BG_CARD, foreground=TEXT_MAIN,
                         fieldbackground=BG_CARD, rowheight=32,
                         borderwidth=0, font=("Segoe UI", 10))
        style.configure("Custom.Treeview.Heading",
                         background=BG_PANEL, foreground=TEXT_SUB,
                         font=("Segoe UI Semibold", 10), borderwidth=0, relief="flat")
        style.map("Custom.Treeview", background=[("selected", ACCENT2)])

        cols = ("Name", "ID", "Date", "Time")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings",
                                  style="Custom.Treeview", selectmode="browse")
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, anchor="center", width=160)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y", padx=(0, 4))
        self.tree.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Status bar
        self.status_var = tk.StringVar(value="Ready.")
        status_bar = tk.Frame(self.root, bg=BG_PANEL, height=28,
                              highlightbackground=BORDER, highlightthickness=1)
        status_bar.pack(fill="x", side="bottom")
        status_bar.pack_propagate(False)
        tk.Label(status_bar, textvariable=self.status_var,
                 font=("Segoe UI", 9), bg=BG_PANEL, fg=TEXT_SUB).pack(side="left", padx=12, pady=5)

    # ── Data helpers ────────────────────────────────────────
    def _refresh_table(self):
        """Reload attendance.csv into the Treeview and update stats."""
        for row in self.tree.get_children():
            self.tree.delete(row)

        rows = []
        today = datetime.now().strftime("%Y-%m-%d")
        today_set = set()

        if os.path.exists(ATTENDANCE_CSV):
            with open(ATTENDANCE_CSV, "r", newline="") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    rows.append(r)
                    if r.get("Date") == today:
                        today_set.add(r.get("Name", ""))

        # Populate treeview (newest first)
        tag = "odd"
        for r in reversed(rows):
            self.tree.insert("", "end",
                             values=(r.get("Name", ""), r.get("ID", ""),
                                     r.get("Date", ""), r.get("Time", "")),
                             tags=(tag,))
            tag = "even" if tag == "odd" else "odd"

        self.tree.tag_configure("odd",  background=BG_CARD)
        self.tree.tag_configure("even", background=BG_PANEL)

        # Update stat cards
        registered = self._count_registered()
        self.stat_vars["total"].set(str(len(rows)))
        self.stat_vars["today"].set(str(len(today_set)))
        self.stat_vars["students"].set(str(registered))
        self._set_status(f"Table refreshed — {len(rows)} record(s) total.")

    def _count_registered(self) -> int:
        names_path = os.path.join("trainer", "names.json")
        if not os.path.exists(names_path):
            return 0
        import json
        with open(names_path, "r") as f:
            return len(json.load(f))

    def _set_status(self, msg: str):
        self.status_var.set(f"  {msg}")
        self.root.update_idletasks()

    # ── Module launchers ────────────────────────────────────
    def _run_script(self, script: str, label: str):
        """Run a Python script in a background thread."""
        self._set_status(f"Launching {label} ...")
        def _worker():
            try:
                subprocess.run([sys.executable, script], check=True)
                self.root.after(500, lambda: self._set_status(f"{label} finished."))
                self.root.after(600, self._refresh_table)
            except subprocess.CalledProcessError as e:
                self.root.after(0, lambda: messagebox.showerror(
                    "Error", f"{label} exited with error:\n{e}"))
                self.root.after(0, lambda: self._set_status(f"{label} failed."))
            except FileNotFoundError:
                self.root.after(0, lambda: messagebox.showerror(
                    "Not Found", f"Script '{script}' not found."))
        threading.Thread(target=_worker, daemon=True).start()

    def _run_capture(self):
        self._run_script("capture_faces.py", "Face Capture")

    def _run_train(self):
        if not os.path.exists("dataset") or not os.listdir("dataset"):
            messagebox.showwarning("No Dataset",
                                   "No face images found in 'dataset/'.\n"
                                   "Please capture faces first.")
            return
        self._run_script("train_model.py", "Model Training")

    def _run_recognize(self):
        if not os.path.exists(os.path.join("trainer", "trainer.yml")):
            messagebox.showwarning("Model Missing",
                                   "Trained model not found.\n"
                                   "Please train the model first.")
            return
        self._run_script("recognize_attendance.py", "Recognition")

    def _export_excel(self):
        """Export attendance.csv to an Excel file."""
        if not os.path.exists(ATTENDANCE_CSV):
            messagebox.showinfo("No Data", "No attendance records found yet.")
            return
        try:
            import pandas as pd
            df = pd.read_csv(ATTENDANCE_CSV)
            export_path = "attendance_report.xlsx"
            df.to_excel(export_path, index=False)
            self._set_status(f"Exported to '{export_path}' successfully.")
            messagebox.showinfo("Export Successful",
                                f"Attendance exported to:\n{os.path.abspath(export_path)}")
        except ImportError:
            messagebox.showerror("Missing Library",
                                 "pandas / openpyxl not installed.\n"
                                 "Run: pip install pandas openpyxl")
        except Exception as e:
            messagebox.showerror("Export Error", str(e))

    def _logout(self):
        self.root.destroy()
        root = tk.Tk()
        LoginWindow(root)
        root.mainloop()


# ═══════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    root = tk.Tk()
    app  = LoginWindow(root)
    root.mainloop()
