# CASE-img2img-inpaint · M3 改图闭环

> CAP: CAP-COMFY-04/05 · CAP-CHAT-05/06 · CAP-DATA-04  
> 日期：2026-08-30 · Comfy :8000 · orch :8101

## 步骤与结果

| # | 步骤 | 期望 | 实际 | 判定 |
|---|------|------|------|------|
| 1 | `POST /jobs/img2img` 无主资产 | NO_ASSET | ok=false code=NO_ASSET | Passed |
| 2 | 有主图 img2img | 新 asset 落盘 | job 392bfae7… success · img2img_v1 | Passed |
| 3 | `POST /jobs/inpaint` 无 mask_id | MASK_REQUIRED | 禁止静默全局 | Passed |
| 4 | 上传蒙版 + inpaint | 真局部重绘 | job df3eb1c6… success | Passed |
| 5 | 参数快照 | prompt/seed/wf 入 job | params 完整 | Passed |

## 证据
- `all_docs/qa/evidence/m3/2026-08-30-m3-api.txt`
- `CAP-COMFY-04-img2img.png` · `CAP-COMFY-05-inpaint.png`
