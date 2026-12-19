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

import config
from concurrent.futures import ThreadPoolExecutor

class DiskJobs:
    def __init__(self, workers=config.MAX_PARALLEL):
        self.pool = ThreadPoolExecutor(max_workers=workers)
        self.busy = set()

    # task() runs in a worker thread, on_done() in the UI thread; one job per disk
    def start(self, app, disk_number, task, on_done):
        if disk_number in self.busy:
            return False
        self.busy.add(disk_number)
        future = self.pool.submit(task)

        def poll():
            if not future.done():
                app.after(200, poll)
                return
            self.busy.discard(disk_number)
            err = future.exception()
            on_done(disk_number, None if err else future.result(), err)

        app.after(200, poll)
        return True
