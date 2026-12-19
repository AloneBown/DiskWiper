# DiskWiper

Windows GUI tool for preparing used drives in bulk: reads drive health, assigns a condition class, wipes and partitions, and produces an inventory line.

## What it does

- **Condition class** (`A+` … `D`, `N/A`) from SMART: the lowest per-metric grade wins and the limiting metric is reported (power-on hours, starts, SSD life, written/read volume, reallocated/pending sectors).
- **1C line** in one click: `Model - Serial` and `Класс (X), YН, Z%` with reasons when below A. Always in Russian, regardless of UI language.
- **SMART where Windows gives none:** direct NVMe reading, plus bundled `smartctl` for USB enclosures and RAID (tries the common USB bridge modes automatically).
- **Batch wiping:** up to 10 drives in parallel (`MAX_PARALLEL` in `config.py`) with per-drive and overall ETA; the window stays responsive. The OS drive is never offered.

## Install

Download `DiskWiper.exe` from Releases and run it. It asks for administrator rights (required for SMART and raw disk access). Settings are stored in `%APPDATA%\DiskWiper\`.

From source (Python 3.10+, elevated terminal):
```bash
pip install customtkinter pillow qrcode
python main.py
```

Build (`build.bat` runs the same; `smartctl/` and `icon.ico` are bundled):
```bash
pip install nuitka zstandard ordered-set
python -m nuitka --onefile --assume-yes-for-downloads --enable-plugin=tk-inter ^
  --include-package=customtkinter --include-package-data=customtkinter ^
  --windows-console-mode=disable --windows-uac-admin --windows-icon-from-ico=icon.ico ^
  --include-data-files=icon.ico=icon.ico --include-data-files=smart_db.json=smart_db.json ^
  --include-data-dir=smartctl=smartctl --output-filename=DiskWiper.exe main.py
```

## Usage

1. Tick drives (checkbox or name). Class badges load in the background; **Refresh** re-reads them.
2. Pick the file system per drive (or **Partitions** for a custom layout) and the wipe method.
3. **WIPE**, check the list in the dialog, confirm. **Stop** aborts all running wipes.

Per-drive buttons: **SMART** (attributes, QR), **1C**, **Speed** (sequential read/write, 1 GB temp file).

| Method | Steps |
|---|---|
| Quick | `diskpart clean`, create partition(s), quick format, assign letter |
| Zeros / Random | `clean`, one raw pass over `\\.\PhysicalDriveN`, then partitioning |
| 3 passes | zeros, `0xFF`, random, then partitioning |

Raw writes use 4 MiB unbuffered blocks and keep the PC awake. Random data comes from a shared 32 MiB `os.urandom` pool read at a different offset per block. There is no verification pass.

**Partitions:** up to 6, sized in percent (the last takes the remainder), NTFS / FAT32 / exFAT / RAW. More than one partition converts the disk to GPT; FAT32 over 32 GB is rejected. Without a custom label Windows keeps its default volume name.

**SMART sources, in order:** NVMe health log (IOCTL), WMI ATA, `smartctl`, Windows storage counters. ATA names come from `smart_db.json`; at startup the program downloads the current copy from this repository and checks GitHub for a newer release.

## Configuration

`%APPDATA%\DiskWiper\config.json` (also in the ⚙ window):

| Key | Meaning |
|---|---|
| `usb` | show USB drives |
| `details` | extended view: serial, FS and class on a second line |
| `disk0` | list the system disk too (always locked) |
| `debug` | verbose log |
| `lang` | `ru`, `uk`, `en` (UI and SMART names) |
| `window_size` | window size |
| `fs`, `method` | last chosen file system and wipe method (defaults) |

## Safety and limitations

- System drives (`IsBoot`, `IsSystem`, `SystemDrive`) are locked; if detection fails, all drives are locked.
- Drives are identified by `UniqueId` + serial + size, not by number, and re-checked right before and after a raw pass; a mismatch aborts the job.
- Overwriting is **not reliable sanitization for SSD/NVMe** and wears them. ATA Secure Erase / NVMe Sanitize are not implemented.
- A USB bridge that passes no SMART commands cannot be read. Windows only.

Diagnostics for SMART problems (elevated; writes `nvme_diag.txt`):
```bash
python -m tools.nvme_diag
```

## Layout

```
main.py     window, entry point        config.py   constants, palette
backend/    SMART + grading, safety, partition, erase, nvme, smartctl, speedtest, report, jobs
gui/        SMART window, settings, layout editor, theme, i18n
tools/      nvme_diag, updater         smartctl/   bundled smartmontools (GPL, with COPYING)
```

## License

GNU GPL v3, see `LICENSE`. The bundled smartmontools is GPL as well; its `COPYING` ships in `smartctl/`.

**Wiping destroys data permanently. Check the drive list before confirming.**