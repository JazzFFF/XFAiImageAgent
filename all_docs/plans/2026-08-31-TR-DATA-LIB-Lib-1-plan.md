# TR-DATA-LIB · Lib-1 实现计划（项目库管理台）

> **状态：** **已确认计划** 2026-08-31 · 用户原话：`确认计划 Lib-1` · 视觉已批准  
> **For agentic workers:** 确认计划后用 executing-plans / subagent-driven-development 按 Task 勾选执行。  
> **Pl-Exec：** 开始写代码前须用户确认「开始 Lib-1」。

**Goal:** 交付项目库治理 P0：项目改名、详情页 `/projects/:id`（会话/资产/导出可删）、对齐已批 mock 07d；真删 SQLite + 库根文件。

**Architecture:** orch 增加 PATCH/library/级联 DELETE；UI 保留 `ProjectsPage` 列表并新增 `ProjectLibraryPage`；创作台 HIST「最近」不动。GC/备份不在本波。

**Tech Stack:** FastAPI · SQLite · React Router · 方案2 tokens  

**引用：**  
- 设计 `all_docs/design/2026-08-31-项目库管理台-设计.md`  
- 专题 `all_docs/requirements/专题L3-TR-DATA-LIB-项目库管理.md`  
- Mock `all_docs/design/visual/方案2/mocks/07d-project-detail.html`（**已批准**）

**本波次 CAP：** CAP-DATA-LIB-01…05  
**不做：** CAP-DATA-LIB-06/07（GC、备份）

---

## 文件地图

| 文件 | 职责 |
|------|------|
| `code/orchestrator/app/routes/projects.py` | PATCH 改名；GET `/{id}/library` |
| `code/orchestrator/app/routes/sessions.py` | DELETE session；可选 PATCH title |
| `code/orchestrator/app/routes/assets.py` | DELETE asset + purge + 清 current |
| `code/orchestrator/app/routes/exports.py` | DELETE export + purge |
| `code/orchestrator/app/db/schema.sql` + migrate | `sessions.title` 可空（若做改名会话） |
| `code/orchestrator/app/library/purge.py`（新建） | 路径在库根内校验；删文件助手 |
| `code/ui/src/pages/ProjectLibraryPage.tsx`（新建） | 详情三 Tab · 对齐 07d |
| `code/ui/src/pages/ProjectsPage.tsx` | 改名；链到 `/projects/:id` |
| `code/ui/src/App.tsx` | 注册路由 |
| `code/ui/src/api/projects.ts` / `library.ts` | 客户端 |
| `code/orchestrator/scripts/verify_lib_w1.py` | 无 Comfy：改名/library/删级联断言 |
| `code/package.json` | `verify:lib:w1` |
| `all_docs/qa/cases/CASE-lib-w1.md` | 行为 CASE |
| `all_docs/qa/CAP-CASE对账表.md` | 增 LIB 行（行为\|视觉） |

**Mocks:** 07 列表 · **07d 详情（已批）**  
**行为证据:** verify 脚本输出 → `all_docs/qa/evidence/lib/`  
**视觉证据:** 实机 SCR-07-lib-list.png · SCR-07d-lib-detail.png（对照 mock；待截不宣称视觉 GO）  
**verify:** `cd code && npm run verify:lib:w1`

---

## Task 1：后端 library API + purge

**Files:** `purge.py` · `projects.py` · `sessions.py` · `assets.py` · `exports.py` · `verify_lib_w1.py`

- [ ] Step 1: `safe_unlink(path)` 仅允许库根/项目 root 下  
- [ ] Step 2: `PATCH /projects/{id}` 改 name；`GET /projects/{id}/library` 返回 sessions/assets/exports/bytes 估算  
- [ ] Step 3: `DELETE /sessions|assets|exports` 级联语义按设计 §3  
- [ ] Step 4: `verify_lib_w1.py` 绿  
- [ ] Step 5: changes 记 API

**负向:** 路径穿越 → 拒绝；删不存在 → 404

---

## Task 2：列表改名 + 进详情

**Files:** `ProjectsPage.tsx` · `projects.ts` · `App.tsx`

- [ ] Step 1: 行操作「改名」对话框；保存调 PATCH  
- [ ] Step 2: 项目名 /「管理」链到 `/projects/:id`  
- [ ] Step 3: 批删确认文案含项目名（若尚未）

**Mocks:** 07  
**视觉:** 改名弹层可读；非骨架

---

## Task 3：ProjectLibraryPage 对齐 07d

**Files:** `ProjectLibraryPage.tsx` · `library.ts` · 样式（global 或页内 class，跟方案2）

- [ ] Step 1: 面包屑、标题、改名/删项目/打开创作  
- [ ] Step 2: 占用条（bytes；Lib-1 可粗算，GC 按钮 **禁用或隐藏** 并标注 Lib-2）  
- [ ] Step 3: Tab 会话 / 资产 / 导出 + 删除确认  
- [ ] Step 4: 打开会话 → studio + open API（对齐 HIST）  
- [ ] Step 5: 实机截图入 evidence（或标明待截）

**Mocks:** 07d  
**禁止:** 无 Tab 的纯 JSON 调试页冒充完成

---

## Task 4：CASE + 对账 + 收口

**Files:** `CASE-lib-w1.md` · `CAP-CASE对账表.md` · `changes/` · 设计/专题状态勾选

- [ ] Step 1: CASE 覆盖 SC-LIB-01…05  
- [ ] Step 2: 对账表行为\|视觉双列  
- [ ] Step 3: `npm run verify:lib:w1` 绿；未截视觉则视觉列「待实机」不得 GO

---

## 完成定义（Lib-1）

- CAP-DATA-LIB-01…05 行为 PASS（或书面 DEFER）  
- UI 对照 07d 可辨认（非骨架）  
- verify:lib:w1 绿  
- changes 已写  
- **不**宣称 Lib-2/3 完成  

---

## 确认句

用户请回复：`确认计划`（或 `确认计划 Lib-1`）→ 再 `开始 Lib-1` 后写代码。
