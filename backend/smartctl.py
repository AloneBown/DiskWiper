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

import json, os, subprocess
import config
from backend.nvme import to_attributes

# USB bridges need a specific pass-through type; "auto" covers internal disks and many bridges
USB_TYPES = ["auto", "sat", "sntjmicron", "sntrealtek", "sntasmedia", "usbjmicron", "usbsunplus", "usbcypress"]
NO_WINDOW = 0x08000000
_working = {}  # disk number -> device type that worked last time
_models = {}   # disk number -> model name reported by the drive itself

def find_smartctl():
    candidates = [config.resource_path(os.path.join("smartctl", "smartctl.exe")),
                  r"C:\Program Files\smartmontools\bin\smartctl.exe"]
    return next((p for p in candidates if os.path.exists(p)), None)

def _query(exe, number, dev_type):
    # /dev/pdN is smartctl's name for \\.\PhysicalDriveN
    cmd = [exe, "--json", "-a", f"/dev/pd{int(number)}"] + ([] if dev_type == "auto" else ["-d", dev_type])
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=10, creationflags=NO_WINDOW)
        return json.loads(res.stdout)  # smartctl sets exit-status bits even on usable output
    except (OSError, subprocess.SubprocessError, ValueError):
        return None

def _parse(data):
    """("ata", raw rows) or ("nvme", attributes); None if the reply has no SMART data."""
    nvme = data.get("nvme_smart_health_information_log")
    if nvme:
        rows = [
            (9, "Power On Hours", nvme.get("power_on_hours", 0)),
            (12, "Power Cycle Count", nvme.get("power_cycles", 0)),
            (194, "Temperature", nvme.get("temperature", 0)),
            (231, "PercentageUsed", nvme.get("percentage_used", 0)),
            (232, "Available Reserved Space", nvme.get("available_spare", 0)),
            (192, "Unsafe Shutdown Count", nvme.get("unsafe_shutdowns", 0)),
            (187, "Media Errors", nvme.get("media_errors", 0)),
            (1001, "BytesWrittenTotal", nvme.get("data_units_written", 0) * 512000),
            (1002, "BytesReadTotal", nvme.get("data_units_read", 0) * 512000),
        ]
        return "nvme", to_attributes(rows)
    table = data.get("ata_smart_attributes", {}).get("table")
    if table:
        return "ata", [{"ID": a["id"], "Value": a["value"], "Worst": a["worst"], "Raw": a["raw"]["value"]}
                       for a in table]
    return None

def read(number, usb=False):
    exe = find_smartctl()
    if not exe:
        return None
    types = USB_TYPES if usb else ["auto"]
    if _working.get(number) in types:  # try the type that worked before first
        types = [_working[number]] + [t for t in types if t != _working[number]]
    for dev_type in types:
        data = _query(exe, number, dev_type)
        result = _parse(data) if data else None
        if result:
            _working[number] = dev_type
            _models[number] = str(data.get("model_name") or "").strip()
            return result
    _working.pop(number, None)
    return None

def model(number):
    return _models.get(number, "")
