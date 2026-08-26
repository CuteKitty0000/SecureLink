# SecureLink — File Transfer Panel
import threading
import tkinter as tk
from tkinter import filedialog
import customtkinter as ctk
from pathlib import Path

from src.ui.widgets import (
    GradientTitle, SectionHeader, Card, AccentButton, GhostButton,
    DangerButton, TransferProgress,
    BG_CARD, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, ACCENT, SUCCESS, DANGER, WARNING
)
from src.network import discovery, client, server
from src.utils.config import Config
from src.utils.logger import log_event


class TransferPanel(ctk.CTkFrame):
    def __init__(self, parent, show_toast, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._show_toast = show_toast
        self._progress_widgets: dict[str, TransferProgress] = {}
        self._selected_peer_id = None
        self._selected_file = None

        # Register server callbacks
        server.on_file_received = self._on_file_received
        server.on_transfer_progress = self._on_recv_progress

        self._build_ui()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 0))
        GradientTitle(hdr, "📁  File Transfer").pack(side="left")

        # ── Send Card ─────────────────────────────────────────────────────────
        send_card = Card(self)
        send_card.grid(row=1, column=0, sticky="ew", padx=24, pady=16)
        send_card.columnconfigure(0, weight=1)

        SectionHeader(send_card, "Send File").grid(
            row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(12, 4))

        # Peer selector
        peer_frame = ctk.CTkFrame(send_card, fg_color="transparent")
        peer_frame.grid(row=1, column=0, sticky="ew", padx=16, pady=4)
        peer_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(peer_frame, text="To:", text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=13), width=40).grid(row=0, column=0, padx=(0,8))
        self._peer_var = ctk.StringVar(value="— Select device —")
        self._peer_menu = ctk.CTkOptionMenu(
            peer_frame, variable=self._peer_var,
            values=["— Select device —"],
            fg_color=BG_CARD, button_color=ACCENT,
            dropdown_fg_color="#161B22",
            text_color=TEXT_PRIMARY,
            font=ctk.CTkFont(size=13),
            command=self._on_peer_selected,
        )
        self._peer_menu.grid(row=0, column=1, sticky="ew")
        GhostButton(peer_frame, text="↻", width=36, height=36,
                    command=self._refresh_peers).grid(row=0, column=2, padx=(8, 0))

        # File picker
        file_frame = ctk.CTkFrame(send_card, fg_color="transparent")
        file_frame.grid(row=2, column=0, sticky="ew", padx=16, pady=4)
        file_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(file_frame, text="File:", text_color=TEXT_SECONDARY,
                     font=ctk.CTkFont(size=13), width=40).grid(row=0, column=0, padx=(0, 8))
        self._file_label = ctk.CTkLabel(
            file_frame, text="No file selected",
            fg_color="#21262D", corner_radius=6,
            text_color=TEXT_MUTED, font=ctk.CTkFont(size=12),
            anchor="w",
        )
        self._file_label.grid(row=0, column=1, sticky="ew", ipady=8, padx=(0, 8))
        GhostButton(file_frame, text="Browse…", width=90,
                    command=self._browse_file).grid(row=0, column=2)

        # Send button
        self._send_btn = AccentButton(send_card, text="🚀  Send File",
                                       command=self._send_file, state="disabled")
        self._send_btn.grid(row=3, column=0, sticky="e", padx=16, pady=(8, 16))

        # ── Transfer history / progress ───────────────────────────────────────
        SectionHeader(self, "Active & Recent Transfers").grid(
            row=2, column=0, sticky="w", padx=24, pady=(0, 8))

        self._transfers_scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent")
        self._transfers_scroll.grid(row=3, column=0, sticky="nsew", padx=24, pady=(0, 16))
        self._transfers_scroll.columnconfigure(0, weight=1)

        self._no_transfer_label = ctk.CTkLabel(
            self._transfers_scroll,
            text="No transfers yet.\nSend a file to get started.",
            font=ctk.CTkFont(size=14), text_color=TEXT_MUTED, justify="center")
        self._no_transfer_label.grid(row=0, column=0, pady=60)

        self._refresh_peers()

    # ── Peer management ───────────────────────────────────────────────────────
    def _refresh_peers(self):
        peers = discovery.get_peers()
        peer_names = [f"{v['name']} ({v['ip']})" for v in peers.values()]
        self._peer_id_map = {f"{v['name']} ({v['ip']})": k for k, v in peers.items()}
        if peer_names:
            self._peer_menu.configure(values=peer_names)
            self._peer_var.set(peer_names[0])
            self._on_peer_selected(peer_names[0])
        else:
            self._peer_menu.configure(values=["— No devices found —"])
            self._peer_var.set("— No devices found —")

    def _on_peer_selected(self, value: str):
        self._selected_peer_id = self._peer_id_map.get(value)
        self._check_ready()

    def select_peer(self, peer_id: str):
        """Called by dashboard 'Send File' button."""
        self._refresh_peers()
        peers = discovery.get_peers()
        info = peers.get(peer_id)
        if info:
            key = f"{info['name']} ({info['ip']})"
            self._peer_var.set(key)
            self._on_peer_selected(key)

    # ── File browser ──────────────────────────────────────────────────────────
    def _browse_file(self):
        path = filedialog.askopenfilename(title="Select file to send")
        if path:
            self._selected_file = path
            name = Path(path).name
            self._file_label.configure(text=f"  {name}", text_color=TEXT_PRIMARY)
            self._check_ready()

    def _check_ready(self):
        if self._selected_file and self._selected_peer_id:
            self._send_btn.configure(state="normal")
        else:
            self._send_btn.configure(state="disabled")

    # ── Send ──────────────────────────────────────────────────────────────────
    def _send_file(self):
        if not self._selected_file or not self._selected_peer_id:
            return
        peer_id = self._selected_peer_id
        file_path = self._selected_file
        filename = Path(file_path).name
        total = Path(file_path).stat().st_size

        # Ensure connected
        if peer_id not in client.get_active_sessions():
            peers = discovery.get_peers()
            info = peers.get(peer_id)
            if not info:
                self._show_toast("Peer not available", "error")
                return
            self._show_toast("Connecting…", "info")
            def _connect_then_send():
                sess = client.connect(info["ip"], info["port"], peer_id)
                if sess:
                    self.after(0, self._send_file)
                else:
                    self.after(0, lambda: self._show_toast("Connection failed", "error"))
            threading.Thread(target=_connect_then_send, daemon=True).start()
            return

        # Add progress widget
        pw = self._add_progress_widget(filename)

        client.send_file(
            peer_id, file_path,
            on_progress=lambda fn, d, t: self.after(0, lambda: pw.update_progress(d, t)),
            on_done=lambda fn: self.after(0, lambda: self._show_toast(f"✅ Sent {fn}", "success")),
            on_error=lambda e: self.after(0, lambda: self._show_toast(f"Error: {e}", "error")),
        )

    def _add_progress_widget(self, filename: str) -> TransferProgress:
        self._no_transfer_label.grid_remove()
        pw = TransferProgress(self._transfers_scroll, filename=filename)
        row = len(self._progress_widgets)
        pw.grid(row=row, column=0, sticky="ew", pady=6)
        self._progress_widgets[filename] = pw
        return pw

    # ── Incoming file callbacks ───────────────────────────────────────────────
    def _on_file_received(self, peer_name: str, filename: str, path: str):
        self.after(0, lambda: self._handle_received(peer_name, filename, path))

    def _handle_received(self, peer_name: str, filename: str, path: str):
        self._show_toast(f"📥 Received {filename} from {peer_name}", "success")
        key = f"[IN] {filename}"
        if key in self._progress_widgets:
            self._progress_widgets[key].update_progress(1, 1)

    def _on_recv_progress(self, filename: str, done: int, total: int):
        def _update():
            key = f"[IN] {filename}"
            if key not in self._progress_widgets:
                self._add_progress_widget(key)
            pw = self._progress_widgets.get(key)
            if pw:
                pw.update_progress(done, total)
        self.after(0, _update)
