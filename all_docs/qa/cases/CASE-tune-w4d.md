# CASE-tune-w4d · W-Tune-4d 参考像 IP-Adapter

> CAP：CAP-TUNE-06d · CAP-TUNE-07（IP 路径）  
> 计划：`2026-08-31-TR-TUNE-W-Tune-4d-plan.md`

## 步骤

| # | 操作 | 期望 |
|---|------|------|
| 1 | `verify:tune:w4d` | ok · IPAdapter* + CLIPVision · KSampler.model→ipa_apply |
| 2 | `verify:tune:w4a`～`w4c` | 仍绿 |
| 3 | 类型「参考像」、无参考图 | REF_REQUIRED |
| 4 | 无 IPAdapter 节点 / 无权重 | NODE_MISSING / MODEL_MISSING |
| 5 | 有模：参考像文生 | params.control.type=ipadapter |
| 6 | 与 ControlNet 类型互斥 | UI 单选 |
| 7 | HIST 回填 | type/权重/clip_vision |

## 证据

| 类型 | 路径 |
|------|------|
| 行为 | verify:tune:w4d |
| 视觉 | `all_docs/qa/evidence/tune/SCR-tune-w4d-ipadapter.png`（待实机） |
