# CASE-comfy-test

> M1 · CAP-COMFY-01 / CAP-UI-05  
> Task：T-SET-01 · T-QA-M1

## 前置
- orchestrator :8101
- Comfy 可未启动（负向）或已启动（正向）

## 步骤
1. `POST /api/v1/settings/comfy/test` body `{"base_url":"http://127.0.0.1:8188"}`
2. Comfy 未启 → `ok:false` 且 `error.code` 为 `COMFY_DOWN`（或超时码），**不得**假成功
3. UI `/settings` Step1 点「测通」→ 失败 pill / 成功 pill 与 API 一致
4. 未测通时创作台「生成」禁用并链到设置

## 通过判据
- 真探针（HTTP 打 Comfy），无 stub
- 中文可读失败原因

## 本轮执行
| 日期 | 结果 | 证据 |
|------|------|------|
| 2026-08-30 | **Passed（负向·COMFY_DOWN）** | `all_docs/qa/evidence/m1/2026-08-30-comfy-test.txt` |
