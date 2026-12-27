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


"""Resolve remaining SSD life (0-100) from a SMART attribute list."""
import re

# attribute name -> direction; "used" attributes count up, "remaining" count down
_USED = re.compile(r"(life|wear|endur).*(used|consumed)|(used|consumed).*(life|wear|endur)", re.I)
_LEFT = re.compile(r"(remain|left|health|wearout|wear.?leveling|ssd.?life)", re.I)
# names that contain life-like words but are not a percentage
_NOT_LIFE = re.compile(r"(write|read|uecc|ps\d|exit|entry|reserve|spare|bad|erase fail|program fail)", re.I)

# ids that are accepted by name when the vendor DB has no entry
_KNOWN_IDS = {169, 173, 177, 202, 230, 231, 233}


def _num(x):
    try:
        return int(float(str(x).split("/")[0]))
    except (ValueError, TypeError):
        return None


def _pct(v):
    return v if v is not None and 0 <= v <= 100 else None


def _from_attr(a):
    """Return remaining % for one attribute, or None if it is not a usable life attribute."""
    if a.get("Life_Raw"):
        # some controllers keep the percentage in raw and round the normalized value
        return _pct(_num(a.get("Raw_Int", a.get("Raw"))))
    offset = a.get("Life_Offset")
    if offset is not None:
        # vendor scale where the normalized value is life + offset (checked per model in smart_db.json)
        v = _num(a.get("Value"))
        return _pct(v + offset) if v is not None else None
    name = str(a.get("Name", ""))
    if _NOT_LIFE.search(name) and not re.search("wear.?leveling", name, re.I):
        return None
    used = bool(_USED.search(name))
    if not used and not _LEFT.search(name):
        return None
    if used:
        raw = _pct(_num(a.get("Raw")))
        if raw is not None:
            return 100 - raw
        return None
    # remaining: normalized value only; 253/255 style placeholders are rejected
    return _pct(_num(a.get("Value")))


def resolve(attrs):
    """Return (life_percent | None, source_name). Never guesses 100 when nothing is found."""
    tiers = {0: [], 1: [], 2: []}
    for a in attrs:
        name = str(a.get("Name", ""))
        if name in ("Wear", "PercentageUsed"):
            used = _num(a.get("Raw"))
            if used is not None:
                tiers[0].append((max(0, 100 - used), name))
            continue
        life = _from_attr(a)
        if life is None:
            continue
        if a.get("Is_Life_Attr"):
            tiers[1].append((life, name))
        elif a.get("ID") in _KNOWN_IDS or _LEFT.search(name) or _USED.search(name):
            tiers[2].append((life, name))
    for tier in (0, 1, 2):
        if tiers[tier]:
            return min(tiers[tier])  # pessimistic when several candidates agree on priority
    return None, ""
