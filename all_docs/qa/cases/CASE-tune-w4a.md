# CASE-tune-w4a · W-Tune-4a 姿势 OpenPose

> CAP：CAP-TUNE-06a · CAP-TUNE-07（姿势路径）  
> 计划：`2026-08-31-TR-TUNE-W-Tune-4a-plan.md`

## 步骤

| # | 操作 | 期望 |
|---|------|------|
| 1 | `npm run verify:tune:w4a` | ok · 图含 LoadImage/DWPreprocessor/ControlNetLoader/Apply · KSampler.positive→cn_apply |
| 2 | 开启姿势、不传参考图点生成 | `[REF_REQUIRED]` 中文，不入队 |
| 3 | 无 openpose 权重 / 无预处理器节点 | Job 失败 `MODEL_MISSING` / `NODE_MISSING`，中文指引；**禁止**静默无控成功 |
| 4 | 有模型+节点：上传参考图、强度、文生 | params.control 有值；Comfy 真跑 |
| 5 | img2img 开姿势 | 同上可跑 |
| 6 | inpaint 开姿势 | UI 禁用 / API `CONTROL_UNSUPPORTED` |
| 7 | 「最近」回填 | control 开关/强度/模型名恢复；缺 ref 提示重传 |
| 8 | Z-Image + 姿势 | 不支持提示 |

## 证据

| 类型 | 路径 |
|------|------|
| 行为 | verify:tune:w4a |
| 视觉 | `all_docs/qa/evidence/tune/SCR-tune-w4a-control.png`（待实机） |
