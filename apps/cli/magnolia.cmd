@echo off
where py >nul 2>nul
if errorlevel 1 goto python
py -3 "%~dp0magnolia.py" %*
exit /b %errorlevel%
:python
where python >nul 2>nul
if errorlevel 1 goto missing
python "%~dp0magnolia.py" %*
exit /b %errorlevel%
:missing
echo Python 3.8+ est requis.
exit /b 1
