@echo off
echo ======================================================
echo   SecureLink - Build Script
echo ======================================================
echo.

:: Step 1 — Install dependencies
echo [1/4] Installing dependencies...
pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo       Done.

:: Step 2 — Generate icon
echo [2/4] Generating icon...
python make_icon.py
echo       Done.

:: Step 3 — Build exe
echo [3/4] Building portable EXE with PyInstaller...
pyinstaller ^
  --onefile ^
  --windowed ^
  --name "SecureLink" ^
  --icon "assets\icon.ico" ^
  --add-data "assets;assets" ^
  --hidden-import customtkinter ^
  --hidden-import PIL ^
  --hidden-import PIL.Image ^
  --hidden-import PIL.ImageDraw ^
  --hidden-import cryptography ^
  --hidden-import cryptography.hazmat.primitives ^
  --hidden-import cryptography.hazmat.primitives.ciphers.aead ^
  --hidden-import cryptography.hazmat.primitives.asymmetric.rsa ^
  --hidden-import cryptography.hazmat.primitives.asymmetric.padding ^
  --hidden-import cryptography.hazmat.primitives.hashes ^
  --hidden-import cryptography.hazmat.primitives.serialization ^
  --hidden-import cryptography.hazmat.primitives.kdf.hkdf ^
  --hidden-import pystray ^
  --hidden-import psutil ^
  --collect-all customtkinter ^
  --collect-all PIL ^
  --noconfirm ^
  main.py

if %errorlevel% neq 0 (
    echo ERROR: PyInstaller build failed
    pause
    exit /b 1
)

:: Step 4 — Verify
echo [4/4] Build complete!
echo.
echo ======================================================
echo   OUTPUT: dist\SecureLink.exe
echo   This is a portable, standalone executable.
echo   Copy it to any Windows 11 machine - no install needed.
echo ======================================================
echo.
pause
