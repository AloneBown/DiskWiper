# DiskWiper

A robust, graphical interface for Windows disk management, diagnostics, speed testing, and secure wiping.

## Overview

DiskWiper provides a secure and intuitive Graphical User Interface (GUI) for the native Windows `diskpart` utility and low-level drive operations. It allows system administrators, technicians, and power users to efficiently wipe, partition, benchmark, diagnose, and format multiple storage drives simultaneously without relying on the command-line interface.

## Key Features

### Dynamic Hardware Detection & Persistent Selection
- Real-time monitoring of connected storage devices
- Automatic refresh on drive insertion or removal
- **Checkbox & FS preservation**: selected drives and filesystem choices are retained across list refreshes (identified by `UniqueId`, serial number, and capacity rather than volatile disk numbers)

### S.M.A.R.T. Diagnostics, NVMe Support & Grading
- Direct **M.2 NVMe** S.M.A.R.T. reading (with fallback to legacy Windows/RAID/Intel RST methods when needed; includes `nvme_diag.py` for troubleshooting)
- Integrated low-level health monitoring, including:
  - Power-On Hours
  - Reallocated Sectors
  - Wear Leveling / Percentage Used
  - Total Bytes Written (TBW) / Read
  - Temperature and error counters
- Assigns an overall drive health grade from **A+ to D**
- **Color-coded grade badges** displayed next to the drive name in standard view (A+/A green, B yellow, C orange, D red, N/A gray), or alongside the serial number in extended info mode

### Multi-Drive Parallel Wiping & Overwrite Modes
- Concurrent execution of **up to 4 drives simultaneously** (with queuing for additional drives and a single active operation per disk)
- Four selectable wipe methods:
  - **Quick** — standard `diskpart` clean and format
  - **Zeros** — single-pass zero-fill overwrite
  - **Random** — single-pass random data overwrite
  - **3-Pass (DoD 5220.22-M style)** — zeros, ones, and random data
- Real-time **ETA calculation** per drive (pass number, percentage, remaining time) and an overall ETA in the bottom bar
- **Stop button** to safely abort ongoing wipe operations (and sleep prevention during active writes)

### Custom Partition Layout Editor
- Visual **slider-based layout editor** (up to 6 partitions per drive)
- Percentage-based sizing so a single scheme adapts to drives of different capacities
- Supported filesystems: **NTFS**, **FAT32**, **exFAT**, and **RAW** (unformatted)
- Pre-flight check blocks FAT32 partitions larger than 32 GB
- Uses default Windows volume naming by default (custom labels can be optionally specified per partition in the layout editor)

### Sequential Speed Test
- Built-in **Speed** button per drive
- Measures sequential read and write speeds using a 1 GB temporary file bypassing the Windows cache, then automatically removes it (requires an existing formatted partition with a drive letter)

### Inventory & 1C Reporting
- Generates scannable QR codes (Serial Number, Model, and health metrics)
- **1C Export button** copies formatted inventory strings directly to the clipboard (`Model - Serial Number` and `Класс (X), YН, Z%`, including downgrade reasons for grades below A)

### Failsafe Mechanisms
- **Smart System Disk Detection**: automatically detects and locks the active OS drive using `IsBoot`, `IsSystem`, and `SystemDrive` checks (no longer hardcoded to Disk 0—if Windows is on Disk 1, Disk 0 can be safely wiped)
- Locks out all drives if the system disk cannot be reliably identified
- Re-verifies disk identity (`UniqueId`, serial, size) before executing destructive `diskpart` or raw overwrite commands
- Blocks checkboxes, speed tests, and duplicate operations for drives currently being wiped
- Confirmation dialog lists all target drives, selected wipe mode, filesystems, and partition layout; warns before closing the app during active operations

### Localization
- Built-in language switcher: **English**, **Russian**, and **Ukrainian** (covers both the UI and S.M.A.R.T. attributes)

### Persistent Configuration
Automatically saves and restores preferences in `%APPDATA%\DiskWiper\config.json`:
- Selected UI language
- Last used filesystem and wipe mode
- USB visibility mode
- Extended metadata mode
- System disk visibility toggle (`Show System Disk (locked)`)

## Usage Guide

1. **Identify the Target Drive(s)**
   Locate the designated drive(s) in the inventory list and verify:
   - Capacity and Disk Number
   - Friendly Name and Health Grade badge
   - Serial Number and Filesystem (in extended view)
2. **Configure Wipe Options**
   - Select one or more drives using checkboxes (or click the drive name)
   - Choose the desired **filesystem** (NTFS / FAT32 / exFAT) or open **Partitions** to configure multiple partitions with sliders
   - Choose the **wipe mode** (Quick, Zeros, Random, or 3-Pass)
3. **Execute**
   - Click the **WIPE** button
   - Review the confirmation prompt listing target drives, wipe mode, and layout
   - Confirm the destructive action
4. **Monitor & Completion**
   - Track progress, pass count, and ETA directly in each drive row, the bottom status bar, and the execution log
   - Use **Stop** at any time to abort active overwrite operations
   - Once completed, the drive is partitioned, formatted, and ready for use

## Building from Source

### Prerequisites
- Python 3.x installed and added to system `PATH`

### Dependencies
Install required packages:
```bash
pip install customtkinter pillow qrcode
```

### Option 1: Nuitka (Recommended — Faster Startup Single `.exe`)
```bash
pip install nuitka zstandard ordered-set
python -m nuitka --onefile --assume-yes-for-downloads --windows-console-mode=disable --windows-uac-admin --enable-plugin=tk-inter --include-package=customtkinter --include-package-data=customtkinter --output-filename=DiskWiper.exe main.py
```
*(Replace `--onefile` with `--standalone` for a folder build. Add `--windows-icon-from-ico=icon.ico` to embed a custom icon.)*

### Option 2: PyInstaller
Generate a portable folder build with embedded UAC administrator manifest:
```bash
pip install pyinstaller
pyinstaller --noconfirm --onedir --windowed --uac-admin --collect-all "customtkinter" --name "DiskWiper" main.py
```

## Technical Specifications

| Component | Technology / Detail |
| :--- | :--- |
| **Core Engine** | Python 3, Windows PowerShell, native `diskpart`, raw disk I/O |
| **Interface** | CustomTkinter (Compact Dark UI, multi-language) |
| **Architecture** | Asynchronous multi-threading (up to 4 concurrent disk jobs) |
| **Permissions** | Requires elevated Administrator privileges (UAC) |

## Security Warning

**CRITICAL:**
This software performs irreversible, destructive operations.
Executing a wipe or overwrite command will result in permanent loss of all data on the selected storage device(s).
Always double-check your selection, partition layout, and wipe mode before proceeding.

## License

This project is distributed under the GNU GPL v3 License.
See the `LICENSE` file for full terms and conditions.