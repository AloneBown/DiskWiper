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


import os
import ssl
import urllib.request
import config


def _context():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return None


def _open(url, timeout):
    """Open url; retry with the bundled certifi CA set when the system store lacks the root certificate."""
    req = urllib.request.Request(url, headers={"User-Agent": config.APP_NAME})
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except Exception as e:
        reason = getattr(e, "reason", e)
        ctx = _context() if isinstance(reason, ssl.SSLError) else None
        if ctx is None:
            raise
        return urllib.request.urlopen(req, timeout=timeout, context=ctx)


def get(url, timeout=5):
    with _open(url, timeout) as r:
        return r.read()


def download(url, path, timeout=30, progress=None):
    tmp = path + ".part"
    try:
        with _open(url, timeout) as r, open(tmp, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            done = 0
            while True:
                chunk = r.read(262144)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
