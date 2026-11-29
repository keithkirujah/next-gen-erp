@echo off
setlocal EnableExtensions
cd /d "%~dp0\.."
title NextGen ERP — build Windows EXE

echo ============================================================
echo   NextGen ERP Desktop — Windows executable build
echo ============================================================
echo.
echo Working folder: %CD%
echo.

set "PYEXE="
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import sys; assert sys.version_info >= (3,10)" >nul 2>nul
  if not errorlevel 1 set "PYEXE=py -3"
)
if not defined PYEXE (
  where python >nul 2>nul
  if not errorlevel 1 (
    python -c "import sys; assert sys.version_info >= (3,10)" >nul 2>nul
    if not errorlevel 1 set "PYEXE=python"
  )
)
if not defined PYEXE (
  echo ERROR: Python 3.10+ not found. Install from https://www.python.org/downloads/windows/
  echo Enable "Add Python to PATH", then run this script again.
  pause
  exit /b 1
)

echo [1/4] Installing runtime + PyInstaller...
%PYEXE% -m pip install -r requirements.txt pyinstaller --upgrade
if errorlevel 1 (
  echo ERROR: pip install failed.
  pause
  exit /b 1
)

echo.
echo [2/4] Quick import check...
%PYEXE% -c "import main, operations, printing, document_templates, erp_dashboard; print('OK')"
if errorlevel 1 (
  echo ERROR: Application imports failed. Fix errors above, then rebuild.
  pause
  exit /b 1
)

echo.
echo [3/4] Building NextGenERP.exe (this can take several minutes)...
if exist build rmdir /s /q build
if exist dist\NextGenERP rmdir /s /q dist\NextGenERP
%PYEXE% -m PyInstaller --clean --noconfirm --windowed --onedir --name NextGenERP --add-data "assets;assets" --collect-submodules reportlab.graphics.barcode --hidden-import update_centre --hidden-import sms_settings_ui --hidden-import sms_service --hidden-import onboarding_tour --hidden-import product_lending_ui --hidden-import operations_ui --hidden-import website_catalog_ui --hidden-import website_catalog --hidden-import workspace_isolation --hidden-import branch_sync --hidden-import advanced_features --hidden-import custom_module_schema --hidden-import etims_agent --hidden-import pos_config --hidden-import service_catalog --hidden-import hardware_profiles --hidden-import payment_providers --hidden-import paystack_client --hidden-import returns_ui --hidden-import shifts --hidden-import reports --hidden-import insights --hidden-import pulse_ui --hidden-import command_palette --hidden-import branding --hidden-import profiles --hidden-import fx --hidden-import pos_ui --hidden-import erp_dashboard --hidden-import document_templates --hidden-import operations --hidden-import backup_service --hidden-import secret_store --hidden-import session_guard --hidden-import app_logging main.py
if errorlevel 1 (
  echo ERROR: PyInstaller failed.
  pause
  exit /b 1
)

if not exist "dist\NextGenERP\NextGenERP.exe" (
  echo ERROR: dist\NextGenERP\NextGenERP.exe was not created.
  pause
  exit /b 1
)

echo.
echo [4/5] Creating friendly in-app update package...
%PYEXE% packaging\create_update_package.py --source dist\NextGenERP --version 2.0.0-dev --notes CHANGELOG.md --output dist\NextGenERP-Update.zip
if errorlevel 1 (
  echo ERROR: Update ZIP creation failed.
  pause
  exit /b 1
)

echo.
echo [5/5] Optional Inno Setup installer (skipped if ISCC not installed)...
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" (
  "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" packaging\installer.iss
) else (
  echo Inno Setup not found — folder build only. EXE is ready without an installer.
)

echo.
echo ============================================================
echo   BUILD COMPLETE
echo.
echo   Run the app:
echo     dist\NextGenERP\NextGenERP.exe
echo.
echo   Ship the whole folder:
echo     dist\NextGenERP\
echo ============================================================
explorer dist\NextGenERP
pause
