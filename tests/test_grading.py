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
import copy, ctypes, os, sys, unittest
from unittest import mock

if not hasattr(ctypes, "WinDLL"):  # lets the tests run on Linux
    ctypes.WinDLL = lambda *a, **k: mock.MagicMock()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["APPDATA"] = ""  # use the bundled smart_db.json, not a previously downloaded copy
from backend.disk_core import DiskCore


def rows(*items):
    return [{"ID": i, "Value": v, "Worst": v, "Raw": raw} for i, v, raw in items]


def run(name, smart, bus="USB"):
    core = DiskCore()
    disk = {"Number": 5, "SerialNumber": "X", "FriendlyName": name, "BusType": bus, "MediaType": "SSD", "SpindleSpeed": 0}
    core.disks = [disk]
    attrs = core._decorate_ata(copy.deepcopy(smart), 5)
    return attrs, core.calculate_grade(attrs, disk)


CX300 = rows((1, 100, 0), (9, 100, 3982), (12, 100, 675), (168, 100, 0), (170, 65, 338), (173, 100, 1245234),
             (192, 100, 121), (194, 67, 141736083489), (218, 100, 0), (231, 100, 99), (241, 100, 3234))


class Grading(unittest.TestCase):
    def test_cx300_issue_19(self):
        attrs, g = run("SSDPR-CX 300-240", CX300)
        by = {a["ID"]: a for a in attrs}
        self.assertEqual(g["health_pct"], 99)
        self.assertEqual(g["life_source"], "SSD Life Left")
        self.assertEqual((g["writes_gb"], g["reads_gb"]), (3234, None))
        self.assertEqual((g["realloc"], g["pending"]), (None, None))
        self.assertEqual(g["grade"], "A")  # defect counters are not reported
        self.assertEqual(by[194]["Raw"], "33")
        self.assertEqual(by[173]["Raw"], "19/50")
        self.assertEqual(by[170]["Name"], "Bad Block Count")
        self.assertNotIn(5, by)
        self.assertNotIn(197, by)

    def test_model_name_fix(self):
        disk = {"FriendlyName": "SSDPR-CX 300-240"}
        DiskCore._apply_model(disk, "SSDPR-CX300-240")
        self.assertEqual(disk["FriendlyName"], "SSDPR-CX300-240")
        disk = {"FriendlyName": "SSDPR-CX 300-240-G2"}
        DiskCore._apply_model(disk, "SSDPR-CX300-240")
        self.assertEqual(disk["FriendlyName"], "SSDPR-CX 300-240-G2")
        disk = {"FriendlyName": "Generic USB Storage"}
        DiskCore._apply_model(disk, "SSDPR-CX300-240")
        self.assertEqual(disk["FriendlyName"], "Generic USB Storage")

    def test_cx300_with_counters_is_a_plus(self):
        _, g = run("SSDPR-CX300-240", CX300 + rows((5, 100, 0), (197, 100, 0)))
        self.assertEqual((g["grade"], g["health_pct"], g["realloc"]), ("A+", 99, 0))

    def test_sata_windows_counters_stay_unknown(self):
        smart = [{"ID": 9, "Name": "PowerOnHours", "Value": "-", "Worst": "-", "Raw": "1000"},
                 {"ID": 231, "Name": "Wear", "Value": "-", "Worst": "-", "Raw": "0"}]
        g = DiskCore().calculate_grade(smart, {"FriendlyName": "Some SSD", "BusType": "USB", "MediaType": "SSD"})
        self.assertEqual((g["realloc"], g["pending"], g["grade"]), (None, None, "A"))

    def test_toshiba_issue_13(self):
        smart = rows((5, 100, 0), (9, 100, 8000), (12, 100, 900), (173, 187, 3), (197, 100, 0))
        _, g = run("TOSHIBA THNSNJ128GCSU", smart)
        self.assertEqual(g["health_pct"], 87)

    def test_kingston_normal(self):
        smart = rows((5, 100, 0), (9, 100, 5000), (12, 100, 400), (197, 100, 0), (231, 97, 0), (241, 100, 20000))
        _, g = run("KINGSTON SA400S37240G", smart)
        self.assertEqual(g["health_pct"], 97)
        self.assertEqual(g["writes_gb"], round(20000 * 32 / 1024))  # budget brand: 32 MiB units

    def test_unknown_life_capped(self):
        smart = rows((5, 100, 0), (9, 100, 5000), (12, 100, 400), (197, 100, 0))
        _, g = run("NoName SSD 128GB", smart)
        self.assertIsNone(g["health_pct"])
        self.assertEqual(g["grade"], "A")

    def test_pending_sectors_still_penalised(self):
        smart = rows((5, 100, 0), (9, 100, 5000), (12, 100, 400), (197, 100, 12), (231, 99, 0))
        _, g = run("Generic SSD", smart)
        self.assertEqual(g["grade"], "D")

    def test_nvme_keeps_zero_counters(self):
        from backend.nvme import to_attributes
        smart = to_attributes([(9, "Power On Hours", 1000), (12, "Power Cycle Count", 100), (231, "PercentageUsed", 2),
                               (1001, "BytesWrittenTotal", 5 * 1024**4), (1002, "BytesReadTotal", 6 * 1024**4)])
        core = DiskCore()
        g = core.calculate_grade(smart, {"FriendlyName": "WD Black SN770", "BusType": "NVMe", "MediaType": "SSD"})
        self.assertEqual((g["realloc"], g["pending"], g["health_pct"]), (0, 0, 98))
        self.assertEqual((g["writes_gb"], g["reads_gb"]), (5120, 6144))
        self.assertEqual(g["grade"], "A+")


if __name__ == "__main__":
    unittest.main()
