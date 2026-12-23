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

from gui import i18n
from gui.i18n import t

def disk_title(disk, info):
    return f"[{info['grade']}] {str(disk.get('FriendlyName', '')).strip()}"

# SMART attribute names in downgrade reasons stay in English in every UI language
REASON_NAMES = {
    "hours": ("Power On Hours", ""),
    "starts": ("Power Cycle Count", ""),
    "health_pct": ("SSD Life Left", "%"),
    "writes_gb": ("Total Host Writes", " GB"),
    "reads_gb": ("Total Host Reads", " GB"),
    "realloc": ("Reallocated Sector Count", ""),
    "pending": ("Current Pending Sector Count", ""),
}

def reasons(info):
    bad = [k for k, g in info.get("vectors", {}).items() if g in ("B", "C", "D")]
    if not bad and info.get("grade") in ("B", "C", "D"):
        bad = [info.get("trigger")]
    return ", ".join(f"{REASON_NAMES[k][0]}: {info.get(k)}{REASON_NAMES[k][1]}" for k in bad if k in REASON_NAMES)

def text_1c(disk, info):
    name = f"{str(disk.get('FriendlyName', '')).strip()} - {str(disk.get('SerialNumber') or '').strip()}"
    label = t("Class")
    if info["grade"] == "N/A":
        return name, f"{label} (N/A): {t('SMART not read')}"
    hours_unit = "Н" if i18n.LANG in ("ru", "uk") else "h"
    desc = f"{label} ({info['grade']}), {info['hours']}{hours_unit}"
    if info.get("is_ssd"):
        desc += f", {'?' if info['health_pct'] is None else info['health_pct']}%"
    why = reasons(info)
    return name, desc + (f" ({why})" if why else "")

def copy_to_clipboard(app, text):
    app.clipboard_clear()
    app.clipboard_append(text)
