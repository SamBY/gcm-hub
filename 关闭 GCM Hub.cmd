@echo off
"%~dp0python\python.exe" "%~dp0hub\stop.py"
timeout /t 2 >nul
exit
