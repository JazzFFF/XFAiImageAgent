# -*- coding: utf-8 -*-
"""Rewrite portable Chinese filenames (ASCII-only source; names via \\u escapes)."""
from pathlib import Path

root = Path(__file__).resolve().parent

NAME_README = "README-\u79c1\u6709\u5316.txt"  # README-私有化.txt
NAME_START = "\u542f\u52a8.bat"  # 启动.bat
NAME_HEALTH = "\u5065\u5eb7\u68c0\u67e5.bat"  # 健康检查.bat

for p in list(root.iterdir()):
    if p.name in {"assemble-dev-layout.ps1", "_write_portable_files.py"}:
        continue
    p.unlink(missing_ok=True)

readme_lines = [
    "XFAi Image Agent \u00b7 \u79c1\u6709\u5316\u4fbf\u643a\u5305\u8bf4\u660e",
    "====================================",
    "",
    "\u672c\u76ee\u5f55\u4e3a Wave1 \u4fbf\u643a\u4ea4\u4ed8\u5f62\u6001\uff08\u8bbe\u8ba1 \u00a73.1\uff09\u3002",
    "",
    "\u4e00\u3001\u76ee\u5f55\u5e03\u5c40",
    "----------------------",
    "XFAiImageAgent-portable/",
    "  App/",
    "  orchestrator/",
    "  data/",
    "  workflows/",
    "  README-\u79c1\u6709\u5316.txt",
    "  \u542f\u52a8.bat",
    "  \u5065\u5eb7\u68c0\u67e5.bat",
    "",
    "\u4e8c\u3001\u7ea6\u675f",
    "--------",
    "- \u4e0d\u5199\u6b7b C:\\uff1b\u9ed8\u8ba4 data/ \u76f8\u5bf9\u4fbf\u643a\u6839\uff08XFAI_DATA_ROOT\uff09\u3002",
    "- \u8def\u5f84\u542b\u7a7a\u683c/\u4e2d\u6587\uff1a\u811a\u672c\u5747\u5df2\u52a0\u5f15\u53f7\u3002",
    "- ComfyUI **\u4e0d\u5f3a\u5236\u6253\u8fdb\u4fbf\u643a\u5305**\uff1b\u8bf7\u81ea\u5907\u672c\u673a/\u5185\u7f51 Comfy\uff0c\u5728\u8bbe\u7f6e/\u9996\u6b21\u5f15\u5bfc\u586b Base URL\u3002",
    "- \u751f\u6210\u4e3b\u8def\u5f84\u9ed8\u8ba4\u4e0d\u51fa\u516c\u7f51\u4e91\u51fa\u56fe\u3002",
    "",
    "\u4e09\u3001\u7aef\u53e3",
    "--------",
    "- orchestrator  http://127.0.0.1:8101",
    "- UI (Vite)     http://127.0.0.1:3101",
    "- Comfy         \u5e38\u89c1 8000 / 8188",
]
(root / NAME_README).write_text("\n".join(readme_lines) + "\n", encoding="utf-8")

start_bat = r"""@echo off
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
"""
(root / NAME_START).write_text(start_bat, encoding="utf-8")

health_bat = r"""@echo off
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
"""
(root / NAME_HEALTH).write_text(health_bat, encoding="utf-8")

print("OK names:")
for p in sorted(root.iterdir()):
    print(" ", p.name.encode("unicode_escape").decode())
