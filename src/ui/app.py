# SecureLink — Main Application Window
import sys
import threading
import customtkinter as ctk
import tkinter as tk
from PIL import Image, ImageDraw

from src.ui.widgets import (
    Toast, PinDialog,
    BG_DARK, BG_SIDEBAR, BG_CARD, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
    ACCENT, ACCENT2, SUCCESS, DANGER, WARNING,
)
from src.utils.config import Config
from src.network import server, discovery

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

NAV_ITEMS = [
    ("dashboard",  "🌐", "Dashboard"),
    ("transfers",  "📁", "Transfers"),
    ("chat",       "💬", "Chat"),
    ("settings",   "⚙️",  "Settings"),
]

class SecureLinkApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SecureLink — Secure LAN Transfer")
        self.geometry("1100x700")
        self.minsize(900, 600)
        self.configure(fg_color=BG_DARK)
        self._set_icon()

        # Register server pairing callback
        server.on_pair_request = self._on_pair_request

        self._current_tab = None
        self._panels = {}
        self._nav_buttons = {}

        self._build_layout()
        self._switch_tab("dashboard")

        # Start network services
        threading.Thread(target=self._start_network, daemon=True).start()

    # ── Icon ──────────────────────────────────────────────────────────────────
    def _set_icon(self):
        try:
            import os
            icon_path = self._icon_path()
            if icon_path and os.path.exists(icon_path):
                self.iconbitmap(icon_path)
        except Exception:
            pass

    def _icon_path(self):
        import os
        base = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base, "..", "..", "assets", "icon.ico")

    # ── Network startup ───────────────────────────────────────────────────────
    def _start_network(self):
        server.start_server()
        discovery.start_discovery()
        self.after(0, lambda: self._update_status("● Online", SUCCESS))

    def _update_status(self, text: str, color: str):
        self._status_label.configure(text=text, text_color=color)

    # ── Layout ────────────────────────────────────────────────────────────────
    def _build_layout(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # ── Sidebar ───────────────────────────────────────────────────────────
        sidebar = ctk.CTkFrame(self, fg_color=BG_SIDEBAR, width=220,
                                corner_radius=0, border_width=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.columnconfigure(0, weight=1)
        sidebar.rowconfigure(5, weight=1)

        # Logo area
        logo_frame = ctk.CTkFrame(sidebar, fg_color="transparent", height=80)
        logo_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(20, 8))
        logo_frame.columnconfigure(0, weight=1)
        logo_frame.grid_propagate(False)

        ctk.CTkLabel(logo_frame, text="🔒",
                     font=ctk.CTkFont(size=28)).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(logo_frame, text="SecureLink",
                     font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
                     text_color=ACCENT).grid(row=0, column=1, sticky="w", padx=(6, 0))

        cfg = Config()
        ctk.CTkLabel(sidebar,
                     text=f"  {cfg.get('device_name', 'My Device')}",
                     font=ctk.CTkFont(size=11), text_color=TEXT_MUTED,
                     anchor="w").grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 4))

        # Separator
        ctk.CTkFrame(sidebar, height=1, fg_color="#21262D").grid(
            row=2, column=0, sticky="ew", padx=16, pady=8)

        # Nav items
        for i, (tab_id, icon, label) in enumerate(NAV_ITEMS):
            btn = ctk.CTkButton(
                sidebar,
                text=f"  {icon}  {label}",
                anchor="w",
                height=44,
                corner_radius=10,
                fg_color="transparent",
                hover_color="#161B22",
                text_color=TEXT_SECONDARY,
                font=ctk.CTkFont(family="Segoe UI", size=14),
                command=lambda t=tab_id: self._switch_tab(t),
            )
            btn.grid(row=3 + i, column=0, sticky="ew", padx=12, pady=2)
            self._nav_buttons[tab_id] = btn

        # Spacer
        sidebar.rowconfigure(7, weight=1)

        # Status
        ctk.CTkFrame(sidebar, height=1, fg_color="#21262D").grid(
            row=8, column=0, sticky="ew", padx=16, pady=8)

        self._status_label = ctk.CTkLabel(
            sidebar, text="● Starting…", font=ctk.CTkFont(size=12),
            text_color=WARNING)
        self._status_label.grid(row=9, column=0, padx=16, pady=(0, 8), sticky="w")

        from src.network.firewall import get_lan_ip
        ctk.CTkLabel(sidebar, text=f"  IP: {get_lan_ip()}",
                     font=ctk.CTkFont(size=10), text_color=TEXT_MUTED,
                     anchor="w").grid(row=10, column=0, padx=16, pady=(0, 8), sticky="ew")

        ctk.CTkLabel(sidebar, text="  LAN-Only Mode  🔒",
                     font=ctk.CTkFont(size=10), text_color=TEXT_MUTED,
                     anchor="w").grid(row=11, column=0, padx=16, pady=(0, 16), sticky="ew")

        # ── Main content area ─────────────────────────────────────────────────
        self._content = ctk.CTkFrame(self, fg_color=BG_DARK, corner_radius=0)
        self._content.grid(row=0, column=1, sticky="nsew")
        self._content.columnconfigure(0, weight=1)
        self._content.rowconfigure(0, weight=1)

    # ── Tab switching ─────────────────────────────────────────────────────────
    def _switch_tab(self, tab_id: str, *args):
        if self._current_tab == tab_id and not args:
            return

        # Deactivate old button
        if self._current_tab and self._current_tab in self._nav_buttons:
            self._nav_buttons[self._current_tab].configure(
                fg_color="transparent", text_color=TEXT_SECONDARY)

        # Activate new button
        if tab_id in self._nav_buttons:
            self._nav_buttons[tab_id].configure(
                fg_color="#161B22", text_color=ACCENT)

        # Hide current panel
        for panel in self._panels.values():
            panel.grid_remove()

        # Build panel if first visit
        if tab_id not in self._panels:
            panel = self._create_panel(tab_id)
            if panel:
                panel.grid(row=0, column=0, sticky="nsew")
                self._panels[tab_id] = panel
        else:
            self._panels[tab_id].grid(row=0, column=0, sticky="nsew")

        self._current_tab = tab_id

        # Pass extra args (e.g. peer_id for transfers)
        if args and tab_id == "transfers" and "transfers" in self._panels:
            self._panels["transfers"].select_peer(args[0])

    def _create_panel(self, tab_id: str):
        from src.ui.dashboard import DashboardPanel
        from src.ui.transfer import TransferPanel
        from src.ui.chat import ChatPanel
        from src.ui.settings import SettingsPanel

        parent = self._content
        kwargs = {"master": parent}

        if tab_id == "dashboard":
            return DashboardPanel(parent, show_toast=self._show_toast,
                                   switch_tab=self._switch_tab)
        elif tab_id == "transfers":
            return TransferPanel(parent, show_toast=self._show_toast)
        elif tab_id == "chat":
            return ChatPanel(parent, show_toast=self._show_toast)
        elif tab_id == "settings":
            return SettingsPanel(parent, show_toast=self._show_toast)
        return None

    # ── Toast notifications ───────────────────────────────────────────────────
    def _show_toast(self, message: str, kind: str = "info"):
        self.after(0, lambda: Toast(self, message, kind))

    # ── PIN pairing (called from server thread) ───────────────────────────────
    def _on_pair_request(self, peer_id: str, peer_name: str, pin: str) -> bool:
        result = {"approved": False}
        event = threading.Event()

        def show_dialog():
            dlg = PinDialog(self, peer_name, pin=pin, mode="show")
            result["approved"] = dlg.get_result() or False
            event.set()

        self.after(0, show_dialog)
        event.wait(timeout=90)
        return result["approved"]
