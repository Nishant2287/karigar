@echo off
setlocal
cd /d "%~dp0"

echo Starting Karigar Marketplace...
set "KARIGAR_PORT=8001"
set "PYTHON_EXE="
for /f "delims=" %%P in ('where python 2^>nul') do if not defined PYTHON_EXE set "PYTHON_EXE=%%P"
if not defined PYTHON_EXE (
  echo Python was not found on PATH. Install Python 3 and enable Add Python to PATH.
  pause
  exit /b 1
)

"%PYTHON_EXE%" --version
if errorlevel 1 (
  echo Python could not be started. Check the Python installation.
  pause
  exit /b 1
)

if not exist "logs" mkdir "logs"
start "Karigar server - keep this window open" cmd /k ""%PYTHON_EXE%" -u "%~dp0backend\server.py""

echo Waiting for the local server...
for /L %%I in (1,1,30) do (
  powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; try { $r = Invoke-RestMethod -Uri 'http://127.0.0.1:8001/api/health' -TimeoutSec 2; if ($r.ok) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>nul
  if not errorlevel 1 goto :open
  timeout /t 1 /nobreak >nul
)

echo Karigar did not respond on port 8001.
echo Check the separate server window for the Python error.
echo Also check whether another app is using port 8000 or your firewall blocks local Python connections.
pause
exit /b 1

:open
echo Karigar is ready. Opening the buyer marketplace...
start "" "http://127.0.0.1:8001/shop.html"
endlocal
