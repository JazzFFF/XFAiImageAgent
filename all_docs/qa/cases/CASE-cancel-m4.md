# CASE-cancel-m4 · 取消不假成功

> CAP: CAP-COMFY-07  
> 日期：2026-08-30

## 步骤

| # | 步骤 | 期望 | 实际 | 判定 |
|---|------|------|------|------|
| 1 | 提交后 cancel | status=cancelled | e5dd9760… CANCELLED | Passed |
| 2 | 不写成功主图 | asset=null | 无 asset | Passed |
| 3 | 会话主资产 | 不因取消任务变更 | current 空/未变 | Passed |
| 4 | 语义 | 取消已发/结果丢弃 | note 含丢弃说明 | Passed |

## 证据
`all_docs/qa/evidence/m4/2026-08-30-m4-api.txt`
