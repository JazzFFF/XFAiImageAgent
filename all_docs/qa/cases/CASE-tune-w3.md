# CASE-tune-w3 · W-Tune-3 LoRA

> CAP：CAP-TUNE-05  
> 计划：`2026-08-31-TR-TUNE-W-Tune-3-plan.md`

## 步骤

| # | 操作 | 期望 |
|---|------|------|
| 1 | `verify_tune_w3.py` | ok · 2× LoraLoader · KSampler 接链尾 |
| 2 | 创作台勾选 ≤5 个 LoRA，调权重后文生 | Job.params.loras 有值；Comfy 真跑 |
| 3 | 「最近」回填 | LoRA 勾选与权重恢复 |
| 4 | Z-Image + 仍选 LoRA | 失败中文 / UI 禁用 |
| 5 | 无 LoRA 文件 | 提示模型中心；普通文生仍可 |

## 证据

| 类型 | 路径 |
|------|------|
| 行为 | verify |
| 视觉 | `all_docs/qa/evidence/tune/SCR-tune-w3-lora.png`（待实机） |
