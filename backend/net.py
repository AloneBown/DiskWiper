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


import ssl
import urllib.request
import config


def _context():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return None


def get(url, timeout=5):
    """Download url as bytes. Retries with the bundled certifi CA set when the system store lacks the root."""
    req = urllib.request.Request(url, headers={"User-Agent": config.APP_NAME})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except Exception as e:
        reason = getattr(e, "reason", e)
        ctx = _context() if isinstance(reason, ssl.SSLError) else None
        if ctx is None:
            raise
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            return r.read()
