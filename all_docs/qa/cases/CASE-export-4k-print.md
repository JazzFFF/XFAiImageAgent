# CASE-export-4k-print · M5 交付导出

> CAP: CAP-EXP-01/02/03/04/07 · CAP-UI-04  
> 日期：2026-08-30

## 步骤

| # | 步骤 | 期望 | 实际 | 判定 |
|---|------|------|------|------|
| 1 | A4@300dpi 公式 | 2480×3508 | match | Passed |
| 2 | POST export kind=4k | 长边 3840 真像素 | PIL (3840,3840) | Passed |
| 3 | POST export kind=print | 像素图+说明.txt | print.png + 说明 | Passed |
| 4 | 无主资产 | NO_ASSET | ok | Passed |
| 5 | GET /exports | 列表；丢失标 | count≥2 | Passed |
| 6 | 非仅 DPI | method=lanczos | export_local_v1 | Passed |

## 证据
- `all_docs/qa/evidence/m5/2026-08-30-m5-api.txt`
- `CAP-EXP-02-4k.png` · `CAP-EXP-04-print.png`
- `SCR-04-export.png`
