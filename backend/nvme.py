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

import ctypes, struct
from ctypes import wintypes as w

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateFileW.restype = w.HANDLE
k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
k32.DeviceIoControl.argtypes = [w.HANDLE, w.DWORD, w.LPVOID, w.DWORD, w.LPVOID, w.DWORD,
                                ctypes.POINTER(w.DWORD), w.LPVOID]
k32.CloseHandle.argtypes = [w.HANDLE]

# NVMe SMART/Health log (page 0x02), requires administrator rights
def read_health_log(number, trace=None):
    say = trace.append if trace is not None else (lambda _: None)
    for access in (0xC0000000, 0):
        handle = k32.CreateFileW(rf"\\.\PhysicalDrive{int(number)}", access, 3, None, 3, 0, None)
        if handle == w.HANDLE(-1).value:
            say(f"open {access:#x}: ошибка Windows {ctypes.get_last_error()}")
            continue
        try:
            for prop, sub in ((50, 0), (49, 0), (50, 0xFFFFFFFF)):
                query = struct.pack("<12I", prop, 0, 3, 2, 0x02, sub, 40, 512, 0, 0, 0, 0) + bytes(512)
                buf = ctypes.create_string_buffer(query, len(query))
                got = w.DWORD()
                ok = k32.DeviceIoControl(handle, 0x002D1400, buf, len(query), buf, len(query),
                                         ctypes.byref(got), None)
                data = buf.raw[48:560]
                if ok and got.value >= 560 and any(data):
                    say(f"IOCTL prop={prop} sub={sub:#x}: OK")
                    return data
                say(f"IOCTL prop={prop} sub={sub:#x}: ok={ok}, байт={got.value}, ошибка={ctypes.get_last_error()}")
        finally:
            k32.CloseHandle(handle)
    return None

def to_attributes(rows):
    return [{"ID": i, "Name": n, "Value": "-", "Worst": "-", "Raw": str(v), "Raw_Int": v}
            for i, n, v in rows]

def smart_attributes(number):
    log = read_health_log(number)
    if not log or not any(log):
        return []
    num = lambda off: int.from_bytes(log[off:off + 16], "little")
    return to_attributes([
        (9, "Power On Hours", num(128)),
        (12, "Power Cycle Count", num(112)),
        (194, "Temperature", max(0, int.from_bytes(log[1:3], "little") - 273)),
        (231, "PercentageUsed", log[5]),
        (232, "Available Reserved Space", log[3]),
        (192, "Unsafe Shutdown Count", num(144)),
        (187, "Media Errors", num(160)),
        (1001, "BytesWrittenTotal", num(48) * 512000),
        (1002, "BytesReadTotal", num(32) * 512000),
    ])
