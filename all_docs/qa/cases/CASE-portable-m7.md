# CASE-portable-m7

> CAP: CAP-DATA-01/02/03 · CAP-PRIV-03（日志）· R3 便携  
> 里程碑: M7

## 步骤与期望

| # | 步骤 | 期望 |
|---|------|------|
| 1 | `assemble-dev-layout.ps1` 组装到 `data/tmp/portable with spaces/XFAi-portable` | 路径含空格；含 `启动.bat` / `健康检查.bat` / README |
| 2 | 运行「健康检查.bat」 | exit 0；打印 `/health` JSON（orch 须已起） |
| 3 | 布局对照设计 §3.1 | App / orchestrator / data / workflows（junction 或实目录） |
| 4 | README | 写明 Comfy 不强制打包 |

## 证据
- `all_docs/qa/evidence/m7/2026-08-30-m7-portable.txt`
- `code/packaging/portable/`

## 结果
**PASS**（2026-08-30）
