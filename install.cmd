@echo off
setlocal
where pwsh >nul 2>nul
if errorlevel 1 goto :windows_powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
exit /b %ERRORLEVEL%
:windows_powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
exit /b %ERRORLEVEL%
