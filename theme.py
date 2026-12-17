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

import ctypes, os, sys
import customtkinter as ctk
import config as c

def apply():
    colors = {
        "CTk": {"fg_color": c.BG}, "CTkToplevel": {"fg_color": c.BG},
        "CTkFrame": {"fg_color": c.SURFACE, "top_fg_color": c.SURFACE},
        "CTkButton": {"fg_color": c.ACCENT, "hover_color": c.ACCENT_HOVER, "text_color": c.TEXT},
        "CTkCheckBox": {"fg_color": c.ACCENT, "hover_color": c.ACCENT_HOVER},
        "CTkOptionMenu": {"fg_color": c.SURFACE_HOVER, "button_color": c.SURFACE_HOVER, "button_hover_color": c.ACCENT},
        "CTkSwitch": {"progress_color": c.ACCENT}, "CTkProgressBar": {"progress_color": c.ACCENT},
    }
    for widget, values in colors.items():
        for key, value in values.items():
            ctk.ThemeManager.theme[widget][key] = [value, value]

def icon_path():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "icon.ico")

def set_icon(window):
    # customtkinter sets its own icon after 200 ms, so ours has to go later
    def apply_icon():
        if os.path.exists(icon_path()):
            window.iconbitmap(icon_path())
    window.after(250, apply_icon)

# Separate taskbar identity, otherwise Windows may show the Python icon
if sys.platform == "win32":
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AloneBown.DiskWiper")

# Child windows (SMART, QR, partitions, info) get the same icon
_toplevel_init = ctk.CTkToplevel.__init__

def _init_with_icon(self, *args, **kwargs):
    _toplevel_init(self, *args, **kwargs)
    set_icon(self)

ctk.CTkToplevel.__init__ = _init_with_icon
