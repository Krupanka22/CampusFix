@echo off
setlocal
pushd "%~dp0"

echo Installing all CampusFix backend and frontend dependencies...
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo ERROR: Install Python 3.10 or newer and enable Add Python to PATH.
    goto failed
)
where node >nul 2>&1
if errorlevel 1 (
    echo ERROR: Install Node.js 22 LTS or newer, including npm, and reopen this file.
    goto failed
)
where npm.cmd >nul 2>&1
if errorlevel 1 (
    echo ERROR: npm was not found. Reinstall Node.js with npm enabled.
    goto failed
)

rem The existing manifests contain all package names and versions:
rem backend\requirements.txt: Django, DRF, Pillow, psycopg, python-dotenv,
rem drf-spectacular, psutil, and django-cors-headers.
rem frontend\package-lock.json: React, TypeScript, Vite, Tailwind, React Router,
rem React Query, Recharts, Radix Dialog, Lucide, ESLint, Prettier, and Playwright.
rem Setup also creates .venv and .env, migrates SQLite, seeds demo data,
rem and verifies the frontend production build.
python scripts\launcher.py setup
if errorlevel 1 goto failed

rem Browser tests use installed Microsoft Edge, or downloadable Chromium.
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" goto installed
call frontend\node_modules\.bin\playwright.cmd install chromium
if errorlevel 1 goto failed

:installed
echo.
echo All CampusFix dependencies are installed. Run start.bat to launch the app.
popd
exit /b 0

:failed
echo.
echo Installation failed. Resolve the error above and run install_dependencies.bat again.
popd
exit /b 1
