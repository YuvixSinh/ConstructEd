@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3 tools\local_app.py start
goto result
:python
python tools\local_app.py start
:result
if errorlevel 1 pause
