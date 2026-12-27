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

import ctypes, mmap, os, secrets, shutil, time
from ctypes import wintypes as w
from gui.i18n import t

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateFileW.restype = w.HANDLE
k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
for fn in (k32.ReadFile, k32.WriteFile):
    fn.argtypes = [w.HANDLE, w.LPVOID, w.DWORD, ctypes.POINTER(w.DWORD), w.LPVOID]
k32.CloseHandle.argtypes = [w.HANDLE]

BLOCK = 4 * 1024 * 1024

def _pass(path, write, blocks, buf):
    access, mode = (0x40000000, 1) if write else (0x80000000, 3)
    # CREATE_NEW: never open a file or link that somebody else placed there
    flags = 0x20000000 | (0x80000000 if write else 0)
    handle = k32.CreateFileW(path, access, 0, None, mode, flags, None)
    if handle == w.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    ptr = (ctypes.c_char * BLOCK).from_buffer(buf)
    func, done = k32.WriteFile if write else k32.ReadFile, w.DWORD()
    try:
        start = time.perf_counter()
        for _ in range(blocks):
            if not func(handle, ptr, BLOCK, ctypes.byref(done), None) or done.value != BLOCK:
                raise ctypes.WinError(ctypes.get_last_error())
        return blocks * BLOCK / (time.perf_counter() - start) / 1e6
    finally:
        k32.CloseHandle(handle)

# Sequential speed via a temporary file, bypassing the Windows cache
def speed_test(drive_letter, size_mb=1024):
    root = f"{drive_letter.rstrip(':')}:\\"
    if shutil.disk_usage(root).free < size_mb * 1024 * 1024 * 1.1:
        raise OSError(t('not enough free space'))
    path = os.path.join(root, f"diskwiper_{secrets.token_hex(16)}.tmp")
    buf = mmap.mmap(-1, BLOCK)
    buf.write(os.urandom(BLOCK))
    try:
        write = _pass(path, True, size_mb // 4, buf)
        read = _pass(path, False, size_mb // 4, buf)
        return round(read), round(write)
    finally:
        if os.path.exists(path):
            os.remove(path)
