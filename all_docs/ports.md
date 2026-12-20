# 本项目端口

> 权威全局表：`%USERPROFILE%\.cursor\ports\registry.yaml`  
> 项目：XFAiImageAgent | 更新日期：2026-08-30

| 服务 | 端口 | 说明 |
|------|------|------|
| Vite / Tauri 前端开发 | **3101** | `code/` 内前端 |
| Python 编排 orchestrator | **8101** | UI↔编排 HTTP JSON |
| ComfyUI（外部） | **8000**（Comfy Desktop 默认）/ **8188**（经典源码版） | 本机 Desktop：`<COMFY_APP_DIR>`；数据根：`<COMFY_DATA_DIR>`；设置里可改 Base URL |

无项目私有 Postgres/Redis（用本地 SQLite）。
