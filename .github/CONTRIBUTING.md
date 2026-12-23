# Contributing

Thanks for helping. DiskWiper is small and works on real drives, so changes are kept simple and carefully checked.

## Reporting bugs

Use the issue templates. Include the DiskWiper version, Windows version, drive model and bus (SATA/NVMe/USB) and, for SMART problems, the output of `python -m tools.nvme_diag` (`nvme_diag.txt`) and a screenshot of the SMART window. Enable `debug` in settings to get a verbose log.

Security problems: see [SECURITY.md](https://github.com/AloneBown/DiskWiper/blob/main/.github/SECURITY.md), not a public issue.

## Development setup

Windows, Python 3.10+, an elevated terminal (SMART and raw disk access need administrator rights):

```
git clone https://github.com/AloneBown/DiskWiper.git
cd DiskWiper
pip install customtkinter pillow qrcode
python main.py
```

Build instructions: [wiki / Build](https://github.com/AloneBown/DiskWiper/wiki/Build).

## Pull requests

1. Fork, create a branch from `dev` and keep the change focused.
2. Test on Windows as administrator, **on a drive that holds no important data**. Never test wiping on a drive you need.
3. Open the PR against `dev` and fill in the template.

Checklist:

* Changes that wipe, partition or select drives keep the safety checks: system disk lock and drive identity re-check.
* New `.py` files start with the license header (copy it from `main.py`, keep the `DO NOT REMOVE THIS HEADER` line).
* New UI text has translations in `gui/i18n.py` (ru, uk). SMART attribute names in downgrade reasons stay in English.
* Comments in code are in English and only where the logic is not obvious.
* README or wiki is updated if behaviour or settings change.

## SMART database

`smart_db.json` maps drive models to attribute names and the SSD life attribute (`life_id`). When adding a model, make sure `life_id` points to an attribute that really reports remaining or used life in percent. Grading rules are described in the [wiki](https://github.com/AloneBown/DiskWiper/wiki/Grading).

## License

By contributing you agree that your work is licensed under GPL v3, like the rest of the project. Participation is governed by the [Code of Conduct](https://github.com/AloneBown/DiskWiper/wiki/Code-of-Conduct).
