@echo off
setlocal EnableExtensions
set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

call :resolve_layout
if errorlevel 1 exit /b 1

if not exist "%ORCH%\.venv\Scripts\python.exe" (
  echo [ERROR] missing "%ORCH%\.venv\Scripts\python.exe"
  exit /b 1
)

echo [INFO] GET http://127.0.0.1:8101/api/v1/health ...
"%ORCH%\.venv\Scripts\python.exe" -c "import json,urllib.request; r=urllib.request.urlopen('http://127.0.0.1:8101/api/v1/health',timeout=20); d=json.loads(r.read().decode()); print(json.dumps(d,ensure_ascii=False,indent=2)); raise SystemExit(0 if d.get('ok') else 1)"
set "_ec=%ERRORLEVEL%"
if not "%_ec%"=="0" (
  echo [FAIL] health check failed
  exit /b %_ec%
)
echo [OK] health check finished
endlocal
exit /b 0

:resolve_layout
if exist "%ROOT%\orchestrator\app\main.py" (
  set "ORCH=%ROOT%\orchestrator"
  set "DATA=%ROOT%\data"
  exit /b 0
)
if exist "%ROOT%\..\..\orchestrator\app\main.py" (
  set "ORCH=%ROOT%\..\..\orchestrator"
  set "DATA=%ROOT%\..\..\..\data"
  exit /b 0
)
echo [ERROR] orchestrator not found
exit /b 1
