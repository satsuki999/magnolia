@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3 "%~dp0terminal.py"
exit /b %errorlevel%
:python
where python >nul 2>nul
if errorlevel 1 goto missing
python "%~dp0terminal.py"
exit /b %errorlevel%
:missing
echo Python 3.8+ is required.
exit /b 1
