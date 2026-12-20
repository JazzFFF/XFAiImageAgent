# Wave1 · done-vs-todo（M7 收口）

> 日期：2026-08-30 · 对照冻结集 `本期必有CAP冻结.md`（42 条）

## Done（冻结 CAP 对账均为 PASS）

| 域 | CAP |
|----|-----|
| Comfy | COMFY-01…10 |
| Chat | CHAT-01…07 · CHAT-09 |
| Export | EXP-01…04 · EXP-07 |
| Priv | PRIV-01…05 |
| Data | DATA-01…04 |
| UI | UI-01…08 |
| Queue | QUEUE-POLICY |

机器门禁：`npm run verify:cap` · `npm run verify:cap:go` · `npm run verify:visual`

## Todo / 合法排除（非本期必有）

| 项 | 说明 |
|----|------|
| NSIS 安装包 | 设计允许后置；便携已落地 |
| 正式 Tauri 发行 exe 打进 App/ | Wave1 可用 Vite/开发布局回退；发行组装后置 |
| 内嵌完整 Python 运行时体积优化 | 风险表已记；venv junction 冒烟 |
| Wave2 咨询页真实联系方式 | 关于页占位 |
| demo 动线 `15-demo-walkthrough.html` | 可选对照，不得用 demo 数据冒充真图 |

## 演示动线

可选打开 `all_docs/design/visual/方案2/mocks/15-demo-walkthrough.html` 作导览；验收仍以 CASE + evidence + verify:cap:go 为准。
