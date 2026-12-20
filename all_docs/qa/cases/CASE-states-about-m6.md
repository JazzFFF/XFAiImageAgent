# CASE-states-about-m6

> CAP: CAP-UI-06（总检）· T-ABOUT-01 · T-UI-ADAPT  
> 里程碑: M6 · Mocks: `09-states` · `13-about` · `10-adaptive`

## 步骤与期望

| # | 步骤 | 期望 |
|---|------|------|
| 1 | `/states` | 空/错/载/未连接四标本卡 |
| 2 | 对照主台空画布、项目库加载、队列禁用 | 不另起皮肤 |
| 3 | `/about` | 版本 0.6.0 · 私有化声明 · 咨询占位 |
| 4 | 窄屏 ≤900px | wizard/workspace/states 单列（CSS 已有） |

## 证据
- `evidence/m6/SCR-09-states.png` · `SCR-13-about.png`

## 结果
**PASS**（2026-08-30）
