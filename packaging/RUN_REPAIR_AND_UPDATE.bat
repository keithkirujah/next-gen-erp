@echo off
setlocal
title NextGen ERP - Repair and Update
echo ============================================================
echo   NextGen ERP - Standalone Repair and Update
echo ============================================================
echo.
echo Repairs older installations and installs the latest files.
echo Business databases and settings are preserved.
echo Close NextGen ERP before continuing.
echo Windows will request Administrator permission once.
echo.
pause
set "SCRIPT=%~dp0RepairAndUpdate.ps1"
if not exist "%SCRIPT%" (
  echo ERROR: RepairAndUpdate.ps1 is missing.
  pause
  exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$s=$env:SCRIPT; $a='-NoProfile -ExecutionPolicy Bypass -File ' + [char]34 + $s + [char]34; try { $p=Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList $a -Wait -PassThru -ErrorAction Stop; exit $p.ExitCode } catch { Write-Host ('Administrator permission was not granted: ' + $_.Exception.Message); exit 1 }"
if errorlevel 1 (
  echo.
  echo Repair/update did not complete. No success is assumed.
  pause
  exit /b 1
)
echo.
echo Repair and update process finished.
pause
