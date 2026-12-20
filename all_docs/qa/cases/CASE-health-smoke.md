# CASE-health-smoke

> 里程碑：M0 · 契约冒烟  
> CAP：无（骨架） · 关联 Task：T-QA-M0 / T-M0-01 / T-M0-02

## 前置
- orchestrator 已启动于 `127.0.0.1:8101`
- （可选）Vite `127.0.0.1:3101`

## 步骤
1. `GET http://127.0.0.1:8101/api/v1/health`
2. 确认 JSON 含 `"ok": true`
3. （可选）打开 UI，页面显示编排服务「正常」

## 通过判据
- HTTP 200
- body.ok === true
- 非样张/假数据（本端点为真进程响应）

## 本轮执行
| 日期 | 结果 | 证据 |
|------|------|------|
| 2026-08-30 | **Passed** | `all_docs/qa/evidence/m0/2026-08-30-health.txt` |
