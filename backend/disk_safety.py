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

import json

# Disks holding the running Windows or bootloader; None means detection failed
def system_disk_numbers(core):
    out = core._run_ps(
        "$n=@(Get-Disk | Where-Object {$_.IsBoot -or $_.IsSystem} | ForEach-Object Number);"
        "$n+=(Get-Partition -DriveLetter $env:SystemDrive[0]).DiskNumber;"
        "$n | Sort-Object -Unique")
    nums = {int(x) for x in out.split() if x.isdigit()}
    return nums or None

def list_disks(core, show_usb=True):
    system = system_disk_numbers(core)
    if system is None:
        return []
    return [d for d in core.get_disk_list(show_usb, show_disk0=True)
            if int(d["Number"]) not in system]

# Disk numbers can change after replugging, so disks are identified by these fields
def disk_key(d):
    return (str(d.get("UniqueId") or ""), str(d.get("SerialNumber") or "").strip(), int(d.get("Size") or 0))

def still_same_disk(core, d):
    out = core._run_ps(f"Get-Disk -Number {int(d['Number'])} | "
                       "Select-Object UniqueId,SerialNumber,Size | ConvertTo-Json -Compress")
    try:
        return disk_key(json.loads(out)) == disk_key(d)
    except (ValueError, TypeError):
        return False

class Selection:
    def __init__(self):
        self.keys = set()

    def set(self, disk, checked):
        (self.keys.add if checked else self.keys.discard)(disk_key(disk))

    def restore(self, disks):
        all_keys = [disk_key(d) for d in disks]
        self.keys &= set(all_keys)
        return {d["Number"] for d, k in zip(disks, all_keys)
                if k in self.keys and all_keys.count(k) == 1}
