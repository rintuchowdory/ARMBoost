import customtkinter as ctk
import psutil
import threading
import subprocess
import os
import time
import winreg
import shutil
import tempfile
from datetime import datetime

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

ACCENT   = "#00C896"
ACCENT2  = "#0094FF"
DANGER   = "#FF4D4D"
WARN     = "#FFA500"
BG_DARK  = "#0D0D0F"
BG_CARD  = "#141418"
BG_INPUT = "#1C1C22"
BORDER   = "#2A2A35"
TEXT_PRI = "#F0F0F5"
TEXT_SEC = "#7A7A90"

class ArmBoost(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("ARM Boost  —  System Optimizer")
        self.geometry("960x680")
        self.minsize(860, 600)
        self.configure(fg_color=BG_DARK)

        self._build_layout()
        self._start_monitor()

    # ── Layout ─────────────────────────────────────────────────────────────
    def _build_layout(self):
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main()

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=220, fg_color=BG_CARD,
                               corner_radius=0, border_width=1,
                               border_color=BORDER)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(10, weight=1)

        # Logo
        logo = ctk.CTkLabel(sidebar, text="⚡ ARM Boost",
                             font=ctk.CTkFont("Courier New", 18, "bold"),
                             text_color=ACCENT)
        logo.grid(row=0, column=0, padx=20, pady=(24, 4), sticky="w")

        sub = ctk.CTkLabel(sidebar, text="ARM64 Optimizer for Windows 11",
                           font=ctk.CTkFont(size=10), text_color=TEXT_SEC)
        sub.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="w")

        sep = ctk.CTkFrame(sidebar, height=1, fg_color=BORDER, corner_radius=0)
        sep.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 12))

        # Nav buttons
        nav_items = [
            ("🏠  Dashboard",     self._show_dashboard),
            ("🧹  Clean Temp",    self._run_clean_temp),
            ("🚀  Startup Apps",  self._show_startup),
            ("🐧  WSL2 & Docker", self._run_wsl_clean),
            ("💾  Compact VHDX",  self._run_compact_vhdx),
        ]
        self._nav_buttons = []
        for i, (label, cmd) in enumerate(nav_items):
            btn = ctk.CTkButton(
                sidebar, text=label, anchor="w",
                font=ctk.CTkFont(size=13),
                fg_color="transparent",
                hover_color=BG_INPUT,
                text_color=TEXT_PRI,
                border_width=0,
                height=40,
                corner_radius=8,
                command=cmd
            )
            btn.grid(row=3 + i, column=0, padx=10, pady=2, sticky="ew")
            self._nav_buttons.append(btn)

        # Bottom: system info
        self._cpu_label  = ctk.CTkLabel(sidebar, text="CPU:  —",
                                         font=ctk.CTkFont("Courier New", 11),
                                         text_color=TEXT_SEC)
        self._ram_label  = ctk.CTkLabel(sidebar, text="RAM:  —",
                                         font=ctk.CTkFont("Courier New", 11),
                                         text_color=TEXT_SEC)
        self._disk_label = ctk.CTkLabel(sidebar, text="Disk: —",
                                         font=ctk.CTkFont("Courier New", 11),
                                         text_color=TEXT_SEC)

        sep2 = ctk.CTkFrame(sidebar, height=1, fg_color=BORDER, corner_radius=0)
        sep2.grid(row=10, column=0, sticky="ew", padx=12, pady=(0, 8))
        self._cpu_label.grid (row=11, column=0, padx=20, pady=1, sticky="w")
        self._ram_label.grid (row=12, column=0, padx=20, pady=1, sticky="w")
        self._disk_label.grid(row=13, column=0, padx=20, pady=(1, 20), sticky="w")

    def _build_main(self):
        self._main = ctk.CTkFrame(self, fg_color=BG_DARK, corner_radius=0)
        self._main.grid(row=0, column=1, sticky="nsew", padx=0)
        self._main.grid_rowconfigure(1, weight=1)
        self._main.grid_columnconfigure(0, weight=1)

        # Top bar
        topbar = ctk.CTkFrame(self._main, fg_color=BG_CARD, height=56,
                               corner_radius=0, border_width=1,
                               border_color=BORDER)
        topbar.grid(row=0, column=0, sticky="ew")
        topbar.grid_propagate(False)

        self._page_title = ctk.CTkLabel(topbar, text="Dashboard",
                                         font=ctk.CTkFont(size=16, weight="bold"),
                                         text_color=TEXT_PRI)
        self._page_title.place(x=24, rely=0.5, anchor="w")

        self._status_dot = ctk.CTkLabel(topbar, text="● READY",
                                         font=ctk.CTkFont("Courier New", 11),
                                         text_color=ACCENT)
        self._status_dot.place(relx=1.0, x=-24, rely=0.5, anchor="e")

        # Content area (scrollable)
        self._content = ctk.CTkScrollableFrame(
            self._main, fg_color=BG_DARK, corner_radius=0,
            scrollbar_button_color=BORDER,
            scrollbar_button_hover_color=TEXT_SEC
        )
        self._content.grid(row=1, column=0, sticky="nsew")
        self._content.grid_columnconfigure(0, weight=1)

        # Log panel
        log_frame = ctk.CTkFrame(self._main, fg_color=BG_CARD, height=180,
                                  corner_radius=0, border_width=1,
                                  border_color=BORDER)
        log_frame.grid(row=2, column=0, sticky="ew")
        log_frame.grid_propagate(False)
        log_frame.grid_rowconfigure(1, weight=1)
        log_frame.grid_columnconfigure(0, weight=1)

        log_hdr = ctk.CTkFrame(log_frame, fg_color=BG_INPUT, height=28,
                                corner_radius=0)
        log_hdr.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(log_hdr, text="  ACTIVITY LOG",
                     font=ctk.CTkFont("Courier New", 10, "bold"),
                     text_color=ACCENT).place(x=0, rely=0.5, anchor="w")

        self._log = ctk.CTkTextbox(
            log_frame, font=ctk.CTkFont("Courier New", 11),
            fg_color=BG_CARD, text_color=TEXT_SEC,
            border_width=0, corner_radius=0,
            state="disabled"
        )
        self._log.grid(row=1, column=0, sticky="nsew", padx=8, pady=4)

        self._show_dashboard()

    # ── Dashboard page ──────────────────────────────────────────────────────
    def _show_dashboard(self):
        self._set_title("Dashboard")
        self._clear_content()
        c = self._content

        # Stat cards row
        cards_frame = ctk.CTkFrame(c, fg_color="transparent")
        cards_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 0))
        cards_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self._ram_card  = self._stat_card(cards_frame, "RAM Used",  "—", 0, ACCENT2)
        self._disk_card = self._stat_card(cards_frame, "C: Used",   "—", 1, WARN)
        self._cpu_card  = self._stat_card(cards_frame, "CPU",       "—", 2, ACCENT)
        self._temp_card = self._stat_card(cards_frame, "Processes", "—", 3, TEXT_SEC)

        # RAM bar
        ram_section = self._section(c, "Memory", row=1)
        self._ram_bar = self._progress_row(ram_section, "RAM", 0, ACCENT2)

        # Disk bar
        disk_section = self._section(c, "Storage (C:)", row=2)
        self._disk_bar = self._progress_row(disk_section, "C: Drive", 0, WARN)

        # Quick actions
        qa_section = self._section(c, "Quick Actions", row=3)
        qa_grid = ctk.CTkFrame(qa_section, fg_color="transparent")
        qa_grid.pack(fill="x", padx=0, pady=(8, 0))
        qa_grid.grid_columnconfigure((0, 1, 2), weight=1)

        actions = [
            ("🧹  Clean Temp Files",    ACCENT,  self._run_clean_temp),
            ("🐧  Optimize WSL2",       ACCENT2, self._run_wsl_clean),
            ("💾  Compact VHDX",        WARN,    self._run_compact_vhdx),
        ]
        for col, (label, color, cmd) in enumerate(actions):
            btn = ctk.CTkButton(
                qa_grid, text=label, height=44,
                fg_color=BG_INPUT, hover_color=BORDER,
                text_color=color, border_width=1,
                border_color=color, corner_radius=8,
                font=ctk.CTkFont(size=13, weight="bold"),
                command=cmd
            )
            btn.grid(row=0, column=col, padx=6, pady=4, sticky="ew")

        self._dashboard_active = True
        self._refresh_dashboard()

    def _stat_card(self, parent, label, value, col, color):
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=10,
                             border_width=1, border_color=BORDER)
        card.grid(row=0, column=col, padx=6, pady=4, sticky="ew")
        ctk.CTkLabel(card, text=label, font=ctk.CTkFont(size=11),
                     text_color=TEXT_SEC).pack(anchor="w", padx=14, pady=(12, 2))
        val_lbl = ctk.CTkLabel(card, text=value,
                                font=ctk.CTkFont("Courier New", 22, "bold"),
                                text_color=color)
        val_lbl.pack(anchor="w", padx=14, pady=(0, 12))
        return val_lbl

    def _section(self, parent, title, row):
        f = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=10,
                          border_width=1, border_color=BORDER)
        f.grid(row=row, column=0, sticky="ew", padx=20, pady=(12, 0))
        ctk.CTkLabel(f, text=title,
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=TEXT_SEC).pack(anchor="w", padx=16, pady=(12, 4))
        sep = ctk.CTkFrame(f, height=1, fg_color=BORDER, corner_radius=0)
        sep.pack(fill="x", padx=16)
        return f

    def _progress_row(self, parent, label, value, color):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=8)
        ctk.CTkLabel(row, text=label, font=ctk.CTkFont(size=12),
                     text_color=TEXT_PRI, width=80, anchor="w").pack(side="left")
        bar = ctk.CTkProgressBar(row, height=10, corner_radius=5,
                                  progress_color=color, fg_color=BG_INPUT)
        bar.set(value)
        bar.pack(side="left", fill="x", expand=True, padx=10)
        pct = ctk.CTkLabel(row, text="0%", font=ctk.CTkFont("Courier New", 11),
                            text_color=TEXT_SEC, width=44, anchor="e")
        pct.pack(side="left")
        return bar, pct

    def _refresh_dashboard(self):
        if not getattr(self, "_dashboard_active", False):
            return
        try:
            ram   = psutil.virtual_memory()
            disk  = psutil.disk_usage("C:\\")
            cpu   = psutil.cpu_percent(interval=None)
            procs = len(psutil.pids())

            ram_pct  = ram.percent / 100
            disk_pct = disk.percent / 100

            self._ram_card.configure( text=f"{ram.percent:.0f}%")
            self._disk_card.configure(text=f"{disk.percent:.0f}%")
            self._cpu_card.configure( text=f"{cpu:.0f}%")
            self._temp_card.configure(text=str(procs))

            bar, pct = self._ram_bar
            bar.set(ram_pct)
            pct.configure(text=f"{ram.percent:.0f}%",
                           text_color=DANGER if ram.percent > 80 else TEXT_SEC)

            bar2, pct2 = self._disk_bar
            bar2.set(disk_pct)
            pct2.configure(text=f"{disk.percent:.0f}%",
                            text_color=DANGER if disk.percent > 85 else TEXT_SEC)

            # Sidebar labels
            used_gb  = ram.used  / 1e9
            total_gb = ram.total / 1e9
            free_gb  = disk.free / 1e9
            self._ram_label.configure( text=f"RAM:  {used_gb:.1f}/{total_gb:.1f} GB")
            self._disk_label.configure(text=f"Disk: {free_gb:.1f} GB free")
            self._cpu_label.configure( text=f"CPU:  {cpu:.0f}%")
        except Exception:
            pass
        self.after(2000, self._refresh_dashboard)

    # ── Startup manager page ────────────────────────────────────────────────
    def _show_startup(self):
        self._dashboard_active = False
        self._set_title("Startup Apps")
        self._clear_content()
        c = self._content

        info = ctk.CTkLabel(c, text="Disable apps that run at boot to free RAM and speed up startup.",
                             font=ctk.CTkFont(size=12), text_color=TEXT_SEC)
        info.grid(row=0, column=0, sticky="w", padx=24, pady=(20, 8))

        section = ctk.CTkFrame(c, fg_color=BG_CARD, corner_radius=10,
                                border_width=1, border_color=BORDER)
        section.grid(row=1, column=0, sticky="ew", padx=20, pady=4)
        section.grid_columnconfigure(0, weight=1)

        entries = self._get_startup_entries()
        if not entries:
            ctk.CTkLabel(section, text="No startup entries found.",
                         text_color=TEXT_SEC, font=ctk.CTkFont(size=12)
                         ).pack(padx=20, pady=20)
            return

        self._startup_vars = {}
        for i, (name, path) in enumerate(entries):
            row = ctk.CTkFrame(section, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=4)

            var = ctk.BooleanVar(value=True)
            self._startup_vars[name] = (var, path)

            chk = ctk.CTkCheckBox(row, text="", variable=var,
                                   fg_color=ACCENT, hover_color=ACCENT2,
                                   border_color=BORDER, width=20)
            chk.pack(side="left", padx=(4, 8))

            ctk.CTkLabel(row, text=name, font=ctk.CTkFont(size=13, weight="bold"),
                         text_color=TEXT_PRI, anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=path, font=ctk.CTkFont("Courier New", 10),
                         text_color=TEXT_SEC, anchor="w").pack(side="left", padx=12)

            if i < len(entries) - 1:
                ctk.CTkFrame(section, height=1, fg_color=BORDER,
                             corner_radius=0).pack(fill="x", padx=12)

        btn = ctk.CTkButton(c, text="Disable selected at startup",
                             height=40, fg_color=DANGER, hover_color="#CC0000",
                             text_color="white", corner_radius=8,
                             font=ctk.CTkFont(size=13, weight="bold"),
                             command=self._apply_startup_changes)
        btn.grid(row=2, column=0, sticky="ew", padx=20, pady=12)

    def _get_startup_entries(self):
        entries = []
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                  r"Software\Microsoft\Windows\CurrentVersion\Run")
            i = 0
            while True:
                try:
                    name, val, _ = winreg.EnumValue(key, i)
                    entries.append((name, val))
                    i += 1
                except OSError:
                    break
        except Exception as e:
            self._log_msg(f"Could not read startup registry: {e}", color="warn")
        return entries

    def _apply_startup_changes(self):
        def worker():
            self._set_status("WORKING")
            disabled = 0
            try:
                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Run",
                    0, winreg.KEY_ALL_ACCESS)
                for name, (var, path) in self._startup_vars.items():
                    if not var.get():
                        try:
                            winreg.DeleteValue(key, name)
                            self._log_msg(f"Disabled: {name}")
                            disabled += 1
                        except Exception as e:
                            self._log_msg(f"Could not disable {name}: {e}", "warn")
            except Exception as e:
                self._log_msg(f"Registry error: {e}", "error")
            self._log_msg(f"Done — {disabled} startup item(s) disabled.")
            self._set_status("READY")
        threading.Thread(target=worker, daemon=True).start()

    # ── Actions ─────────────────────────────────────────────────────────────
    def _run_clean_temp(self):
        self._dashboard_active = False
        self._set_title("Clean Temp Files")
        self._clear_content()
        c = self._content

        info = ctk.CTkLabel(
            c,
            text="Scans and removes files from Windows temp directories.\nFiles in use are automatically skipped.",
            font=ctk.CTkFont(size=12), text_color=TEXT_SEC, justify="left"
        )
        info.grid(row=0, column=0, sticky="w", padx=24, pady=(20, 16))

        targets = [
            os.environ.get("TEMP", ""),
            os.environ.get("TMP", ""),
            r"C:\Windows\Temp",
        ]
        targets = list(dict.fromkeys([t for t in targets if t]))

        self._clean_result = ctk.CTkLabel(c, text="",
                                           font=ctk.CTkFont("Courier New", 13),
                                           text_color=ACCENT)
        self._clean_result.grid(row=2, column=0, padx=24, pady=8, sticky="w")

        section = ctk.CTkFrame(c, fg_color=BG_CARD, corner_radius=10,
                                border_width=1, border_color=BORDER)
        section.grid(row=1, column=0, sticky="ew", padx=20, pady=4)

        for t in targets:
            try:
                size = sum(
                    os.path.getsize(os.path.join(dp, f))
                    for dp, _, files in os.walk(t)
                    for f in files
                    if not os.path.islink(os.path.join(dp, f))
                )
                size_mb = size / 1e6
            except Exception:
                size_mb = 0

            row = ctk.CTkFrame(section, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=8)
            ctk.CTkLabel(row, text=t, font=ctk.CTkFont("Courier New", 11),
                         text_color=TEXT_PRI, anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=f"{size_mb:.1f} MB",
                         font=ctk.CTkFont("Courier New", 11),
                         text_color=WARN if size_mb > 100 else TEXT_SEC,
                         anchor="e").pack(side="right")

        btn = ctk.CTkButton(c, text="🧹  Clean All Temp Files Now",
                             height=44, fg_color=ACCENT, hover_color="#009070",
                             text_color=BG_DARK, corner_radius=8,
                             font=ctk.CTkFont(size=14, weight="bold"),
                             command=lambda: self._do_clean_temp(targets))
        btn.grid(row=3, column=0, sticky="ew", padx=20, pady=4)

    def _do_clean_temp(self, targets):
        def worker():
            self._set_status("CLEANING...")
            total_freed = 0
            total_files = 0
            for folder in targets:
                self._log_msg(f"Scanning: {folder}")
                freed, count = 0, 0
                try:
                    for entry in os.scandir(folder):
                        try:
                            size = entry.stat().st_size if entry.is_file() else 0
                            if entry.is_dir():
                                shutil.rmtree(entry.path, ignore_errors=True)
                            else:
                                os.remove(entry.path)
                            freed += size
                            count += 1
                        except Exception:
                            pass
                except Exception as e:
                    self._log_msg(f"  Skipped {folder}: {e}", "warn")
                total_freed += freed
                total_files += count
                self._log_msg(f"  Freed {freed/1e6:.1f} MB ({count} items)")

            summary = f"✔ Done — freed {total_freed/1e6:.1f} MB across {total_files} files"
            self._log_msg(summary)
            self.after(0, lambda: self._clean_result.configure(text=summary))
            self._set_status("READY")
        threading.Thread(target=worker, daemon=True).start()

    def _run_wsl_clean(self):
        self._dashboard_active = False
        self._set_title("WSL2 & Docker Cleanup")
        self._clear_content()
        c = self._content

        info = ctk.CTkLabel(
            c,
            text="Runs apt autoremove, apt clean, journal vacuum, and Docker system prune inside WSL2.",
            font=ctk.CTkFont(size=12), text_color=TEXT_SEC
        )
        info.grid(row=0, column=0, sticky="w", padx=24, pady=(20, 16))

        commands = [
            ("APT autoremove",     "sudo apt-get autoremove -y"),
            ("APT clean",          "sudo apt-get clean"),
            ("Journal vacuum",     "sudo journalctl --vacuum-size=50M"),
            ("Docker system prune","docker system prune -f"),
            ("Docker volume prune","docker volume prune -f"),
            ("npm cache clean",    "npm cache clean --force 2>/dev/null || true"),
            ("pip cache purge",    "pip cache purge 2>/dev/null || true"),
        ]

        section = ctk.CTkFrame(c, fg_color=BG_CARD, corner_radius=10,
                                border_width=1, border_color=BORDER)
        section.grid(row=1, column=0, sticky="ew", padx=20, pady=4)

        self._wsl_checks = {}
        for i, (label, cmd) in enumerate(commands):
            row = ctk.CTkFrame(section, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=6)
            var = ctk.BooleanVar(value=True)
            self._wsl_checks[cmd] = (var, label)
            ctk.CTkCheckBox(row, text="", variable=var, fg_color=ACCENT,
                            border_color=BORDER, width=20).pack(side="left", padx=4)
            ctk.CTkLabel(row, text=label, font=ctk.CTkFont(size=13),
                         text_color=TEXT_PRI).pack(side="left", padx=8)
            ctk.CTkLabel(row, text=cmd, font=ctk.CTkFont("Courier New", 10),
                         text_color=TEXT_SEC).pack(side="left", padx=8)
            if i < len(commands) - 1:
                ctk.CTkFrame(section, height=1, fg_color=BORDER,
                             corner_radius=0).pack(fill="x", padx=12)

        btn = ctk.CTkButton(c, text="🐧  Run WSL2 Cleanup",
                             height=44, fg_color=ACCENT2, hover_color="#006FCC",
                             text_color="white", corner_radius=8,
                             font=ctk.CTkFont(size=14, weight="bold"),
                             command=self._do_wsl_clean)
        btn.grid(row=2, column=0, sticky="ew", padx=20, pady=8)

    def _do_wsl_clean(self):
        def worker():
            self._set_status("RUNNING WSL2...")
            selected = [(cmd, lbl) for cmd, (var, lbl) in self._wsl_checks.items()
                        if var.get()]
            wsl_cmd = " && ".join(cmd for cmd, _ in selected)
            self._log_msg(f"Running {len(selected)} commands in WSL2...")
            try:
                result = subprocess.run(
                    ["wsl", "-e", "bash", "-c", wsl_cmd],
                    capture_output=True, text=True, timeout=120
                )
                for line in (result.stdout + result.stderr).splitlines():
                    if line.strip():
                        self._log_msg(f"  {line.strip()}")
                self._log_msg("✔ WSL2 cleanup complete.")
            except FileNotFoundError:
                self._log_msg("WSL2 not found. Is it installed?", "error")
            except subprocess.TimeoutExpired:
                self._log_msg("Timed out after 120s.", "warn")
            except Exception as e:
                self._log_msg(f"Error: {e}", "error")
            self._set_status("READY")
        threading.Thread(target=worker, daemon=True).start()

    def _run_compact_vhdx(self):
        self._dashboard_active = False
        self._set_title("Compact WSL2 Virtual Disk")
        self._clear_content()
        c = self._content

        warn_box = ctk.CTkFrame(c, fg_color="#2A1800", corner_radius=10,
                                 border_width=1, border_color=WARN)
        warn_box.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 8))
        ctk.CTkLabel(warn_box,
                     text="⚠  This will shut down all WSL2 sessions. Save your work first.",
                     font=ctk.CTkFont(size=12), text_color=WARN
                     ).pack(padx=16, pady=12)

        info = ctk.CTkLabel(
            c,
            text="After cleanup, WSL2's .vhdx file doesn't shrink automatically.\n"
                 "This runs 'wsl --shutdown' then compacts the virtual disk via diskpart.",
            font=ctk.CTkFont(size=12), text_color=TEXT_SEC, justify="left"
        )
        info.grid(row=1, column=0, sticky="w", padx=24, pady=8)

        ctk.CTkLabel(c, text="Path to ext4.vhdx  (leave blank to auto-detect):",
                     font=ctk.CTkFont(size=12), text_color=TEXT_SEC
                     ).grid(row=2, column=0, sticky="w", padx=24, pady=(8, 2))

        self._vhdx_entry = ctk.CTkEntry(c, height=36, fg_color=BG_INPUT,
                                         border_color=BORDER, text_color=TEXT_PRI,
                                         font=ctk.CTkFont("Courier New", 11),
                                         placeholder_text="auto-detect from AppData\\Local\\Packages\\...")
        self._vhdx_entry.grid(row=3, column=0, sticky="ew", padx=20, pady=4)

        btn = ctk.CTkButton(c, text="💾  Compact VHDX Now",
                             height=44, fg_color=WARN, hover_color="#CC8400",
                             text_color=BG_DARK, corner_radius=8,
                             font=ctk.CTkFont(size=14, weight="bold"),
                             command=self._do_compact_vhdx)
        btn.grid(row=4, column=0, sticky="ew", padx=20, pady=8)

    def _do_compact_vhdx(self):
        def find_vhdx():
            base = os.path.expandvars(r"%LOCALAPPDATA%\Packages")
            if not os.path.exists(base):
                return None
            for folder in os.listdir(base):
                if "CanonicalGroupLimited" in folder or "ubuntu" in folder.lower():
                    candidate = os.path.join(base, folder, "LocalState", "ext4.vhdx")
                    if os.path.exists(candidate):
                        return candidate
            return None

        def worker():
            self._set_status("COMPACTING...")
            vhdx = self._vhdx_entry.get().strip() or find_vhdx()
            if not vhdx:
                self._log_msg("Could not find ext4.vhdx. Paste the path manually.", "error")
                self._set_status("READY")
                return

            self._log_msg(f"VHDX: {vhdx}")
            self._log_msg("Shutting down WSL2...")
            try:
                subprocess.run(["wsl", "--shutdown"], check=True, timeout=30)
                self._log_msg("WSL2 stopped.")
            except Exception as e:
                self._log_msg(f"wsl --shutdown failed: {e}", "warn")

            script = f"""select vdisk file="{vhdx}"
attach vdisk readonly
compact vdisk
detach vdisk
exit
"""
            script_path = os.path.join(tempfile.gettempdir(), "compact_vhdx.txt")
            with open(script_path, "w") as f:
                f.write(script)

            self._log_msg("Running diskpart (this can take a few minutes)...")
            try:
                result = subprocess.run(
                    ["diskpart", "/s", script_path],
                    capture_output=True, text=True, timeout=300
                )
                for line in result.stdout.splitlines():
                    if line.strip():
                        self._log_msg(f"  {line.strip()}")
                self._log_msg("✔ VHDX compacted. Space freed on C: drive.")
            except Exception as e:
                self._log_msg(f"diskpart error: {e}", "error")

            os.unlink(script_path)
            self._set_status("READY")
        threading.Thread(target=worker, daemon=True).start()

    # ── Helpers ─────────────────────────────────────────────────────────────
    def _clear_content(self):
        self._dashboard_active = False
        for w in self._content.winfo_children():
            w.destroy()

    def _set_title(self, title):
        self._page_title.configure(text=title)

    def _set_status(self, status):
        colors = {"READY": ACCENT, "WORKING": WARN,
                  "CLEANING...": WARN, "RUNNING WSL2...": ACCENT2,
                  "COMPACTING...": WARN}
        color = colors.get(status, TEXT_SEC)
        self.after(0, lambda: self._status_dot.configure(
            text=f"● {status}", text_color=color))

    def _log_msg(self, msg, level="info"):
        colors = {"info": TEXT_SEC, "warn": WARN, "error": DANGER}
        color  = colors.get(level, TEXT_SEC)
        ts     = datetime.now().strftime("%H:%M:%S")
        line   = f"[{ts}] {msg}\n"

        def _write():
            self._log.configure(state="normal")
            self._log.insert("end", line)
            self._log.configure(state="disabled")
            self._log.see("end")
        self.after(0, _write)

    def _start_monitor(self):
        psutil.cpu_percent(interval=None)
        def _poll():
            while True:
                try:
                    cpu  = psutil.cpu_percent(interval=1)
                    ram  = psutil.virtual_memory()
                    disk = psutil.disk_usage("C:\\")
                    used = ram.used / 1e9
                    tot  = ram.total / 1e9
                    free = disk.free / 1e9
                    self.after(0, lambda c=cpu, u=used, t=tot, f=free: (
                        self._cpu_label.configure( text=f"CPU:  {c:.0f}%"),
                        self._ram_label.configure( text=f"RAM:  {u:.1f}/{t:.1f} GB"),
                        self._disk_label.configure(text=f"Disk: {f:.1f} GB free"),
                    ))
                except Exception:
                    pass
        threading.Thread(target=_poll, daemon=True).start()


if __name__ == "__main__":
    app = ArmBoost()
    app.mainloop()
