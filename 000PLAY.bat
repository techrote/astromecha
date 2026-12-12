@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3 tools\physical\run_lab.py --engine 4.7.2-stable %* -- res://scenes/laboratories/physical/spacecraft_lab.tscn
exit /b %errorlevel%
:python
python tools\physical\run_lab.py --engine 4.7.2-stable %* -- res://scenes/laboratories/physical/spacecraft_lab.tscn
exit /b %errorlevel%
