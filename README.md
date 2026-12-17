# DiskWiper

Windows GUI utility for disk wiping, partitioning, diagnostics, and speed testing.

## Features
- **Hardware & Selection:** Real-time drive detection; preserves checkboxes and FS selection (tracked by `UniqueId`, serial, and size).
- **S.M.A.R.T. & NVMe:** Direct M.2 NVMe reading (with legacy/RAID fallback and `nvme_diag.py`). Color-coded grades (**A+ to D**) in the drive name or extended info.
- **Parallel Wipe & ETA:** Up to **4 drives at once**. Modes: Quick, Zeros, Random, 3-Pass. Real-time ETA per drive, overall ETA, Stop button, and sleep prevention.
- **Partition Layout:** Slider editor for up to 6 partitions (`NTFS`, `FAT32`, `exFAT`, `RAW`) by percentage. Blocks FAT32 > 32 GB. Uses default Windows volume names unless custom labels are set.
- **Speed Test:** Sequential read/write benchmark (1 GB temp file, bypasses Windows cache).
- **Inventory & 1C:** QR code generation + one-click clipboard copy for 1C (`Model - SN` and `Класс (X), YН, Z%` with downgrade reasons).
- **Safety:** Locks the active OS drive (`IsBoot` / `IsSystem` / `SystemDrive`), not hardcoded Disk 0. Re-verifies disk identity before wiping.
- **UI & Config:** Compact dark theme, EN/RU/UK languages (UI + S.M.A.R.T.), saves preferences in `%APPDATA%\DiskWiper\config.json`.

## Usage
1. Select target drive(s) (click checkbox or name).
2. Pick filesystem (or open **Partitions**) and wipe mode.
3. Click **WIPE**, verify the confirmation dialog, and confirm.
4. Monitor progress/ETA or click **Stop** to abort.

## Build
```bash
pip install customtkinter pillow qrcode
```

**Nuitka (recommended):**
```bash
pip install nuitka zstandard ordered-set
python -m nuitka --onefile --assume-yes-for-downloads --windows-console-mode=disable --windows-uac-admin --enable-plugin=tk-inter --include-package=customtkinter --include-package-data=customtkinter --output-filename=DiskWiper.exe main.py
```

**PyInstaller:**
```bash
pip install pyinstaller
pyinstaller --noconfirm --onedir --windowed --uac-admin --collect-all "customtkinter" --name "DiskWiper" main.py
```

## Warning
Destructive operations cause permanent data loss. Always double-check selected drives before wiping.

## License
GNU GPL v3 — see `LICENSE`.