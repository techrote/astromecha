@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3 tools\astromecha\runtime.py --allow-dirty %*
exit /b %errorlevel%
:python
python tools\astromecha\runtime.py --allow-dirty %*
exit /b %errorlevel%
