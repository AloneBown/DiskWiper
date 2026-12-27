# DiskWiper
# Copyright (C) 2026 AloneBown
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
# See the GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.
# DO NOT REMOVE THIS HEADER

import ctypes, msvcrt, os, subprocess, tempfile
from ctypes import wintypes as w
from backend import winpaths
from backend.disk_safety import system_disk_numbers, still_same_disk
from backend.erase import overwrite
from gui.i18n import t

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateFileW.restype = w.HANDLE
k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]

FS = {"ntfs", "fat32", "exfat", "raw"}

def build_script(number, layout):
    cmds = [f"select disk {int(number)}", "clean"]
    if len(layout) > 1:
        cmds.append("convert gpt")
    for i, (size, fs, label) in enumerate(layout):
        fs = fs.lower()
        if fs not in FS:
            raise ValueError(f"{t('Unknown file system')}: {fs}")
        if size is None and i != len(layout) - 1:
            raise ValueError(t('Only the last partition can take the remainder'))
        create = "create partition primary" + (f" size={int(size)}" if size else "")
        # RAW: create the partition without formatting or a drive letter
        if fs == "raw":
            cmds.append(create)
            continue
        label = label or ""  # no label: Windows shows its default name
        label = label.replace('"', "").replace("\n", " ")[:11 if fs != "ntfs" else 32]
        cmds.append(create)
        cmds.append(f"format fs={fs} quick" + (f' label="{label}"' if label else ""))
        cmds.append("assign")
    return "\n".join(cmds + ["exit"])

def _open_locked(path):
    # Read sharing only: nobody can change, replace or delete the file while it is open
    handle = k32.CreateFileW(path, 0x80000000, 1, None, 3, 0, None)
    if handle == w.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    return os.fdopen(msvcrt.open_osfhandle(handle, os.O_RDONLY), "rb")

# /s, not stdin: only a script makes diskpart stop at the first error and return its code
def _diskpart(core, script):
    data = script.replace("\n", "\r\n").encode("cp866", errors="replace")
    fd, path = tempfile.mkstemp(suffix=".txt", dir=winpaths.temp_dir())
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        with _open_locked(path) as locked:
            if locked.read() != data:
                raise OSError("the diskpart script was changed by another program")
            return subprocess.run([winpaths.diskpart(), "/s", path], capture_output=True, text=True,
                                  encoding="cp866", creationflags=core.CREATE_NO_WINDOW)
    finally:
        os.remove(path)

def fmt_time(seconds):
    return f"{seconds // 3600}:{seconds // 60 % 60:02}:{seconds % 60:02}"

def wipe_disk(core, disk, layout, log, method="quick", cancel=None, status=lambda text, eta: None):
    num = int(disk["Number"])
    # Safety: never touch the system disk, and re-check identity before writing
    system = system_disk_numbers(core)
    if system is None or num in system:
        log(f"[ERR] Disk {num}: {t('system disk or the safety check failed')}", "error")
        return False
    script = build_script(num, layout)
    if cancel and cancel.is_set():
        return False
    if not still_same_disk(core, disk):
        log(f"[ERR] Disk {num}: {t('the drive changed, refresh the list')}", "error")
        return False
    log(f"[*] Disk {num}: {t('started')}", "info")
    if method != "quick":
        if _diskpart(core, f"select disk {num}\nclean\nexit").returncode != 0:
            log(f"[ERR] Disk {num}: {t('clean failed')}", "error")
            return False
        def progress(n, total, pct, eta, milestone):
            text = f"{n}/{total} {pct}% ETA {fmt_time(eta)}"
            status(text, eta)
            if milestone:
                log(f"[*] Disk {num}: {text}", "info")
        try:
            overwrite(num, int(disk["Size"]), method, cancel,
                      progress,
                      lambda: still_same_disk(core, disk))
        except OSError as e:
            log(f"[ERR] Disk {num}: {t('overwrite did not finish')}: {e}", "error")
            return False
        if not still_same_disk(core, disk):
            log(f"[ERR] Disk {num}: {t('the drive changed, partitioning cancelled')}", "error")
            return False
    res = _diskpart(core, script)
    ok = res.returncode == 0
    tail = "" if ok else " " + res.stdout.strip()[-300:]
    log(f"[{'OK' if ok else 'ERR'}] Disk {num}{tail}", "success" if ok else "error")
    return ok
