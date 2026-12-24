---
name: Wrong drive information
about: A drive is shown with wrong name, size, class, SSD life or SMART values
title: "[Drive info] "
labels: bug, smart
---

**What is wrong**
<!-- Tick what applies and describe it -->
- [ ] Name / model / serial
- [ ] Size
- [ ] Condition class
- [ ] SSD life (%) or "?" instead of a value
- [ ] Power-on hours / written / read volume
- [ ] SMART attributes missing or wrong
- [ ] Drive not listed or wrongly locked as a system disk

**Shown by DiskWiper**

**Expected**
<!-- What another tool shows for the same drive (CrystalDiskInfo, `smartctl -a`, manufacturer tool) -->

**Environment**
- DiskWiper version:
- Windows version:
- Drive: model and bus type (SATA / NVMe / USB), via USB enclosure or RAID? yes/no
- Run as administrator: yes/no

**Attachments**
<!-- Screenshots of the drive list and the SMART window (all attributes).
     SMART source is shown in the log with "Debug Logging" enabled in settings.
     For SMART problems run `python -m tools.nvme_diag` as administrator and attach nvme_diag.txt.
     Hide serial numbers if you prefer. Do not post data from drives you do not own. -->
