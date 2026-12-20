# CASE-tune-w4c · W-Tune-4c 深度

> CAP：CAP-TUNE-06c · CAP-TUNE-07（深度路径）  
> 计划：`2026-08-31-TR-TUNE-W-Tune-4c-plan.md`

## 步骤

| # | 操作 | 期望 |
|---|------|------|
| 1 | `verify:tune:w4c` | ok · MiDaS + ControlNet* |
| 2 | `verify:tune:w4a` / `w4b` | 仍绿 |
| 3 | 类型「深度」、无参考图 | REF_REQUIRED |
| 4 | 无 depth 权重 / 无预处理器 | MODEL_MISSING / NODE_MISSING |
| 5 | 有模：深度参考图文生 | params.control.type=depth |
| 6 | HIST 回填 | type=depth 恢复 |

## 证据

| 类型 | 路径 |
|------|------|
| 行为 | verify:tune:w4c |
| 视觉 | `all_docs/qa/evidence/tune/SCR-tune-w4c-depth.png`（待实机） |
