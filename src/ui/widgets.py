# SecureLink — Reusable Custom Widgets
import customtkinter as ctk
from tkinter import ttk
import tkinter as tk

ACCENT = "#00D4FF"
ACCENT2 = "#7B2FBE"
BG_DARK = "#0D0D0D"
BG_CARD = "#161B22"
BG_SIDEBAR = "#0D1117"
TEXT_PRIMARY = "#E6EDF3"
TEXT_SECONDARY = "#8B949E"
TEXT_MUTED = "#484F58"
SUCCESS = "#3FB950"
WARNING = "#D29922"
DANGER = "#F85149"
ONLINE_COLOR = "#3FB950"
OFFLINE_COLOR = "#484F58"

# ─────────────────────────── Gradient label ──────────────────────────────────
class GradientTitle(ctk.CTkLabel):
    def __init__(self, parent, text, **kwargs):
        super().__init__(
            parent,
            text=text,
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color=ACCENT,
            **kwargs,
        )

# ─────────────────────────── Section header ──────────────────────────────────
class SectionHeader(ctk.CTkLabel):
    def __init__(self, parent, text, **kwargs):
        super().__init__(
            parent,
            text=text.upper(),
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=TEXT_MUTED,
            **kwargs,
        )

# ─────────────────────────── Card frame ──────────────────────────────────────
class Card(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            fg_color=BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color="#21262D",
            **kwargs,
        )

# ─────────────────────────── Accent button ───────────────────────────────────
class AccentButton(ctk.CTkButton):
    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            fg_color=ACCENT,
            hover_color="#00B8D9",
            text_color="#000000",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            corner_radius=8,
            height=36,
            **kwargs,
        )

class DangerButton(ctk.CTkButton):
    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            fg_color=DANGER,
            hover_color="#C0392B",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            corner_radius=8,
            height=36,
            **kwargs,
        )

class GhostButton(ctk.CTkButton):
    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            fg_color="transparent",
            hover_color="#21262D",
            text_color=TEXT_PRIMARY,
            border_width=1,
            border_color="#30363D",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            corner_radius=8,
            height=36,
            **kwargs,
        )

# ─────────────────────────── Status dot ──────────────────────────────────────
class StatusDot(ctk.CTkLabel):
    def __init__(self, parent, online=False, **kwargs):
        color = ONLINE_COLOR if online else OFFLINE_COLOR
        super().__init__(parent, text="●", text_color=color,
                         font=ctk.CTkFont(size=14), **kwargs)

    def set_online(self, online: bool):
        self.configure(text_color=ONLINE_COLOR if online else OFFLINE_COLOR)

# ─────────────────────────── Progress bar ────────────────────────────────────
class TransferProgress(ctk.CTkFrame):
    def __init__(self, parent, filename: str, **kwargs):
        super().__init__(parent, fg_color=BG_CARD, corner_radius=10,
                         border_width=1, border_color="#21262D", **kwargs)
        self.columnconfigure(0, weight=1)
        self._filename = filename

        self._label = ctk.CTkLabel(self, text=f"📄 {filename}",
                                   font=ctk.CTkFont(size=12),
                                   text_color=TEXT_PRIMARY, anchor="w")
        self._label.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 2))

        self._bar = ctk.CTkProgressBar(self, height=6, corner_radius=3,
                                        fg_color="#21262D",
                                        progress_color=ACCENT)
        self._bar.set(0)
        self._bar.grid(row=1, column=0, sticky="ew", padx=12, pady=2)

        self._info = ctk.CTkLabel(self, text="0%  •  0 KB / 0 KB",
                                  font=ctk.CTkFont(size=10),
                                  text_color=TEXT_SECONDARY, anchor="w")
        self._info.grid(row=2, column=0, sticky="ew", padx=12, pady=(2, 10))

    def update_progress(self, done: int, total: int):
        if total > 0:
            pct = done / total
            self._bar.set(pct)
            self._info.configure(
                text=f"{pct*100:.0f}%  •  {_human(done)} / {_human(total)}"
            )
        if done >= total:
            self._bar.configure(progress_color=SUCCESS)
            self._info.configure(text=f"✅ Done  •  {_human(total)}", text_color=SUCCESS)

def _human(b: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if b < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} TB"

# ─────────────────────────── Peer card ───────────────────────────────────────
class PeerCard(ctk.CTkFrame):
    def __init__(self, parent, peer_id: str, name: str, ip: str,
                 online: bool = True, on_connect=None, on_send=None, **kwargs):
        super().__init__(parent, fg_color=BG_CARD, corner_radius=12,
                         border_width=1, border_color="#21262D", **kwargs)
        self._peer_id = peer_id
        self._name = name
        self._online = online
        self.columnconfigure(1, weight=1)

        # Avatar circle (initials)
        initials = (name[:2]).upper() if name else "??"
        self._avatar = ctk.CTkLabel(
            self, text=initials,
            width=44, height=44,
            fg_color=ACCENT2, corner_radius=22,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="white",
        )
        self._avatar.grid(row=0, column=0, rowspan=2, padx=(12, 10), pady=12)

        # Name
        self._name_lbl = ctk.CTkLabel(self, text=name,
                                       font=ctk.CTkFont(size=14, weight="bold"),
                                       text_color=TEXT_PRIMARY, anchor="w")
        self._name_lbl.grid(row=0, column=1, sticky="ew", pady=(12, 0))

        # IP + status
        status_str = "● Online" if online else "○ Offline"
        status_color = ONLINE_COLOR if online else OFFLINE_COLOR
        self._status_lbl = ctk.CTkLabel(self, text=f"{status_str}  •  {ip}",
                                         font=ctk.CTkFont(size=11),
                                         text_color=status_color, anchor="w")
        self._status_lbl.grid(row=1, column=1, sticky="ew", pady=(0, 12))

        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=0, column=2, rowspan=2, padx=12, pady=12)

        AccentButton(btn_frame, text="Connect", width=90,
                     command=lambda: on_connect and on_connect(peer_id)).pack(side="top", pady=2)
        GhostButton(btn_frame, text="Send File", width=90,
                    command=lambda: on_send and on_send(peer_id)).pack(side="top", pady=2)

    def update_status(self, online: bool, ip: str = ""):
        self._online = online
        status_str = "● Online" if online else "○ Offline"
        status_color = ONLINE_COLOR if online else OFFLINE_COLOR
        self._status_lbl.configure(text=f"{status_str}  •  {ip}", text_color=status_color)

# ─────────────────────────── Toast notification ───────────────────────────────
class Toast(ctk.CTkToplevel):
    def __init__(self, master, message: str, kind: str = "info"):
        super().__init__(master)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        color = {
            "info": ACCENT,
            "success": SUCCESS,
            "warning": WARNING,
            "error": DANGER,
        }.get(kind, ACCENT)
        icons = {"info": "ℹ", "success": "✅", "warning": "⚠️", "error": "❌"}
        icon = icons.get(kind, "ℹ")
        self.configure(fg_color=BG_CARD)
        frame = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=10,
                              border_width=2, border_color=color)
        frame.pack(padx=2, pady=2)
        ctk.CTkLabel(frame, text=f"{icon}  {message}",
                     font=ctk.CTkFont(size=13),
                     text_color=TEXT_PRIMARY,
                     wraplength=300).pack(padx=20, pady=12)
        # Position bottom-right
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"340x60+{sw-360}+{sh-100}")
        self.update()
        self.after(3000, self.destroy)

# ─────────────────────────── PIN dialog ──────────────────────────────────────
class PinDialog(ctk.CTkToplevel):
    def __init__(self, master, peer_name: str, pin: str = None, mode: str = "show"):
        """
        mode='show' → displays the PIN for the local user to share
        mode='enter' → asks the local user to type the PIN they received
        """
        super().__init__(master)
        self.title("Device Pairing")
        self.resizable(False, False)
        self.grab_set()
        self.attributes("-topmost", True)
        self.configure(fg_color=BG_DARK)
        self._result = None

        w, h = 400, 280
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

        # Icon
        ctk.CTkLabel(self, text="🔐", font=ctk.CTkFont(size=36)).pack(pady=(24, 4))

        if mode == "show":
            ctk.CTkLabel(self, text=f'"{peer_name}" wants to connect',
                         font=ctk.CTkFont(size=15, weight="bold"),
                         text_color=TEXT_PRIMARY).pack()
            ctk.CTkLabel(self, text="Share this PIN with the remote device:",
                         text_color=TEXT_SECONDARY,
                         font=ctk.CTkFont(size=12)).pack(pady=(4, 8))
            ctk.CTkLabel(self, text=pin or "------",
                         font=ctk.CTkFont(size=32, weight="bold"),
                         text_color=ACCENT).pack()
            ctk.CTkLabel(self, text="This PIN expires in 60 seconds.",
                         text_color=TEXT_MUTED,
                         font=ctk.CTkFont(size=10)).pack(pady=4)

            btn_f = ctk.CTkFrame(self, fg_color="transparent")
            btn_f.pack(pady=12)
            AccentButton(btn_f, text="Approve", width=120,
                          command=self._approve).pack(side="left", padx=8)
            DangerButton(btn_f, text="Deny", width=120,
                          command=self._deny).pack(side="left", padx=8)

        else:  # enter mode
            ctk.CTkLabel(self, text=f'Enter PIN for "{peer_name}"',
                         font=ctk.CTkFont(size=15, weight="bold"),
                         text_color=TEXT_PRIMARY).pack()
            self._entry = ctk.CTkEntry(self, placeholder_text="6-digit PIN",
                                        font=ctk.CTkFont(size=20),
                                        width=200, height=48,
                                        justify="center")
            self._entry.pack(pady=16)
            AccentButton(self, text="Submit", command=self._submit).pack()

        self.protocol("WM_DELETE_WINDOW", self._deny)

    def _approve(self):
        self._result = True
        self.destroy()

    def _deny(self):
        self._result = False
        self.destroy()

    def _submit(self):
        self._result = self._entry.get().strip()
        self.destroy()

    def get_result(self):
        self.wait_window()
        return self._result
