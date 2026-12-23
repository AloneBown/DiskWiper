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

import customtkinter as ctk
from gui.i18n import t

COLORS = ["#3b8ed0", "#2eb82e", "#ff9933", "#a070d0", "#ffcc00", "#d06090"]

# Sizes are percentages; the last partition takes the remainder
class LayoutEditor(ctk.CTkToplevel):
    def __init__(self, parent, layout, disk_bytes, on_save):
        super().__init__(parent)
        self.transient(parent)  # stays above the main window but does not block it
        self.title(t("Partitions")); self.geometry("660x420")
        self.gb, self.on_save = disk_bytes / 1024**3, on_save
        self.parts = [[p or 0, fs, label or ""] for p, fs, label in layout] or [[0, "ntfs", ""]]
        self.bar = ctk.CTkFrame(self, height=30); self.bar.pack(fill="x", padx=15, pady=10)
        self.body = ctk.CTkFrame(self, fg_color="transparent"); self.body.pack(fill="both", expand=True, padx=10)
        foot = ctk.CTkFrame(self, fg_color="transparent"); foot.pack(pady=10)
        for text, cmd in (("Add partition", self.add), ("Reset", lambda: self.close([])), ("Save", self.save)):
            ctk.CTkButton(foot, text=t(text), command=cmd).pack(side="left", padx=5)
        self.render()
        self.after(100, self.lift)

    def sizes(self):
        head = [p[0] for p in self.parts[:-1]]
        return head + [100 - sum(head)]

    def render(self):
        for c in self.body.winfo_children(): c.destroy()
        self.texts = []
        for i, p in enumerate(self.parts):
            row = ctk.CTkFrame(self.body, fg_color="transparent"); row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text=f"■ {i + 1}", text_color=COLORS[i], width=35).pack(side="left")
            if i < len(self.parts) - 1:
                s = ctk.CTkSlider(row, from_=1, to=100, width=180); s.set(p[0]); s.pack(side="left")
                s.configure(command=lambda v, i=i, s=s: self.move(i, v, s))
            else:
                ctk.CTkLabel(row, text=t("rest"), width=180).pack(side="left")
            self.texts.append(ctk.CTkLabel(row, width=120)); self.texts[-1].pack(side="left")
            fs = ctk.CTkOptionMenu(row, values=["NTFS", "FAT32", "exFAT", "RAW"], width=80,
                                   command=lambda v, p=p: p.__setitem__(1, v.lower()))
            fs.set({"exfat": "exFAT"}.get(p[1], p[1].upper())); fs.pack(side="left", padx=4)
            entry = ctk.CTkEntry(row, width=150, placeholder_text=t("Label (optional)"))
            if p[2]: entry.insert(0, p[2])
            entry.bind("<KeyRelease>", lambda _, p=p, e=entry: p.__setitem__(2, e.get()))
            entry.pack(side="left")
            ctk.CTkButton(row, text="✕", width=28, state="normal" if len(self.parts) > 1 else "disabled",
                          command=lambda i=i: self.remove(i)).pack(side="left", padx=4)
        self.update_view()

    def update_view(self):
        for c in self.bar.winfo_children(): c.destroy()
        x = 0
        for i, pct in enumerate(self.sizes()):
            self.texts[i].configure(text=f"{pct}% ≈ {self.gb * pct / 100:.0f} {t('GB')}")
            ctk.CTkFrame(self.bar, fg_color=COLORS[i], corner_radius=0).place(relx=x / 100, relwidth=pct / 100, relheight=1)
            x += pct

    def move(self, i, value, slider):
        others = sum(self.sizes()[:-1]) - self.parts[i][0]
        self.parts[i][0] = min(round(value), 99 - others)
        slider.set(self.parts[i][0])
        self.update_view()

    def add(self):
        rest = self.sizes()[-1]
        if len(self.parts) < len(COLORS) and rest >= 2:
            self.parts[-1][0] = rest // 2
            self.parts.append([0, "ntfs", ""])
            self.render()

    def remove(self, i):
        del self.parts[i]
        self.render()

    def save(self):
        last = len(self.parts) - 1
        self.close([(None if i == last else p[0], p[1], p[2].strip() or None) for i, p in enumerate(self.parts)])

    def close(self, layout):
        self.on_save(layout)
        self.destroy()
