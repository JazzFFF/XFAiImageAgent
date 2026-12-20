@echo off
setlocal
REM XFAiImageAgent · 开发启动（orchestrator :8101 + Vite :3101）
set ROOT=%~dp0..
set ORCH=%ROOT%\orchestrator
set UI=%ROOT%\ui

where python >nul 2>&1
if errorlevel 1 (
  echo [ERROR] 未找到 python。请安装 Python 3.11+。
  exit /b 1
)

if not exist "%ORCH%\.venv\Scripts\python.exe" (
  echo [INFO] 创建 orchestrator venv ...
  python -m venv "%ORCH%\.venv"
  if errorlevel 1 exit /b 1
  "%ORCH%\.venv\Scripts\python.exe" -m pip install -U pip
  "%ORCH%\.venv\Scripts\python.exe" -m pip install -e "%ORCH%"
)

echo [INFO] 启动 orchestrator http://127.0.0.1:8101
start "XFAi-orch" /D "%ORCH%" "%ORCH%\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8101

cd /d "%UI%"
if not exist "%UI%\node_modules\" (
  echo [INFO] npm install ui ...
  call npm.cmd install
)

echo [INFO] 启动 Vite http://127.0.0.1:3101
call npm.cmd run dev

endlocal
