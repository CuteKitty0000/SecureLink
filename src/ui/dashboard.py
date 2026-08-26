# SecureLink — Dashboard Panel (Peer Discovery)
import threading
import tkinter as tk
import customtkinter as ctk

from src.ui.widgets import (
    GradientTitle, SectionHeader, Card, AccentButton, GhostButton,
    DangerButton, PeerCard, Toast, PinDialog,
    BG_DARK, BG_CARD, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, ACCENT, SUCCESS, DANGER
)
from src.network import discovery, client
from src.utils.config import Config
from src.utils.logger import log_event


class DashboardPanel(ctk.CTkFrame):
    def __init__(self, parent, show_toast, switch_tab, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._show_toast = show_toast
        self._switch_tab = switch_tab
        self._peer_cards: dict[str, PeerCard] = {}
        self._connected_peers: set[str] = set()

        self._build_ui()
        discovery.register_callback(self._on_peers_updated)

    def _build_ui(self):
        self.columnconfigure(0, weight=1)

        # ── Header ────────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 0))
        hdr.columnconfigure(0, weight=1)

        GradientTitle(hdr, "🌐  Network Dashboard").grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(hdr, text="Discover and connect to devices on your local network",
                     font=ctk.CTkFont(size=13), text_color=TEXT_SECONDARY).grid(
            row=1, column=0, sticky="w", pady=(2, 0))

        # ── Status bar ────────────────────────────────────────────────────────
        status_card = Card(self)
        status_card.grid(row=1, column=0, sticky="ew", padx=24, pady=16)
        status_card.columnconfigure(1, weight=1)

        self._status_dot = ctk.CTkLabel(status_card, text="●",
                                         font=ctk.CTkFont(size=18),
                                         text_color=SUCCESS)
        self._status_dot.grid(row=0, column=0, padx=(16, 8), pady=12)

        self._status_label = ctk.CTkLabel(
            status_card, text="Discovery Active  •  Scanning local network…",
            font=ctk.CTkFont(size=13), text_color=TEXT_PRIMARY, anchor="w")
        self._status_label.grid(row=0, column=1, sticky="ew", pady=12)

        from src.network.firewall import get_lan_ip, get_subnet
        ip = get_lan_ip()
        subnet = get_subnet()
        ctk.CTkLabel(status_card, text=f"Your IP: {ip}  •  Subnet: {subnet}",
                     font=ctk.CTkFont(size=11), text_color=TEXT_MUTED).grid(
            row=0, column=2, padx=16, pady=12)

        # ── Peer list header ──────────────────────────────────────────────────
        list_hdr = ctk.CTkFrame(self, fg_color="transparent")
        list_hdr.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 8))
        list_hdr.columnconfigure(0, weight=1)

        SectionHeader(list_hdr, "Discovered Devices").grid(row=0, column=0, sticky="w")
        GhostButton(list_hdr, text="⟳  Refresh", width=100,
                    command=self._refresh).grid(row=0, column=1, sticky="e")

        # ── Scrollable peer list ──────────────────────────────────────────────
        self._peers_scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0)
        self._peers_scroll.grid(row=3, column=0, sticky="nsew", padx=24, pady=(0, 16))
        self._peers_scroll.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        # Empty state
        self._empty_label = ctk.CTkLabel(
            self._peers_scroll,
            text="🔍  Scanning for devices…\n\nMake sure SecureLink is running on other devices.",
            font=ctk.CTkFont(size=14), text_color=TEXT_MUTED, justify="center")
        self._empty_label.grid(row=0, column=0, pady=60)

    def _refresh(self):
        peers = discovery.get_peers()
        self._on_peers_updated(peers)
        self._show_toast(f"Found {len(peers)} device(s)", "info")

    def _on_peers_updated(self, peers: dict):
        """Called from discovery thread — schedule UI update on main thread."""
        self.after(0, lambda: self._update_peer_cards(peers))

    def _update_peer_cards(self, peers: dict):
        # Hide/show empty label
        if peers:
            self._empty_label.grid_remove()
        else:
            self._empty_label.grid(row=0, column=0, pady=60)

        # Add new peers
        row = 0
        for pid, info in peers.items():
            if pid not in self._peer_cards:
                card = PeerCard(
                    self._peers_scroll,
                    peer_id=pid,
                    name=info["name"],
                    ip=info["ip"],
                    online=True,
                    on_connect=self._on_connect,
                    on_send=self._on_send,
                )
                card.grid(row=row, column=0, sticky="ew", pady=6)
                self._peer_cards[pid] = card
            else:
                self._peer_cards[pid].update_status(True, info["ip"])
                self._peer_cards[pid].grid(row=row, column=0, sticky="ew", pady=6)
            row += 1

        # Mark missing peers as offline
        for pid, card in list(self._peer_cards.items()):
            if pid not in peers:
                card.update_status(False, "")
                card.grid(row=row, column=0, sticky="ew", pady=6)
                row += 1

    def _on_connect(self, peer_id: str):
        peers = discovery.get_peers()
        info = peers.get(peer_id)
        if not info:
            self._show_toast("Peer no longer reachable", "error")
            return

        def _do_connect():
            def pin_cb():
                # Show enter-PIN dialog on main thread and wait
                result = {"pin": ""}
                ev = threading.Event()
                def show():
                    dlg = PinDialog(self.winfo_toplevel(), info["name"], mode="enter")
                    result["pin"] = dlg.get_result() or ""
                    ev.set()
                self.after(0, show)
                ev.wait(timeout=90)
                return result["pin"]

            session = client.connect(
                info["ip"], info["port"], peer_id, on_pin_needed=pin_cb
            )
            if session:
                self._connected_peers.add(peer_id)
                self.after(0, lambda: self._show_toast(
                    f"Connected to {info['name']}", "success"))
                log_event("UI_CONNECT", f"Connected to {info['name']}", peer_id)
            else:
                self.after(0, lambda: self._show_toast(
                    f"Failed to connect to {info['name']}", "error"))

        threading.Thread(target=_do_connect, daemon=True).start()

    def _on_send(self, peer_id: str):
        self._switch_tab("transfers", peer_id)
