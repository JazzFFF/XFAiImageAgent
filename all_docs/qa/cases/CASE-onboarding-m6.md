# CASE-onboarding-m6

> CAP: CAP-UI-07  
> 里程碑: M6 · Mocks: `06-onboarding.html`

## 步骤与期望

| # | 步骤 | 期望 |
|---|------|------|
| 1 | 清除 `localStorage.xfai_onboarding_done` 后打开 App | 跳转 `/onboarding` |
| 2 | 三步同页：启动 / 测通 URL / 工作流 | 当前步高亮；可「跳过」 |
| 3 | 跳过进入创作 | 生成按钮仍因未测通禁用，文案指向设置 |
| 4 | 测通成功后「进入创作」 | 写入 done；可生成（需 Comfy 真通） |

## 证据
- 视觉: `evidence/m6/SCR-06-onboarding.png`
- 行为: Studio 既有 `disabled={!ok}` 门禁（M2）

## 结果
**PASS**（2026-08-30）· 已测通环境自动标记引导完成，避免开发机反复拦截。
