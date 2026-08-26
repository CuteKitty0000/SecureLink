# 🔒 SecureLink

**Portable Windows 11 app for secure LAN-only peer-to-peer file transfer and encrypted chat.**

No installation required. No internet. No cloud. 100% peer-to-peer on your local network.

![SecureLink Dashboard](assets/icon.ico)

---

## ✨ Features

| Feature | Details |
|---------|---------|
| 🌐 **Auto Discovery** | UDP broadcast — finds peers on LAN automatically |
| 📁 **File Transfer** | Real-time progress bars, chunked transfer |
| 💬 **Encrypted Chat** | iMessage-style bubbles, AES-256-GCM |
| 🔒 **AES-256-GCM** | Every byte encrypted, every connection |
| 🔑 **RSA-2048** | Ephemeral key exchange per session |
| 🔐 **PIN Pairing** | 6-digit PIN with PBKDF2 brute-force protection |
| 🛡️ **LAN-Only** | RFC-1918 + APIPA enforcement — no WAN traffic |
| 📋 **Audit Log** | Structured JSON log of all events |

---

## 🚀 Quick Start

### Option A — Run from source
```bash
pip install -r requirements.txt
python main.py
```

### Option B — Build portable EXE
```bash
build.bat
# Output: dist\SecureLink.exe  (~23 MB, no Python needed)
```

---

## 📁 Project Structure

```
SecureLink/
├── main.py                     # Entry point
├── src/
│   ├── ui/
│   │   ├── app.py              # Main window (dark sidebar, tab nav)
│   │   ├── dashboard.py        # Peer discovery & connect
│   │   ├── transfer.py         # File send/receive with progress bars
│   │   ├── chat.py             # Encrypted LAN chat
│   │   ├── settings.py         # Config, paired devices, audit log
│   │   └── widgets.py          # Custom UI components
│   ├── network/
│   │   ├── discovery.py        # UDP broadcast peer discovery
│   │   ├── server.py           # TCP receive server
│   │   ├── client.py           # TCP send client
│   │   └── firewall.py         # LAN IP enforcement
│   ├── security/
│   │   ├── encryption.py       # AES-256-GCM + RSA-2048
│   │   ├── auth.py             # PIN pairing, PBKDF2, brute-force block
│   │   └── validator.py        # HMAC-SHA256 packet integrity
│   └── utils/
│       ├── config.py           # JSON config persistence
│       └── logger.py           # Structured audit log
├── assets/
│   └── icon.ico
├── build.bat                   # One-command PyInstaller build
└── requirements.txt
```

---

## 🔒 Security Architecture

```
Client                                    Server
  |                                          |
  |──── RSA-2048 Public Key Exchange ───────>|
  |<─── RSA-2048 Public Key ────────────────|
  |                                          |
  |──── AES-256 Session Key (RSA-encrypted)─>|
  |                                          |
  |══ AES-256-GCM Encrypted Channel ════════|
  |                                          |
  |──── Hello + Device ID ──────────────────>|
  |<─── PIN Challenge ───────────────────────|
  |──── PBKDF2-SHA256 PIN ──────────────────>|
  |<─── Pair OK ─────────────────────────────|
  |                                          |
  |══ Secure File / Chat Transfer ══════════|
```

- **Auto-block** after 3 wrong PIN attempts
- **LAN-only enforcement** — `169.254.x.x` (direct Ethernet APIPA) and RFC-1918 allowed; all public IPs rejected
- **HMAC-SHA256** packet integrity on every frame

---

## 🛠️ Requirements

- Python 3.10+
- `customtkinter >= 5.2`
- `cryptography >= 42.0`
- `Pillow >= 10.3`
- `pyinstaller >= 6.6`
- `psutil >= 5.9`

Install: `pip install -r requirements.txt`

---

## 📡 Ports Used

| Port | Protocol | Purpose |
|------|----------|---------|
| 55000 | TCP | File transfer & chat |
| 55001 | UDP | Peer discovery (broadcast) |

> **Windows Firewall**: Allow TCP 55000 inbound + UDP 55001 inbound on Private profile.

---

## 📄 License

MIT License — free to use, modify, and distribute.
