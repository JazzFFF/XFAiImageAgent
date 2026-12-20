# CASE-versions-m3 · 版本轨同交

> CAP: CAP-CHAT-07 · CAP-UI-03 · CAP-QC（薄）  
> Mocks: `03-versions.html`  
> 对齐：`code/ui/src/align-m3.ts`

## 步骤与结果

| # | 步骤 | 期望 | 实际 | 判定 |
|---|------|------|------|------|
| 1 | `GET /sessions/{id}/versions` | 成功资产列表 | count≥6 | Passed |
| 2 | `POST /assets/{id}/set-current` | 切主图 | ok=true | Passed |
| 3 | 时间线+表格 UI | mock 03 | SCR-03 | Passed |
| 4 | 失败不可设主 | can_set_current=false / FAILED_VERSION | 仅 success 资产入列表 | Passed |

## 证据
- `all_docs/qa/evidence/m3/SCR-03-versions.png`
- API：`2026-08-30-m3-api.txt`
