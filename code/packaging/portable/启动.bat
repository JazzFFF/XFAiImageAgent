@echo off
setlocal EnableExtensions
set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

call :resolve_layout
if errorlevel 1 exit /b 1

if not defined XFAI_DATA_ROOT set "XFAI_DATA_ROOT=%DATA%"
echo [INFO] ROOT=%ROOT%
echo [INFO] ORCH=%ORCH%
echo [INFO] DATA=%XFAI_DATA_ROOT%
echo [INFO] Comfy is NOT started by this script.

if not exist "%ORCH%\.venv\Scripts\python.exe" (
  echo [ERROR] missing venv: "%ORCH%\.venv\Scripts\python.exe"
  exit /b 1
)

if not exist "%XFAI_DATA_ROOT%" mkdir "%XFAI_DATA_ROOT%"

echo [INFO] start orchestrator http://127.0.0.1:8101
start "XFAi-orch" /D "%ORCH%" "%ORCH%\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8101

set /a _i=0
:wait_orch
timeout /t 1 /nobreak >nul
"%ORCH%\.venv\Scripts\python.exe" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8101/api/v1/health', timeout=2).read()" 1>nul 2>nul
if not errorlevel 1 goto orch_ok
set /a _i+=1
if %_i% LSS 30 goto wait_orch
echo [WARN] orch health timeout; still launching App.

:orch_ok
call :start_app
echo [INFO] done.
endlocal
exit /b 0

:resolve_layout
if exist "%ROOT%\orchestrator\app\main.py" (
  set "ORCH=%ROOT%\orchestrator"
  set "DATA=%ROOT%\data"
  set "APPDIR=%ROOT%\App"
  exit /b 0
)
if exist "%ROOT%\..\..\orchestrator\app\main.py" (
  set "ORCH=%ROOT%\..\..\orchestrator"
  set "DATA=%ROOT%\..\..\..\data"
  set "APPDIR=%ROOT%\..\..\ui"
  echo [INFO] repo-dev layout fallback
  exit /b 0
)
echo [ERROR] orchestrator not found
exit /b 1

:start_app
if exist "%APPDIR%\XFAiImageAgent.exe" (
  start "" "%APPDIR%\XFAiImageAgent.exe"
  exit /b 0
)
for %%F in ("%APPDIR%\*.exe") do (
  start "" "%%~fF"
  exit /b 0
)
if exist "%APPDIR%\package.json" (
  where npm.cmd >nul 2>&1
  if errorlevel 1 exit /b 0
  echo [INFO] Vite UI http://127.0.0.1:3101
  start "XFAi-ui" /D "%APPDIR%" cmd /c "npm.cmd run dev"
  exit /b 0
)
echo [WARN] App not found
exit /b 0
