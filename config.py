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

MAX_PARALLEL = 10  # drives processed at the same time
VERSION = "1.3.0"
APP_NAME = "DiskWiper"
CONFIG_NAME = "config.json"
GITHUB_REPO = "AloneBown/DiskWiper"
AUTHOR = "AloneBown"
YEAR = "2026"
LICENSE_NAME = "GPL v3"

COLOR_CRITICAL = "#ff4d4d"
COLOR_INFO = "#3b8ed0"
COLOR_SUCCESS = "#2eb82e"
COLOR_TEXT_DIM = "#cccccc"

GRADE_COLORS = {
    "A+": "#2eb82e", "A": "#85e085", "B": "#ffcc00",
    "C": "#ff9933", "D": "#ff4d4d", "N/A": "#666666"
}
BG, SURFACE, SURFACE_HOVER = "#1b1f24", "#252a31", "#323945"
TEXT, MUTED, ACCENT, ACCENT_HOVER = "#e6e9ed", "#8b95a3", "#2f7d9e", "#3b97bd"
COLOR_FAINT = "#5a6370"  # dim text on the dark background
DANGER, DANGER_HOVER = "#b3261e", "#d13a30"
FONT = "Segoe UI"

import os, sys

def resource_path(name):
    # Bundled files (icon, SMART database) live next to config.py, or in _MEIPASS for PyInstaller
    return os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), name)
