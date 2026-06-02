@echo off
cd /d %~dp0
py -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --noconsole ^
  --name CNC_CAM_Simulator ^
  --add-data "assets;assets" ^
  --add-data "examples;examples" ^
  --collect-all PySide6 ^
  main.py
pause
