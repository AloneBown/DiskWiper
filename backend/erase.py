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

import ctypes, mmap, os, threading, time
from ctypes import wintypes as w
from gui.i18n import t

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateFileW.restype = w.HANDLE
k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
k32.WriteFile.argtypes = [w.HANDLE, w.LPVOID, w.DWORD, ctypes.POINTER(w.DWORD), w.LPVOID]
k32.CloseHandle.argtypes = [w.HANDLE]

BLOCK = 4 * 1024 * 1024
POOL = 32 * 1024 * 1024
_pool, _pool_array, _pool_lock = None, None, threading.Lock()

def _random_pool():
    # One shared random buffer. Calling os.urandom for every 4 MiB block holds the GIL
    # and makes the window lag when many drives are written at once
    global _pool, _pool_array
    with _pool_lock:
        if _pool is None:
            _pool = mmap.mmap(-1, POOL)
            _pool.write(os.urandom(POOL))
            _pool_array = (ctypes.c_char * POOL).from_buffer(_pool)
        return ctypes.addressof(_pool_array)

PASSES = {"zero": [0], "random": [None], "three": [0, 0xFF, None]}

# Full overwrite of a cleaned disk; verify() runs after opening, before the first write
def overwrite(number, size, method, cancel, progress, verify):
    handle = k32.CreateFileW(rf"\\.\PhysicalDrive{int(number)}", 0x40000000, 3, None, 3,
                             0xA0000000, None)
    if handle == w.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    buf = mmap.mmap(-1, BLOCK)
    ptr = (ctypes.c_char * BLOCK).from_buffer(buf)
    k32.SetThreadExecutionState(0x80000001)
    try:
        if not verify():
            raise OSError(t('the drive changed'))
        passes = PASSES[method]
        start, reported = time.monotonic(), 0
        for n, fill in enumerate(passes, 1):
            if n > 1:
                k32.SetFilePointerEx(handle, ctypes.c_longlong(0), None, 0)
            if fill is not None:
                buf[:] = bytes([fill]) * BLOCK
            written, shown, done = 0, 0, w.DWORD()
            while written < size:
                if cancel.is_set():
                    raise InterruptedError(t('stopped by the user'))
                chunk = min(BLOCK, size - written)
                source = ptr
                if fill is None:  # page-aligned window of the pool, a different one for every block
                    offset = (int(number) * 104729 + written // BLOCK * 7919) * 4096 % (POOL - BLOCK)
                    source = ctypes.c_void_p(_random_pool() + offset)
                if not k32.WriteFile(handle, source, chunk, ctypes.byref(done), None) or done.value != chunk:
                    raise ctypes.WinError(ctypes.get_last_error())
                written += chunk
                percent = written * 100 // size
                now, milestone = time.monotonic(), percent >= shown + 10
                if milestone or now - reported >= 2:
                    reported = now
                    if milestone:
                        shown = percent - percent % 10
                    done_all = (n - 1) * size + written
                    eta = (now - start) * (len(passes) * size - done_all) / done_all
                    progress(n, len(passes), percent, int(eta), milestone)
    finally:
        k32.SetThreadExecutionState(0x80000000)
        k32.CloseHandle(handle)
