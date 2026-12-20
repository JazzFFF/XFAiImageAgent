# CASE-txt2img-real · M2 真文生图

> CAP: CAP-COMFY-03 · CAP-CHAT-01/04 · CAP-DATA-04 · CAP-QUEUE-POLICY  
> 日期：2026-08-30 · 环境：Comfy Desktop :8000 · orch :8101 · ckpt SD1.5

## 步骤与结果

| # | 步骤 | 期望 | 实际 | 判定 |
|---|------|------|------|------|
| 1 | `POST /jobs/txt2img` 立即返回 job_id | 半异步 <1s | ~97ms | Passed |
| 2 | 轮询至 success | 真 PNG 落盘+sha256 | 512×512 PNG · sha a437f1a3… | Passed |
| 3 | 会话 current_asset | 仅成功绑定 | e4b16ab4… | Passed |
| 4 | 同 `client_request_id` 重提 | 幂等同 job | idempotent=true | Passed |
| 5 | 连续两单 | running≤1 | max_running=1 | Passed |
| 6 | `POST .../retry-seed` | 同种子再成功 | seed=2145017512 | Passed |
| 7 | `workflow_id=txt2img_poster_v1` | 不同 hash 成功 | hash 5a1d07bc… | Passed |
| 8 | 空 prompt | EMPTY_PROMPT | ok=false | Passed |
| 9 | expand-preview 无 LLM | 不阻断、保留原文 | used_expand=false | Passed |

## 证据

- `all_docs/qa/evidence/m2/2026-08-30-txt2img-api.txt`
- `all_docs/qa/evidence/m2/CAP-COMFY-03-real-apple.png`（Comfy 真产物）
- `all_docs/qa/evidence/m2/SCR-01-studio-live.png`（主台实机，若截图成功）

## 负向（已覆盖）

- 不完整 ckpt → MODEL_INCOMPLETE（worker 体积门槛）
- 无样张/假进度：产物来自 Comfy history→view
