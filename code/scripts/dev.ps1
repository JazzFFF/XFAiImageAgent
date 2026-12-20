# XFAiImageAgent · 开发启动（PowerShell）
# 端口：Vite 3101 · orchestrator 8101 · Comfy 8188（外部）
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Orch = Join-Path $Root "orchestrator"
$Ui = Join-Path $Root "ui"
$VenvPy = Join-Path $Orch ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPy)) {
  Write-Host "[INFO] 创建 orchestrator venv ..."
  python -m venv (Join-Path $Orch ".venv")
  & $VenvPy -m pip install -U pip
  & $VenvPy -m pip install -e $Orch
}

Write-Host "[INFO] 启动 orchestrator :8101"
Start-Process -FilePath $VenvPy -ArgumentList "-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8101" -WorkingDirectory $Orch -WindowStyle Normal

Set-Location $Ui
if (-not (Test-Path (Join-Path $Ui "node_modules"))) {
  npm.cmd install
}
Write-Host "[INFO] 启动 Vite :3101"
npm.cmd run dev
