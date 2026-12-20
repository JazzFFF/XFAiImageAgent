# 变更：对接本机 ComfyUI Desktop（S 盘）

> 日期：2026-08-30 | 来源：用户「已安装 Comfy」 | 状态：merged  
> 级别：L1

## 摘要
定位 Desktop 安装于 `<COMFY_APP_DIR>`。修复空/非法 `basePath`（不可落在安装目录内）→ `<COMFY_DATA_DIR>`（junction 复用 models/venv）。API 端口为 **8000**（非 8188）。编排测通 **Passed**。

## 代码/配置落点
- `%APPDATA%\ComfyUI\config.json` basePath
- `%APPDATA%\ComfyUI\extra_models_config.yaml`
- `code/orchestrator/app/settings_store.py` 默认 URL → `:8000`
- `all_docs/ports.md`
- UI Settings 默认 URL

## 测试
- `GET http://127.0.0.1:8000/system_stats` → 200
- `POST /api/v1/settings/comfy/test` → ok:true（RTX 5060 Ti）
- 证据：本变更 + 设置页可再点测通

## 说明
- Electron 用户数据仍在 `%APPDATA%\ComfyUI`（厂商桌面版惯例；应用与权重在 S:）
- Wave1 设置请用 Base URL：`http://127.0.0.1:8000`
