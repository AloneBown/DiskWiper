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

import os, json, time, threading, queue, subprocess, webbrowser
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

import config
from gui import theme
from backend.disk_core import DiskCore
from backend import net, update, winpaths
from gui.ui import SmartInfoWindow, SettingsWindow
from backend.disk_safety import system_disk_numbers, disk_key, Selection
from backend.partition import wipe_disk, build_script, fmt_time
from backend.jobs import DiskJobs
from backend.report import text_1c, copy_to_clipboard
from backend.speedtest import speed_test
from gui.layout_editor import LayoutEditor
from gui import i18n
from gui.i18n import t

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")
theme.apply()

class DiskWiperGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(config.APP_NAME)
        theme.set_icon(self)
        self.core = DiskCore()
        self.checkboxes, self.refreshing = {}, False
        self.disks, self.system_disks, self.titles = [], set(), {}
        self.selection, self.jobs, self.fs_choice, self.grades = Selection(), DiskJobs(), {}, {}
        self.batch_total = self.batch_done = 0
        self.settings = {'usb': True, 'details': False, 'disk0': False, 'debug': False, 'window_size': '850x700', 'lang': 'ru', 'fs': 'NTFS', 'method': 'quick'}
        self.cancel = threading.Event()
        self.layout = []
        self.status, self.names = {}, {}
        self.events, self._sig, self.grading = queue.Queue(), None, False
        self.log_history = []
        self.app_dir = os.path.join(os.environ.get('APPDATA', ''), config.APP_NAME)
        self.config_file = os.path.join(self.app_dir, config.CONFIG_NAME)
        
        self.load_settings()
        self.minsize(700, 500)
        i18n.LANG = self.settings['lang']
        self.geometry(self.settings.get('window_size', '850x700'))
        
        self.settings_win = None
        self._setup_ui()
        self.after(100, self.refresh)
        self.after(100, self._drain_events)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        
        self._check_for_updates()
        self._update_smart_db()
        threading.Thread(target=self._auto_refresh_loop, daemon=True).start()

    def _button(self, parent, text, command, width=60, **kw):
        kw.setdefault("fg_color", config.SURFACE_HOVER)
        return ctk.CTkButton(parent, text=text, command=command, width=width, height=26, corner_radius=5, font=(config.FONT, 12), **kw)

    def _setup_ui(self):
        head = ctk.CTkFrame(self, fg_color="transparent"); head.pack(fill="x", padx=10, pady=(8, 4))
        ctk.CTkLabel(head, text=config.APP_NAME, font=(config.FONT, 17, "bold")).pack(side="left")
        ctk.CTkLabel(head, text=f"v{config.VERSION} by AloneBown", font=(config.FONT, 10), text_color=config.MUTED).pack(side="left", padx=8)
        self._button(head, t("⚙ Settings"), self.open_settings, 100).pack(side="right")
        self.ref_btn = self._button(head, t("Refresh"), self.manual_refresh, 100); self.ref_btn.pack(side="right", padx=6)

        self.log_box = ctk.CTkTextbox(self, height=90, font=("Consolas", 11), fg_color=config.SURFACE, state="disabled")
        self.log_box.pack(side="bottom", fill="x", padx=10, pady=(4, 8))
        for tag, color in [("info", config.COLOR_INFO), ("success", config.COLOR_SUCCESS), ("error", config.COLOR_CRITICAL), ("debug", "gray")]: self.log_box._textbox.tag_config(tag, foreground=color)

        bar = ctk.CTkFrame(self, fg_color="transparent"); bar.pack(side="bottom", fill="x", padx=10, pady=4)
        self.m_cb = ctk.CTkCheckBox(bar, text=t("All"), width=60, checkbox_width=18, checkbox_height=18, command=self._toggle_all); self.m_cb.pack(side="left", padx=(10, 6))
        self._button(bar, t("Partitions"), self.edit_layout, 100).pack(side="left")
        methods = {m: t(n) for m, n in (("quick", "Quick"), ("zero", "Zeros"), ("random", "Random"), ("three", "3 passes"))}
        menu = ctk.CTkOptionMenu(bar, values=list(methods.values()), width=120, height=26, command=lambda v: self._choose_method(next(m for m in methods if methods[m] == v)))
        menu.set(methods.get(self.settings.get('method'), methods['quick'])); menu.pack(side="left", padx=6)
        self._button(bar, t("Stop"), self.stop_wipe, 60).pack(side="left")
        self.wipe_btn = self._button(bar, t("WIPE"), self.confirm_wipe, 130, fg_color=config.DANGER, hover_color=config.DANGER_HOVER); self.wipe_btn.pack(side="right")
        self.prog_lbl = ctk.CTkLabel(bar, text=t("Ready"), font=(config.FONT, 11), text_color=config.MUTED); self.prog_lbl.pack(side="right", padx=10)
        self.bar = ctk.CTkProgressBar(bar, height=6); self.bar.set(0); self.bar.pack(side="left", fill="x", expand=True, padx=(12, 0))

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=4)

    def _check_for_updates(self):
        def fetch():
            try: info = update.latest()
            except Exception: return
            if info: self.ui(self._offer_update, info)
        threading.Thread(target=fetch, daemon=True).start()

    def _offer_update(self, info):
        if info["url"] and info["sha256"]:
            if messagebox.askyesno(t("Update"), t("New version v{v} is available. Download it now? The file is checked against its SHA256 checksum.", v=info["version"])):
                self._download_update(info)
        elif messagebox.askyesno(t("Update"), t("New version v{v} is available. Open the download page?", v=info["version"])):
            webbrowser.open(info["page"])

    def _download_update(self, info):
        self.log(f"[*] {t('Downloading update...')}", "info")
        def work():
            try: path = update.download(info)
            except Exception as e:
                self.log(f"[ERR] {t('Update download failed')}: {e}", "error")
                return
            self.log(f"[OK] {t('Update downloaded and verified')}: {path}", "success")
            self.ui(self._update_ready, path)
        threading.Thread(target=work, daemon=True).start()

    def _update_ready(self, path):
        msg = f"{t('Saved and verified')}:\n{path}\n\n{t('Unpack it and replace the program folder. Open the folder?')}"
        if messagebox.askyesno(t("Update"), msg):
            subprocess.Popen([winpaths.explorer(), "/select,", path])

    def _update_smart_db(self):
        def fetch():
            try:
                raw = net.get(f"https://raw.githubusercontent.com/{config.GITHUB_REPO}/main/smart_db.json")
                json.loads(raw.decode("utf-8"))
                db_path = os.path.join(self.app_dir, "smart_db.json")
                with open(db_path, "wb") as f: f.write(raw)
                if self.core.load_smart_db(db_path) and self.settings.get('debug'): self.log("[DEBUG] SMART DB updated from GitHub.", "debug")
            except Exception as e:
                if self.settings.get('debug'): self.log(f"[DEBUG] SMART DB fetch failed: {e}", "debug")
        threading.Thread(target=fetch, daemon=True).start()

    def load_settings(self):
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f: self.settings.update(json.load(f))
        except Exception: pass

    def save_settings(self, refresh_ui=True):
        try:
            os.makedirs(self.app_dir, exist_ok=True)
            with open(self.config_file, 'w') as f: json.dump(self.settings, f)
            if refresh_ui: self.refresh()
        except Exception: pass

    def _auto_refresh_loop(self):
        while True:
            time.sleep(15)
            self.ui(self.refresh)

    def manual_refresh(self):
        self.grades.clear()
        self.refresh()

    # Scanning runs in the background; widgets are updated only via after()
    def refresh(self):
        if self.refreshing: return
        self.refreshing = True
        self.ref_btn.configure(state="disabled", text=t("Scanning..."))
        if self.settings.get('debug'): self.log("[DEBUG] Scanning...", "debug")
        usb, show_system = self.settings.get('usb', True), self.settings.get('disk0', False)

        def scan():
            disks, system = [], set()
            try:
                system = system_disk_numbers(self.core)
                disks = self.core.get_disk_list(usb, show_disk0=True)
                if system is None:
                    self.log("[ERR] " + t("Cannot detect the system disk, wiping is blocked."), "error")
                    system = {int(d['Number']) for d in disks}
                elif not show_system:
                    disks = [d for d in disks if int(d['Number']) not in system]
            finally:
                self.ui(self._on_scan, disks, system or set())
        threading.Thread(target=scan, daemon=True).start()

    def _rebuild_list(self, disks, system):
        for c in self.scroll.winfo_children(): c.destroy()
        self.checkboxes.clear(); self.titles.clear()
        self.disks, self.system_disks = disks, system
        checked = self.selection.restore(disks)
        details = self.settings.get('details')
        if not disks:
            ctk.CTkLabel(self.scroll, text=t("No drives. Connect one and press Refresh."), text_color=config.MUTED).pack(pady=40)

        for d in disks:
            num, key = d['Number'], disk_key(d)
            locked, busy = int(num) in system, num in self.jobs.busy
            row = ctk.CTkFrame(self.scroll, corner_radius=6); row.pack(fill="x", pady=2, padx=2)

            state = "disabled" if busy else "normal"
            self._button(row, "Speed" if i18n.LANG == "en" else t("Speed"), lambda d=d: self.run_speed(d), 70, state="disabled" if locked else state).pack(side="right", padx=(2, 6), pady=4)
            self._button(row, "1С", lambda d=d: self.show_1c(d), 34).pack(side="right", padx=2)
            self._button(row, "SMART", lambda n=num, fn=d['FriendlyName']: SmartInfoWindow(self, n, fn), 56).pack(side="right", padx=2)
            fs = ctk.CTkOptionMenu(row, values=["NTFS", "FAT32", "exFAT"], width=78, height=26, command=lambda v, k=key: self._choose_fs(k, v))
            fs.set(self.fs_choice.setdefault(key, self.settings.get('fs', 'NTFS'))); fs.pack(side="right", padx=6)

            cb = ctk.CTkCheckBox(row, text="", width=24, checkbox_width=18, checkbox_height=18)
            cb.configure(command=lambda d=d, cb=cb: self.selection.set(d, bool(cb.get())))
            cb.pack(side="left", padx=(10, 2))
            if num in checked and not locked and not busy: cb.select()
            if locked or busy: cb.configure(state="disabled")

            badge = None
            if not details:
                badge = ctk.CTkLabel(row, text="…", width=34, height=24, corner_radius=5, font=(config.FONT, 13, "bold"))
                badge.pack(side="left", padx=(0, 8))

            info_box = ctk.CTkFrame(row, fg_color="transparent"); info_box.pack(side="left", fill="x", expand=True)
            name = ctk.CTkLabel(info_box, text=self._label(d), height=18, anchor="w", font=(config.FONT, 12), text_color="orange" if locked else config.TEXT)
            name.pack(fill="x")
            self.names[num] = (name, d)
            name.bind("<Button-1>", lambda _, cb=cb: cb.toggle())
            grade_lbl = badge
            if details:
                line = ctk.CTkFrame(info_box, fg_color="transparent"); line.pack(fill="x")
                meta = f"SN: {(d.get('SerialNumber') or 'N/A').strip()} | FS: {d.get('FileSystem', 'RAW')} | "
                ctk.CTkLabel(line, text=meta, height=16, font=(config.FONT, 11), text_color=config.MUTED).pack(side="left")
                grade_lbl = ctk.CTkLabel(line, text="…", height=16, font=(config.FONT, 11, "bold"))
                grade_lbl.pack(side="left")

            self.checkboxes[num] = (cb, fs)
            self.titles[key] = (grade_lbl, badge is not None)
            self._update_label(key)

        self.ref_btn.configure(state="normal", text=t("Refresh"))
        self.refreshing = False
        missing = [d for d in disks if disk_key(d) not in self.grades]
        if missing: threading.Thread(target=self._load_grades, args=(missing,), daemon=True).start()

    def _label(self, d):
        mark = "⏳ " if d['Number'] in self.jobs.busy else "🔒 " if int(d['Number']) in self.system_disks else ""
        if d['Number'] in self.status: mark += self.status[d['Number']][0] + " | "
        return f"{mark}{str(d['FriendlyName'])[:40]}   {round(int(d['Size']) / (1024**3))} GB, Disk {d['Number']}"

    def _grade(self, d):
        info = self.core.calculate_grade(self.core.get_detailed_smart(d['Number']), d)
        self.grades[disk_key(d)] = info
        return info

    def _load_grades(self, disks):
        if self.grading: return
        self.grading = True
        try: self._load_grades_inner(disks)
        finally: self.grading = False

    def _load_grades_inner(self, disks):
        for d in disks:
            if d['Number'] in self.jobs.busy: continue
            try: self._grade(d)
            except Exception as e:
                self.log(f"[DEBUG] SMART Disk {d['Number']}: {e}", "debug")
                continue
            self.ui(self._update_label, disk_key(d))

    def _update_label(self, key):
        item, info = self.titles.get(key), self.grades.get(key)
        if not item or not info or not item[0].winfo_exists(): return
        label, is_badge = item
        grade = info['grade']
        color = config.GRADE_COLORS.get(grade, config.MUTED)
        if is_badge: label.configure(text=grade, fg_color=color, text_color=config.BG)
        else: label.configure(text=f"{t('Class')}: {grade}", text_color=color)

    def show_1c(self, d):
        def work():
            info = self.grades.get(disk_key(d)) or self._grade(d)
            text = "\n".join(text_1c(d, info))
            self.ui(copy_to_clipboard, self, text)
            self.log(f"[OK] {t('Copied for 1C')}:\n{text}", "success")
        threading.Thread(target=work, daemon=True).start()

    def run_speed(self, d):
        num = d['Number']
        def task():
            letter = self.core._run_ps(f"(Get-Partition -DiskNumber {int(num)} | Where-Object DriveLetter | Select-Object -First 1).DriveLetter")
            if not letter: raise OSError(t("no partition with a drive letter"))
            return speed_test(letter)
        def done(n, result, err):
            if err: self.log(f"[ERR] Disk {n} speed test: {err}", "error")
            else: self.log(f"[OK] Disk {n}: " + t("read {r} MB/s, write {w} MB/s", r=result[0], w=result[1]), "success")
            self.refresh()
        if self.jobs.start(self, num, task, done):
            self.log(f"[*] Disk {num}: {t('speed test (1 GB)...')}", "info")
            self.refresh()

    # Worker threads never touch widgets: they queue work and the UI thread runs it in small batches
    def ui(self, fn, *args):
        self.events.put((fn, args))

    def log(self, msg, level="default"):
        if level != "debug" or self.settings.get('debug'): self.events.put((None, (msg, level)))

    def _drain_events(self):
        lines = []
        for _ in range(200):  # bounded work per tick keeps the window responsive
            try: fn, args = self.events.get_nowait()
            except queue.Empty: break
            if fn is None: lines.append(args); continue
            try: fn(*args)
            except Exception as e: lines.append((f"[DEBUG] UI event failed: {e}", "debug"))
        if lines: self._write_log(lines)
        self.after(100, self._drain_events)

    def _write_log(self, lines, record=True):
        self.log_box.configure(state="normal")
        for msg, level in lines: self.log_box.insert("end", f"{msg}\n", level)
        extra = int(self.log_box.index("end-1c").split(".")[0]) - 500  # keep the log bounded
        if extra > 0: self.log_box.delete("1.0", f"{extra + 1}.0")
        self.log_box.configure(state="disabled"); self.log_box.see("end")
        if record: self.log_history = (self.log_history + list(lines))[-500:]

    def _on_scan(self, disks, system):
        # Rebuilding every row on each poll makes the window flicker, so skip it when nothing changed
        sig = (tuple((disk_key(d), d['Number'], str(d.get('FileSystem')), str(d['FriendlyName'])) for d in disks),
               frozenset(system), frozenset(self.jobs.busy), self.settings.get('details'), i18n.LANG)
        if sig != self._sig:
            self._sig = sig
            return self._rebuild_list(disks, system)
        self.ref_btn.configure(state="normal", text=t("Refresh"))
        self.refreshing = False
        missing = [d for d in disks if disk_key(d) not in self.grades]
        if missing: threading.Thread(target=self._load_grades, args=(missing,), daemon=True).start()

    def _choose_fs(self, key, value):
        self.fs_choice[key] = self.settings['fs'] = value
        self.save_settings(refresh_ui=False)

    def _choose_method(self, method):
        self.settings['method'] = method
        self.save_settings(refresh_ui=False)

    def stop_wipe(self):
        if self.jobs.busy and messagebox.askyesno(t("Stop"), t("Stop all wipe operations?")):
            self.cancel.set()
            self.cancel = threading.Event()

    def _toggle_all(self):
        s = self.m_cb.get()
        for d in self.disks:
            cb = self.checkboxes[d['Number']][0]
            if cb.cget("state") == "disabled": continue
            cb.select() if s else cb.deselect()
            self.selection.set(d, bool(s))

    def edit_layout(self):
        sizes = [int(d['Size']) for d in self.disks if self.checkboxes[d['Number']][0].get()]
        LayoutEditor(self, self.layout, min(sizes, default=500 * 1024**3), lambda v: setattr(self, 'layout', v))

    # Convert percentages to MB for a specific disk
    def _disk_layout(self, d):
        total = int(d['Size']) // 1024**2
        parts = self.layout or [(None, self.checkboxes[d['Number']][1].get().lower(), None)]
        result, used = [], 0
        for pct, fs, label in parts:
            mb = None if pct is None else total * pct // 100
            if fs == "fat32" and (mb or total - used) > 32768:
                raise ValueError(f"Disk {d['Number']}: " + t("FAT32 partition is larger than 32 GB"))
            used += mb or 0
            result.append((mb, fs, label))
        return result

    def set_language(self, code):
        self.settings['lang'] = i18n.LANG = code
        self.save_settings(refresh_ui=False)
        history = list(self.log_history)
        for w in self.winfo_children(): w.destroy()
        self.settings_win = None
        self._setup_ui()
        self._write_log(history, record=False)  # replay with the original colours
        self._rebuild_list(self.disks, self.system_disks)
        self._progress()
        self.open_settings()

    def open_settings(self):
        if self.settings_win is not None and self.settings_win.winfo_exists():
            self.settings_win.lift(); self.settings_win.focus(); return
        self.settings_win = SettingsWindow(self)

    def confirm_wipe(self):
        targets = [d for d in self.disks
                   if d['Number'] not in self.jobs.busy and int(d['Number']) not in self.system_disks
                   and self.checkboxes[d['Number']][0].get()]
        if not targets: return messagebox.showwarning(t("Warning"), t("Select at least one drive."))
        try:
            layouts = {d['Number']: self._disk_layout(d) for d in targets}
        except ValueError as e:
            return messagebox.showerror(t("Partitions"), str(e))
        names = "\n".join(f"Disk {d['Number']}: {d['FriendlyName']} ({round(int(d['Size']) / (1024**3))} GB), {'+'.join(fs.upper() for _, fs, _ in layouts[d['Number']])}" for d in targets)
        method = self.settings.get('method', 'quick')
        names += "\n\n" + t({"quick": "Quick", "zero": "Zeros", "random": "Random", "three": "3 passes"}.get(method, "Quick"))
        plan = " + ".join(f"{'rest' if p is None else f'{p}%'} {fs.upper()}" for p, fs, _ in self.layout) or t("one partition")
        if not messagebox.askyesno(t("DANGER"), f"{t('Wipe {n} drive(s)?', n=len(targets))}\n\n{names}\n\n{t('Partitions')}: {plan}\n\n{t('ALL DATA WILL BE LOST!')}"): return
        
        if not self.jobs.busy: self.batch_total = self.batch_done = 0
        for d in targets:
            layout = layouts[d['Number']]
            def task(d=d, layout=layout, method=method, cancel=self.cancel):
                status = lambda text, eta, n=d['Number']: self.ui(self._set_status, n, text, eta)
                return wipe_disk(self.core, d, layout, self.log, method, cancel, status)
            if self.jobs.start(self, d['Number'], task, self._wipe_done):
                self.batch_total += 1
                self.selection.set(d, False)
        self._progress()
        self.refresh()

    def _wipe_done(self, number, ok, err):
        if err: self.log(f"[ERR] Disk {number}: {err}", "error")
        self.status.pop(number, None)
        self.batch_done += 1
        self._progress()
        self.refresh()

    def _set_status(self, num, text, eta):
        if num not in self.jobs.busy: return
        self.status[num] = (text, eta)
        item = self.names.get(num)
        if item and item[0].winfo_exists(): item[0].configure(text=self._label(item[1]))
        self._progress()

    def _total_eta(self):
        return f", ETA {fmt_time(max(e for _, e in self.status.values()))}" if self.status else ""

    def _progress(self):
        if not self.batch_total: return
        p = min(1, self.batch_done / self.batch_total)
        self.bar.set(p); self.prog_lbl.configure(text=f"{t('Wipe')}: {self.batch_done}/{self.batch_total}" + self._total_eta())

    def _on_close(self):
        if self.jobs.busy and not messagebox.askyesno("DiskWiper", t("Operations are still running. Close anyway?")): return
        self.cancel.set()
        self.destroy()

if __name__ == "__main__":
    app = DiskWiperGUI()
    app.mainloop()
