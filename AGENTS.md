# Agent 备忘（XFAiImageAgent）

## 布局
- 代码：`code/`
- 文档：`all_docs/`
- 计划：`all_docs/plans/2026-08-30-XFAiImageAgent-Wave1-plan.md`（已确认 · E2）

## 进程 / 端口
| 服务 | 端口 |
|------|------|
| Vite / Tauri webview | 3101 |
| orchestrator | 8101 |
| ComfyUI（外部） | 8188 |

## API 唯一入口
`http://127.0.0.1:8101/api/v1/...`  
前端封装：`code/ui/src/api/client.ts`（禁止业务直连 Comfy）。

### 已实现（至 M7 · orch 0.6.0）
- `GET/PUT /settings` · `POST /settings/comfy/test`（库根 `PATH_PERMISSION`）
- `GET/POST/DELETE /projects`（搜索 q）
- `GET /health` 扩展检查项 · `POST /priv/env-export`
- Jobs / sessions / export / 队列取消等见 Wave1 计划 M2–M5
- 便携：`code/packaging/portable/` · 门禁：`cd code && npm run verify:cap` / `verify:cap:go` / `verify:all`

## 启动
`code/scripts/dev.bat` 或 `dev.ps1`

## 日志
`data/logs/orch-YYYYMMDD.log`（库根默认 `XFAiImageAgent/data`）

## 钉扎工作流
`code/workflows/txt2img_v1.json` · spike：`code/orchestrator/scripts/spike_comfy.py`
