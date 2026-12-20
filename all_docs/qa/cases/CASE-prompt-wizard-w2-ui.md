# CASE：W2 提示词向导 UI 模拟

> CAP：CAP-CHAT-W2 · 日期：2026-08-31  
> 命令：`cd code && npm run verify:w2:ui`

## 模拟步骤

| # | 操作 | 期望 | 结果 |
|---|------|------|------|
| 1 | 打开 `/studio`（跳过 onboarding） | 向导/自由切换可见 | PASS |
| 2 | 点击步骤「风格与用途」 | 可跳步 | PASS |
| 3 | 步骤 1 填「一只红苹果在木桌上」 | 下一步启用 | PASS |
| 4 | 逐步下一步 · 选写实摄影 · 填补充 | 到步骤 4 | PASS |
| 5 | 「预览合成」 | 出现英文 prompt 含主体+photorealistic | PASS |
| 6 | 「填入输入框」→ 切自由输入 | textarea 有合成内容 | PASS |
| 7 | API `POST .../compose` | ok + cyberpunk 关键词 | PASS |

## 视觉证据

`all_docs/qa/evidence/w2/`

- `SCR-w2-wizard-step1.png`
- `SCR-w2-wizard-step4.png`
- `SCR-w2-wizard-preview.png`
- `SCR-w2-wizard-filled-free.png`

## 备注

- 预览合成依赖 orchestrator **含 chat 路由**；旧进程会 HTTP 404。
- **重启 `dev.bat`** 后再手动点「预览合成」。
