# CASE-tune-w2 · W-Tune-2 模型中心

> CAP：CAP-TUNE-03 / CAP-TUNE-04  
> 计划：`2026-08-31-TR-TUNE-W-Tune-2-plan.md`

## 步骤

| # | 操作 | 期望 |
|---|------|------|
| 1 | `verify_tune_w2.py` | ok · CAP-TUNE-03/04 |
| 2 | GET `/models/inventory`（orch 重启后） | folders + recommended + gaps |
| 3 | 设置 · 模型中心：填 models 根、重新检测 | 表格显示已装/缺 |
| 4 | 导入含 `xfai-models-manifest.json` 的小 zip | 文件落入 models 子目录；重测变绿 |
| 5 | 点「获取」无直链项 | `NO_DOWNLOAD_URL` 中文说明（不崩溃） |
| 6 | 创作台右侧黄条 | 缺件时出现；链到 `/settings#models` |

## 证据

| 类型 | 路径 |
|------|------|
| 行为 | verify + API |
| 视觉 | `all_docs/qa/evidence/tune/SCR-tune-w2-models.png`（待实机） |

## 结果

| SC | 状态 |
|----|------|
| SC-TUNE-03 | 离线导入 verify 覆盖；实机 UI 待截 |
| SC-TUNE-02/04 | 后续波次 |
