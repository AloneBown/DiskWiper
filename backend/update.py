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


import hashlib
import json
import os
import re
from backend import net
import config


def _ver(v):
    return tuple(int(x) for x in v.split("."))


def latest():
    """Return info about a newer release, or None when the program is up to date."""
    data = json.loads(net.get(f"https://api.github.com/repos/{config.GITHUB_REPO}/releases/latest").decode())
    version = data.get("tag_name", "").lstrip("v")
    if not version or _ver(version) <= _ver(config.VERSION):
        return None
    asset = next((a for a in data.get("assets", []) if a.get("name", "").lower().endswith(".zip")), None)
    sha = None
    if asset:
        digest = str(asset.get("digest") or "")
        if digest.startswith("sha256:"):
            sha = digest[7:].lower()
        else:
            m = re.search(re.escape(asset["name"]) + r"[`\s:]*([0-9a-fA-F]{64})", data.get("body") or "")
            sha = m.group(1).lower() if m else None
    return {"version": version, "page": data.get("html_url", ""),
            "name": asset["name"] if asset else None,
            "url": asset.get("browser_download_url") if asset else None, "sha256": sha}


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(info, folder=None, progress=None):
    """Save the release zip to the Downloads folder and verify its SHA256. Nothing is executed."""
    folder = folder or os.path.join(os.path.expanduser("~"), "Downloads")
    os.makedirs(folder, exist_ok=True)
    stem, ext = os.path.splitext(info["name"])
    path = os.path.join(folder, f"{stem}-{info['version']}{ext}")
    net.download(info["url"], path, progress=progress)
    if sha256_of(path) != info["sha256"]:
        os.remove(path)
        raise ValueError("SHA256 mismatch, the file was removed")
    return path
