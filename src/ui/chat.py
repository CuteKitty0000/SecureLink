# SecureLink — Encrypted Chat Panel
import time
import customtkinter as ctk
import tkinter as tk

from src.ui.widgets import (
    GradientTitle, SectionHeader, Card, AccentButton, GhostButton,
    BG_DARK, BG_CARD, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, ACCENT, SUCCESS, DANGER
)
from src.network import discovery, client, server
from src.utils.config import Config


class ChatPanel(ctk.CTkFrame):
    def __init__(self, parent, show_toast, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._show_toast = show_toast
        self._selected_peer_id = None
        self._messages: list[dict] = []  # {sender, text, ts}

        # Register server chat callback
        server.on_message_received = self._on_message_received

        self._build_ui()

    def _build_ui(self):
        self.columnconfigure(0, weight=0)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # ── Left sidebar: peer list ────────────────────────────────────────────
        sidebar = ctk.CTkFrame(self, fg_color="#0D1117", corner_radius=12,
                                border_width=1, border_color="#21262D",
                                width=200)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(24, 8), pady=20)
        sidebar.columnconfigure(0, weight=1)
        sidebar.grid_propagate(False)

        SectionHeader(sidebar, "Peers").grid(row=0, column=0, sticky="w", padx=12, pady=(12, 6))

        self._peers_list_frame = ctk.CTkScrollableFrame(
            sidebar, fg_color="transparent", width=180)
        self._peers_list_frame.grid(row=1, column=0, sticky="nsew", padx=4, pady=4)
        sidebar.rowconfigure(1, weight=1)

        GhostButton(sidebar, text="↻ Refresh", height=30,
                    command=self._refresh_peers).grid(row=2, column=0, padx=8, pady=8, sticky="ew")

        # ── Right: chat area ──────────────────────────────────────────────────
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(0, 24), pady=20)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        # Header
        self._chat_header = GradientTitle(right, "💬  Secure Chat")
        self._chat_header.grid(row=0, column=0, sticky="w", pady=(0, 8))

        # Messages area
        self._msg_frame = ctk.CTkScrollableFrame(
            right, fg_color="#0D1117", corner_radius=12,
            border_width=1, border_color="#21262D")
        self._msg_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 8))
        self._msg_frame.columnconfigure(0, weight=1)

        self._no_peer_label = ctk.CTkLabel(
            self._msg_frame,
            text="Select a peer from the left to start chatting.\nAll messages are end-to-end encrypted (AES-256-GCM).",
            font=ctk.CTkFont(size=13), text_color=TEXT_MUTED, justify="center")
        self._no_peer_label.grid(row=0, column=0, pady=60)

        # Input row
        input_row = ctk.CTkFrame(right, fg_color="transparent")
        input_row.grid(row=2, column=0, sticky="ew")
        input_row.columnconfigure(0, weight=1)

        self._msg_entry = ctk.CTkEntry(
            input_row, placeholder_text="Type a message… (Enter to send)",
            font=ctk.CTkFont(size=13), height=40,
            fg_color="#161B22", border_color="#30363D", text_color=TEXT_PRIMARY)
        self._msg_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self._msg_entry.bind("<Return>", lambda e: self._send_message())

        AccentButton(input_row, text="Send ➤", width=100,
                     command=self._send_message).grid(row=0, column=1)

        self._refresh_peers()

    def _refresh_peers(self):
        for w in self._peers_list_frame.winfo_children():
            w.destroy()
        peers = discovery.get_peers()
        if not peers:
            ctk.CTkLabel(self._peers_list_frame,
                         text="No peers found", text_color=TEXT_MUTED,
                         font=ctk.CTkFont(size=11)).pack(padx=8, pady=8)
            return
        for pid, info in peers.items():
            btn = ctk.CTkButton(
                self._peers_list_frame,
                text=f"● {info['name']}",
                fg_color="#161B22" if pid != self._selected_peer_id else ACCENT,
                hover_color="#21262D",
                text_color=TEXT_PRIMARY,
                font=ctk.CTkFont(size=12),
                anchor="w",
                corner_radius=8,
                command=lambda p=pid, n=info["name"]: self._select_peer(p, n),
            )
            btn.pack(fill="x", padx=4, pady=2)

    def _select_peer(self, peer_id: str, peer_name: str):
        self._selected_peer_id = peer_id
        self._chat_header.configure(text=f"💬  Chat — {peer_name}")
        self._no_peer_label.grid_remove()
        self._redraw_messages()
        self._refresh_peers()

    def _redraw_messages(self):
        for w in self._msg_frame.winfo_children():
            if w != self._no_peer_label:
                w.destroy()
        my_name = Config().get("device_name", "Me")
        for i, m in enumerate(self._messages):
            is_me = m["sender"] == "me"
            self._add_bubble(m["text"], m["sender"], m["ts"], is_me, i)

    def _add_bubble(self, text: str, sender: str, ts: str, is_me: bool, row: int):
        outer = ctk.CTkFrame(self._msg_frame, fg_color="transparent")
        outer.grid(row=row, column=0, sticky="ew", padx=12, pady=4)
        outer.columnconfigure(0 if is_me else 1, weight=1)

        bubble = ctk.CTkFrame(
            outer,
            fg_color=ACCENT if is_me else "#21262D",
            corner_radius=14,
        )
        col = 1 if is_me else 0
        bubble.grid(row=0, column=col, sticky="e" if is_me else "w")

        ctk.CTkLabel(
            bubble, text=text,
            font=ctk.CTkFont(size=13),
            text_color="#000000" if is_me else TEXT_PRIMARY,
            wraplength=360, justify="left",
        ).pack(padx=12, pady=(8, 4))

        ctk.CTkLabel(
            bubble, text=ts,
            font=ctk.CTkFont(size=9),
            text_color="#33333333" if is_me else TEXT_MUTED,
        ).pack(padx=12, pady=(0, 6), anchor="e")

    def _send_message(self):
        text = self._msg_entry.get().strip()
        if not text or not self._selected_peer_id:
            return
        ts = time.strftime("%H:%M")
        self._messages.append({"sender": "me", "text": text, "ts": ts})
        self._msg_entry.delete(0, "end")

        peers = discovery.get_peers()
        peer_id = self._selected_peer_id
        info = peers.get(peer_id)

        # Connect if needed then send
        import threading
        def _send():
            if peer_id not in client.get_active_sessions():
                if info:
                    client.connect(info["ip"], info["port"], peer_id)
                else:
                    self.after(0, lambda: self._show_toast("Peer not reachable", "error"))
                    return
            ok = client.send_chat(peer_id, text)
            if not ok:
                self.after(0, lambda: self._show_toast("Failed to send message", "error"))

        threading.Thread(target=_send, daemon=True).start()
        self._redraw_messages()

    def _on_message_received(self, peer_name: str, peer_id: str, text: str):
        ts = time.strftime("%H:%M")
        self._messages.append({"sender": peer_name, "text": text, "ts": ts})
        self.after(0, self._redraw_messages)
        self.after(0, lambda: self._show_toast(f"💬 {peer_name}: {text[:40]}", "info"))
