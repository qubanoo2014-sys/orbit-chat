@echo off
setlocal
where py >nul 2>nul
if errorlevel 1 goto python
py -3 "%~dp0client.py"
goto finished
:python
where python >nul 2>nul
if errorlevel 1 goto missing
python "%~dp0client.py"
goto finished
:missing
echo Python 3 with Tkinter is required.
pause
exit /b 1
:finished
if errorlevel 1 pause
