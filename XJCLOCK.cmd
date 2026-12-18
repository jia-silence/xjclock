@echo off
setlocal
where python >nul 2>nul
if errorlevel 1 goto :pylauncher
python "%~dp0XJCLOCK.py" %*
exit /b %ERRORLEVEL%
:pylauncher
py -3 "%~dp0XJCLOCK.py" %*
exit /b %ERRORLEVEL%
