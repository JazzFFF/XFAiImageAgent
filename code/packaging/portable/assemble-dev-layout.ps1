# Assemble portable root under a path WITH SPACES (junctions; no venv copy).
$ErrorActionPreference = "Stop"
$PortableTpl = $PSScriptRoot
$CodeRoot = (Resolve-Path (Join-Path $PortableTpl "..\..")).Path
$RepoRoot = (Resolve-Path (Join-Path $CodeRoot "..")).Path
$Stage = Join-Path $RepoRoot "data\tmp\portable with spaces\XFAi-portable"
Write-Host "[INFO] stage = $Stage"

$py = Join-Path $CodeRoot "orchestrator\.venv\Scripts\python.exe"
& $py (Join-Path $PortableTpl "_write_portable_files.py")
if ($LASTEXITCODE -ne 0) { throw "write portable files failed" }

# Copy via Python to preserve Unicode names (PS script encoding-safe)
$copyPy = @'
from pathlib import Path
import shutil, sys
src = Path(sys.argv[1])
dst = Path(sys.argv[2])
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir(parents=True)
names = [
    "README-\u79c1\u6709\u5316.txt",
    "\u542f\u52a8.bat",
    "\u5065\u5eb7\u68c0\u67e5.bat",
]
for n in names:
    shutil.copy2(src / n, dst / n)
print("copied", len(names))
'@
$copyPyPath = Join-Path $env:TEMP "m7-copy-portable.py"
Set-Content -Path $copyPyPath -Value $copyPy -Encoding ASCII
& $py $copyPyPath $PortableTpl $Stage

cmd /c "mklink /J `"$(Join-Path $Stage 'orchestrator')`" `"$(Join-Path $CodeRoot 'orchestrator')`"" | Out-Null
cmd /c "mklink /J `"$(Join-Path $Stage 'workflows')`" `"$(Join-Path $CodeRoot 'workflows')`"" | Out-Null
cmd /c "mklink /J `"$(Join-Path $Stage 'App')`" `"$(Join-Path $CodeRoot 'ui')`"" | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Stage "data") | Out-Null
Write-Host "[OK] assembled"
Write-Output $Stage
