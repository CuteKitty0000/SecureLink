# SecureLink — Settings Panel
import os
import subprocess
from tkinter import filedialog
import customtkinter as ctk

from src.ui.widgets import (
    GradientTitle, SectionHeader, Card, AccentButton, GhostButton,
    DangerButton,
    BG_CARD, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, ACCENT, SUCCESS, DANGER
)
from src.utils.config import Config
from src.utils.logger import read_log, log_event
from src.security.auth import get_paired_devices, unpair_device


class SettingsPanel(ctk.CTkFrame):
    def __init__(self, parent, show_toast, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._show_toast = show_toast
        self._build_ui()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        scroll.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        GradientTitle(scroll, "⚙️  Settings").grid(
            row=0, column=0, sticky="w", padx=24, pady=(20, 16))

        # ── General ───────────────────────────────────────────────────────────
        self._section(scroll, "General", row=1)
        gen_card = Card(scroll)
        gen_card.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 12))
        gen_card.columnconfigure(1, weight=1)

        cfg = Config()

        # Device name
        self._add_row(gen_card, "Device Name", row=0)
        self._name_entry = ctk.CTkEntry(gen_card, placeholder_text="My Computer",
                                         font=ctk.CTkFont(size=13))
        self._name_entry.insert(0, cfg.get("device_name", ""))
        self._name_entry.grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=8)

        # Port
        self._add_row(gen_card, "Transfer Port", row=1)
        self._port_entry = ctk.CTkEntry(gen_card, font=ctk.CTkFont(size=13), width=120)
        self._port_entry.insert(0, str(cfg.get("port", 55000)))
        self._port_entry.grid(row=1, column=1, sticky="w", padx=(0, 16), pady=8)

        # Download dir
        self._add_row(gen_card, "Download Folder", row=2)
        dl_row = ctk.CTkFrame(gen_card, fg_color="transparent")
        dl_row.grid(row=2, column=1, sticky="ew", padx=(0, 16), pady=8)
        dl_row.columnconfigure(0, weight=1)
        self._dl_label = ctk.CTkLabel(dl_row, text=cfg.get("download_dir", ""),
                                       font=ctk.CTkFont(size=11),
                                       text_color=TEXT_SECONDARY, anchor="w")
        self._dl_label.grid(row=0, column=0, sticky="ew")
        GhostButton(dl_row, text="Browse…", width=90,
                    command=self._browse_dl).grid(row=0, column=1, padx=(8, 0))

        AccentButton(gen_card, text="💾  Save General",
                     command=self._save_general).grid(
            row=3, column=0, columnspan=2, sticky="e", padx=16, pady=(4, 12))

        # ── Security ──────────────────────────────────────────────────────────
        self._section(scroll, "Security", row=3)
        sec_card = Card(scroll)
        sec_card.grid(row=4, column=0, sticky="ew", padx=24, pady=(0, 12))
        sec_card.columnconfigure(1, weight=1)

        # Max PIN attempts
        self._add_row(sec_card, "Max PIN Attempts", row=0)
        self._pin_entry = ctk.CTkEntry(sec_card, width=80, font=ctk.CTkFont(size=13))
        self._pin_entry.insert(0, str(cfg.get("max_pin_attempts", 3)))
        self._pin_entry.grid(row=0, column=1, sticky="w", padx=(0, 16), pady=8)

        # Auto-accept toggle
        self._add_row(sec_card, "Auto-accept known peers", row=1)
        self._auto_var = ctk.BooleanVar(value=cfg.get("auto_accept", False))
        ctk.CTkSwitch(sec_card, variable=self._auto_var,
                      text="", fg_color="#21262D",
                      progress_color=ACCENT).grid(
            row=1, column=1, sticky="w", padx=(0, 16), pady=8)

        # Fingerprint
        self._add_row(sec_card, "Your Key Fingerprint", row=2)
        fp = cfg.get("public_fingerprint", "Not generated yet")
        ctk.CTkLabel(sec_card, text=fp[:48] + "…" if len(fp) > 48 else fp,
                     font=ctk.CTkFont(family="Consolas", size=10),
                     text_color=TEXT_MUTED).grid(row=2, column=1, sticky="w", padx=(0,16), pady=8)

        AccentButton(sec_card, text="💾  Save Security",
                     command=self._save_security).grid(
            row=3, column=0, columnspan=2, sticky="e", padx=16, pady=(4, 12))

        # ── Paired Devices ────────────────────────────────────────────────────
        self._section(scroll, "Paired Devices", row=5)
        self._paired_card = Card(scroll)
        self._paired_card.grid(row=6, column=0, sticky="ew", padx=24, pady=(0, 12))
        self._paired_card.columnconfigure(0, weight=1)
        self._refresh_paired()

        # ── Audit Log ─────────────────────────────────────────────────────────
        self._section(scroll, "Audit Log", row=7)
        log_card = Card(scroll)
        log_card.grid(row=8, column=0, sticky="ew", padx=24, pady=(0, 24))
        log_card.columnconfigure(0, weight=1)

        self._log_box = ctk.CTkTextbox(
            log_card, height=200,
            font=ctk.CTkFont(family="Consolas", size=10),
            fg_color="#0D1117", text_color=TEXT_SECONDARY,
            border_width=0,
        )
        self._log_box.grid(row=0, column=0, sticky="ew", padx=12, pady=12)
        GhostButton(log_card, text="🔄  Refresh Log",
                    command=self._refresh_log).grid(row=1, column=0, padx=12, pady=(0, 12))
        self._refresh_log()

    def _section(self, parent, title: str, row: int):
        SectionHeader(parent, title).grid(row=row, column=0, sticky="w", padx=24, pady=(12, 4))

    def _add_row(self, parent, label: str, row: int):
        ctk.CTkLabel(parent, text=label, font=ctk.CTkFont(size=13),
                     text_color=TEXT_SECONDARY, width=180, anchor="w").grid(
            row=row, column=0, sticky="w", padx=16, pady=8)

    def _browse_dl(self):
        d = filedialog.askdirectory(title="Select download folder")
        if d:
            self._dl_label.configure(text=d)
            Config().set("download_dir", d)
            self._show_toast("Download folder updated", "success")

    def _save_general(self):
        cfg = Config()
        cfg.set("device_name", self._name_entry.get().strip() or "SecureLink")
        try:
            cfg.set("port", int(self._port_entry.get()))
        except ValueError:
            pass
        self._show_toast("General settings saved. Restart to apply port change.", "success")

    def _save_security(self):
        cfg = Config()
        try:
            cfg.set("max_pin_attempts", int(self._pin_entry.get()))
        except ValueError:
            pass
        cfg.set("auto_accept", self._auto_var.get())
        self._show_toast("Security settings saved", "success")

    def _refresh_paired(self):
        for w in self._paired_card.winfo_children():
            w.destroy()
        self._paired_card.columnconfigure(0, weight=1)
        devices = get_paired_devices()
        if not devices:
            ctk.CTkLabel(self._paired_card, text="No paired devices yet.",
                         text_color=TEXT_MUTED, font=ctk.CTkFont(size=12)).grid(
                row=0, column=0, pady=16)
            return
        for i, (did, info) in enumerate(devices.items()):
            row_f = ctk.CTkFrame(self._paired_card, fg_color="transparent")
            row_f.grid(row=i, column=0, sticky="ew", padx=12, pady=4)
            row_f.columnconfigure(0, weight=1)
            ctk.CTkLabel(row_f,
                         text=f"🖥  {info['name']}  •  {info['fingerprint'][:16]}…",
                         font=ctk.CTkFont(size=12), text_color=TEXT_PRIMARY,
                         anchor="w").grid(row=0, column=0, sticky="ew")
            DangerButton(row_f, text="Unpair", width=80, height=28,
                         command=lambda d=did: self._unpair(d)).grid(
                row=0, column=1, padx=(8, 0))

    def _unpair(self, device_id: str):
        unpair_device(device_id)
        self._refresh_paired()
        self._show_toast("Device unpaired", "warning")

    def _refresh_log(self):
        entries = read_log(100)
        self._log_box.delete("1.0", "end")
        for e in reversed(entries):
            line = f"[{e['ts']}] [{e['type']}] {e['peer']} — {e['detail']}\n"
            self._log_box.insert("end", line)
