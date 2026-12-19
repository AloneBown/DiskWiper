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

import ctypes
from backend.disk_core import DiskCore
from backend.nvme import read_health_log
from backend import smartctl

core = DiskCore()
lines = [f"admin: {bool(ctypes.windll.shell32.IsUserAnAdmin())}"]
for d in core.get_disk_list(show_usb=True, show_disk0=True):
    n = d["Number"]
    lines.append(f"\nDisk {n}: {d['FriendlyName']} | bus={d.get('BusType')} | media={d.get('MediaType')}")
    trace = []
    log = read_health_log(n, trace)
    lines += trace
    lines.append(f"nvme: {'OK' if log else 'нет'}")
    lines.append(f"wmi ata: {len(core._get_smart_legacy(n))} атрибутов")
    lines.append(f"smartctl: {smartctl.find_smartctl()} -> {smartctl.read(n, d.get('BusType') == 'USB')}")
    lines.append(f"windows counters: {[(a['Name'], a['Raw']) for a in core._get_smart_fallback(n)]}")
report = "\n".join(lines)
print(report)
open("nvme_diag.txt", "w", encoding="utf-8").write(report)
input("\nСохранено в nvme_diag.txt. Enter для выхода")
