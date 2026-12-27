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


import ctypes, os

# Paths come from the Windows API: %SystemRoot% can be overridden by the user who starts the program
def _windows_dir():
    buf = ctypes.create_unicode_buffer(260)
    if not ctypes.WinDLL("kernel32").GetSystemWindowsDirectoryW(buf, len(buf)):
        raise OSError("cannot locate the Windows directory")
    return buf.value

def powershell():
    return os.path.join(_windows_dir(), "System32", "WindowsPowerShell", "v1.0", "powershell.exe")

def diskpart():
    return os.path.join(_windows_dir(), "System32", "diskpart.exe")

def explorer():
    return os.path.join(_windows_dir(), "explorer.exe")

def temp_dir():
    return os.path.join(_windows_dir(), "Temp")
