# CASE-health-priv-m6

> CAP: CAP-PRIV-01 · CAP-PRIV-02 · CAP-PRIV-04 · CAP-PRIV-05  
> 里程碑: M6

## 前置
- orch `:8101` 已启动
- Comfy 可通可不通（不通时 comfy/gpu 应为 fail，属预期探测）

## 步骤与期望

| # | 步骤 | 期望 |
|---|------|------|
| 1 | `GET /api/v1/health` | `version=0.6.0`；`checks` 含 comfy/disk/gpu/workflows/cloud_sdk |
| 2 | `POST /api/v1/priv/env-export` | 返回本地 `path`；JSON 含 privacy.cloud_outpainting_sdk=none |
| 3 | `PUT /settings` `library_root=Z:\no_such_drive_xfai_m6` | `ok:false` · `PATH_PERMISSION` · 中文 message |
| 4 | 审查 `code/orchestrator/pyproject.toml` + `code/ui/package.json` | 无 openai/anthropic/replicate/fal 等云出图 SDK |
| 5 | UI `/health` | 表+「重新检查」「导出环境清单」；对照 mock 12 |

## 证据
- 行为: `all_docs/qa/evidence/m6/2026-08-30-m6-api.txt` · `env-export-sample.json`
- 视觉: `evidence/m6/SCR-12-health.png`

## 结果
**PASS**（2026-08-30）· Comfy 当时离线故 overall_ok=false，探测与私有化检查仍有效。
