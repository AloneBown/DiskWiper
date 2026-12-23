@echo off
cd /d "%~dp0"
if not exist icon.ico (echo icon.ico not found & pause & exit /b 1)
python -m nuitka --onefile --enable-plugin=tk-inter --include-package-data=customtkinter --windows-console-mode=disable --windows-uac-admin --windows-icon-from-ico=icon.ico --include-data-files=icon.ico=icon.ico --include-data-files=smart_db.json=smart_db.json --include-data-dir=smartctl=smartctl --output-filename=DiskWiper.exe main.py
pause
