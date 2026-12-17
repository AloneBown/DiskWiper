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

def disk_title(disk, info):
    return f"[{info['grade']}] {str(disk.get('FriendlyName', '')).strip()}"

def reasons(info):
    text = {
        "hours": f"наработка {info.get('hours')} ч",
        "starts": f"включений {info.get('starts')}",
        "health_pct": f"ресурс {info.get('health_pct')}%",
        "writes_gb": f"записано {info.get('writes_gb')} ГБ",
        "reads_gb": f"прочитано {info.get('reads_gb')} ГБ",
        "realloc": f"переназначенные сектора: {info.get('realloc')}",
        "pending": f"нестабильные сектора: {info.get('pending')}",
    }
    bad = [k for k, g in info.get("vectors", {}).items() if g in ("B", "C", "D")]
    if not bad and info.get("grade") in ("B", "C", "D"):
        bad = [info.get("trigger")]
    return ", ".join(text[k] for k in bad if k in text)

def text_1c(disk, info):
    name = f"{str(disk.get('FriendlyName', '')).strip()} - {str(disk.get('SerialNumber') or '').strip()}"
    if info["grade"] == "N/A":
        return name, "Класс (N/A): SMART не прочитан"
    desc = f"Класс ({info['grade']}), {info['hours']}Н"
    if info.get("is_ssd"):
        desc += f", {info['health_pct']}%"
    why = reasons(info)
    return name, desc + (f" ({why})" if why else "")

def copy_to_clipboard(app, text):
    app.clipboard_clear()
    app.clipboard_append(text)
