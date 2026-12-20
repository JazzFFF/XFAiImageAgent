# CASE-tune-w4b · W-Tune-4b 线稿/草图

> CAP：CAP-TUNE-06b · CAP-TUNE-07（线稿/草图路径）  
> 计划：`2026-08-31-TR-TUNE-W-Tune-4b-plan.md`

## 步骤

| # | 操作 | 期望 |
|---|------|------|
| 1 | `npm run verify:tune:w4b` | ok · CannyEdgePreprocessor + ControlNet*；scribble 注入 |
| 2 | `verify:tune:w4a` | 仍绿（姿势回归） |
| 3 | 类型切「线稿」、无参考图生成 | REF_REQUIRED |
| 4 | 无 canny 权重 / 无预处理器 | MODEL_MISSING / NODE_MISSING 中文 |
| 5 | 有模：线稿参考图文生 | params.control.type=canny |
| 6 | 草图类型同理 | type=scribble |
| 7 | 与姿势互斥（UI 单选） | 仅一种 type |
| 8 | HIST 回填 | type/强度/权重名恢复 |

## 证据

| 类型 | 路径 |
|------|------|
| 行为 | verify:tune:w4b |
| 视觉 | `all_docs/qa/evidence/tune/SCR-tune-w4b-canny.png`（待实机） |
