@echo off
setlocal
title NextGen ERP - Standalone Update
echo ============================================================
echo   NextGen ERP - Standalone Update
echo ============================================================
echo.
echo Close NextGen ERP before continuing.
echo This utility requests Administrator approval once.
echo No Python installation or build tools are required.
echo.
pause
set "SCRIPT=%~dp0RepairAndUpdate.ps1"
if not exist "%SCRIPT%" (
  echo ERROR: RepairAndUpdate.ps1 is missing from this folder.
  pause
  exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%"
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" (
  echo.
  echo Update did not complete. Exit code: %RESULT%
  echo No success is assumed. See %%TEMP%%\NextGenERP_Standalone_Update.log
  pause
  exit /b %RESULT%
)
echo.
echo Standalone update completed successfully.
pause
exit /b 0
