@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\update_ario.ps1"
set "RESULT=%ERRORLEVEL%"
echo.
if not "%RESULT%"=="0" (
  echo Update did not complete. Local files were not reset or deleted.
) else (
  echo Update check finished.
)
pause
exit /b %RESULT%
