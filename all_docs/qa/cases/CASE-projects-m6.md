# CASE-projects-m6

> CAP: CAP-CHAT-09 · CAP-DATA-01  
> 里程碑: M6 · Mocks: `07` / `07b` / `07c` / `11`

## 步骤与期望

| # | 步骤 | 期望 |
|---|------|------|
| 1 | `POST /projects` 创建 M6Iso-A / M6Iso-B | 不同 `root_path`（`data/projects/<id>`） |
| 2 | `POST /sessions` 各绑一项目 | `session.project_id` 不串 |
| 3 | UI 项目库打开 A → 创作 | `localStorage.xfai_active_project_id=A`；新 session |
| 4 | 再打开 B | session 清空重建；资产不跨项目 |
| 5 | 表/卡切换 · 高级搜索 · 列设置 · 排序分页 | 对齐 mock `07` / `07b` |
| 6 | 空搜 / 空库 | 空态文案+新建 CTA（`07c`） |
| 7 | 新建整页 | 名称空 →「名称不能为空」 |

## 证据
- 行为: `evidence/m6/2026-08-30-m6-api.txt`（双项目根路径）
- 视觉: `SCR-07-projects.png` · `SCR-07b-project-cards.png` · `SCR-07c-projects-empty-search.png`

## 结果
**PASS**（2026-08-31 项目库 UI 补全）
