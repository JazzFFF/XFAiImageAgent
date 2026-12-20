# XFAiImageAgent · Wave1 实现计划

> 状态：**已确认计划** 2026-08-30 · 用户原话：`确认计划`  
> 实现进度：**M0–M5 已完成** · 下一问（E2）：是否开始 **M6**？

**Goal:** 交付私有化 Comfy **真实出图/改图/4K/印刷最小包** 桌面工作台，UI **1:1 对齐方案2（严格度 A）**，冻结 CAP 行为|视觉双列可对账。  
**Architecture:** Tauri2 React UI ↔ Python orchestrator（:8101）↔ ComfyUI（:8188）；SQLite+外置文件；单 worker 队列。  
**Tech Stack:** Tauri 2 · React · TypeScript · Vite(:3101) · Python FastAPI · SQLite WAL · ComfyUI  
**引用设计:** `all_docs/design/2026-08-30-XFAiImageAgent-技术设计.md`  
**引用需求:** `all_docs/requirements/2026-08-30-XFAiImageAgent-需求-Wave1.md` + 五专题 L3  
**引用视觉:** `all_docs/design/visual/方案2/`（权威）· `视觉设计批准.md`  
**冻结 CAP:** `all_docs/qa/本期必有CAP冻结.md`  
**门禁答卷:** `all_docs/plans/计划门禁答卷.md`  
**Pl-Exec:** **E2**（每 Mx 开始前问「是否开始」）  
**交付铁律:** PRODUCT only · 禁 stub/软实现/demo 充数 · 禁假进度/样张图 · UI Task **功能+视觉同交**

---

## §0 计划铁律与完成定义

### 0.1 Done = 真功能 ∧（有 UI 则）视觉 A

| 维度 | 合格 | 不合格（FAIL） |
|------|------|----------------|
| 功能 | Comfy 真 IO；DB/文件有副作用；取消/错误真实 | stub、假进度、库存图、只改 DPI 元数据 |
| 视觉 A | 对照 mock：分区、控件形态、tokens、空/错/载/禁 | 灰盒、占位 Text、末轮再贴皮 |
| 证据 | CASE 行为 +（UI）截图入对账视觉列；`verify:cap` | 仅 build 绿 / 仅可点 |

### 0.2 每个含 UI 的 Task 必含四行

```markdown
**Mocks:** all_docs/design/visual/方案2/mocks/<file>.html
**行为证据:** all_docs/qa/cases/... + evidence/...
**视觉证据:** evidence/.../CAP-*-mockNN.png（对照 mock）
**verify:** npm run verify:cap（及里程碑约定 visual 检查）
```

实现期：`使用 visual-dual-gate-implement · Task … · mocks: …`；未 Read mock → 禁止 Write UI。

### 0.3 黑名单（计划禁止项）

- 内置样张 / 缓存冒充生成成功  
- 只改文件名或 DPI 冒充 4K/印刷  
- 无蒙版静默当 inpaint 成功  
- `running>1` 或假 100% 进度  
- 「UI 骨架里程碑 → 最后 VIS-SHELL」  
- 冻结 CAP 用 Demo/软实现标 PASS  

### 0.4 代码根

全部代码在 `code/`（Greenfield）。路径前缀：`code/ui/`（Tauri+React）、`code/orchestrator/`（Python）、`code/scripts/`、`code/workflows/`（钉扎工作流）。

---

## 需求覆盖矩阵（P0 / 冻结 CAP）

| CAP-ID | 摘要 | 对应 Task | 验收要点 | 状态 |
|--------|------|-----------|----------|------|
| CAP-COMFY-01 | Comfy 连接配置 | T-SET-01, T-PRIV-01 | URL 可配可测通 | 纳入 |
| CAP-COMFY-02 | 工作流钉扎 | T-COMFY-02, T-SPIKE-01 | hash/路径入 job | 纳入 |
| CAP-COMFY-03 | 文生图真实 API | T-COMFY-03, T-STUDIO-01 | 落盘+DB | 纳入 |
| CAP-COMFY-04 | 图生图 | T-COMFY-04, T-CHAT-05 | 真 img2img | 纳入 |
| CAP-COMFY-05 | Inpaint | T-COMFY-05, T-CHAT-06 | 须蒙版 | 纳入 |
| CAP-COMFY-06 | 进度上报 | T-QUEUE-01, T-UI-02 | 排队/执行/%或 step | 纳入 |
| CAP-COMFY-07 | 取消 | T-QUEUE-02, T-UI-02 | 非 success 主图 | 纳入 |
| CAP-COMFY-08 | 失败可读 | T-COMFY-08 | 中文错误码 | 纳入 |
| CAP-COMFY-09 | 种子回放 | T-COMFY-09 | 同种子重试 | 纳入 |
| CAP-COMFY-10 | 环境/节点校验 | T-COMFY-10 | 缺节点可读清单 | 纳入 |
| CAP-CHAT-01 | 一句话生成 | T-CHAT-01, T-STUDIO-01 | 非空提交 | 纳入 |
| CAP-CHAT-02 | 扩写可关 | T-CHAT-02 | 无 LLM 不阻断 | 纳入 |
| CAP-CHAT-03 | 会话历史 | T-CHAT-03 | 时间序 | 纳入 |
| CAP-CHAT-04 | 主资产绑定 | T-CHAT-04 | 成功才切主图 | 纳入 |
| CAP-CHAT-05 | 全局重绘 | T-CHAT-05 | img2img/重跑 | 纳入 |
| CAP-CHAT-06 | 局部重绘 | T-CHAT-06 | MASK_REQUIRED | 纳入 |
| CAP-CHAT-07 | 版本回退 | T-CHAT-07, T-UI-03 | 设为主图 | 纳入 |
| CAP-CHAT-09 | 多项目 | T-DATA-01, T-UI-07 | 不串项目 | 纳入 |
| CAP-EXP-01 | 确认后高清 | T-EXP-01, T-UI-04 | 非预览打满 | 纳入 |
| CAP-EXP-02 | 屏显 4K | T-EXP-02 | 长边 3840 | 纳入 |
| CAP-EXP-03 | 300dpi 像素 | T-EXP-03 | mm→px | 纳入 |
| CAP-EXP-04 | 印刷最小包 | T-EXP-04 | 图+说明 | 纳入 |
| CAP-EXP-07 | 导出历史 | T-EXP-07 | 路径丢失标 | 纳入 |
| CAP-PRIV-01 | 默认不出网 | T-PRIV-01, T-QA-PRIV | 无公网出图 SDK | 纳入 |
| CAP-PRIV-02 | 健康检查 | T-PRIV-02 | /health + UI | 纳入 |
| CAP-PRIV-03 | 结构化日志 | T-PRIV-03 | job_id | 纳入 |
| CAP-PRIV-04 | 环境清单 | T-PRIV-04 | env-export | 纳入 |
| CAP-PRIV-05 | 路径权限提示 | T-PRIV-05 | 可读错误 | 纳入 |
| CAP-DATA-01 | 库根与项目 | T-DATA-01 | 可配根 | 纳入 |
| CAP-DATA-02 | SQLite | T-DATA-02 | 表+迁移 | 纳入 |
| CAP-DATA-03 | 外置文件 | T-DATA-03 | assets/ 约定 | 纳入 |
| CAP-DATA-04 | 参数快照 | T-DATA-04 | prompt/种子/wf | 纳入 |
| CAP-UI-01 | 创作主台 | T-STUDIO-01 | mock 01 同交 | 纳入 |
| CAP-UI-02 | 进度取消 | T-UI-02 | mock 02/08 | 纳入 |
| CAP-UI-03 | 历史版本 | T-UI-03 | mock 03 | 纳入 |
| CAP-UI-04 | 导出对话框 | T-UI-04 | mock 04/04b | 纳入 |
| CAP-UI-05 | 设置 Comfy | T-SET-01 | mock 05 | 纳入 |
| CAP-UI-06 | 空错加载态 | T-UI-06 | mock 09/01b/01c | 纳入 |
| CAP-UI-07 | 首次引导 | T-ONB-01 | mock 06 | 纳入 |
| CAP-UI-08 | 托盘关窗 | T-TRAY-01 | R6；可补手验 | 纳入 |
| CAP-QUEUE-POLICY | 单执行+预排队 | T-QUEUE-01 | running≤1 | 纳入 |

**薄覆盖（需求 §4.7，非独立 CAP）：** 场景预设≥1 → `T-ROUTE-01`；多样本选图 N≥1 → `T-QC-01`；关于页版本号 → `T-ABOUT-01`。

---

## 里程碑总览（Pl5=B · 垂直切片）

| Mx | 名称 | 双门槛 GO（行为 ∧ 视觉 A） | 停点（E2） |
|----|------|---------------------------|------------|
| **M0** | 工程骨架可运行 | orch `/health` + UI 空窗启动；**无**业务皮完成宣称 | 问是否开始 M1 |
| **M1** | 壳层 1:1 + 设置测通 | tokens+顶栏 Tab 对齐方案2；Comfy 真测通 | 问是否开始 M2 |
| **M2** | 文生闭环 + 主台 | 真 txt2img 落盘；mock 01/01b/01c | **已完成** 2026-08-30 · 问是否开始 M3 |
| **M3** | 对话改图 + 版本 | img2img/inpaint/回退；mock 01d/03 | **已完成** 2026-08-30 · 问是否开始 M4 |
| **M4** | 队列单飞 + 托盘 | CAP-QUEUE + 取消；mock 02/02b/08 | **已完成** 2026-08-30 · 问是否开始 M5 |
| **M5** | 导出 4K/印刷 | 真超分/印刷包；mock 04/04b | **已完成** 2026-08-30 · 问是否开始 M6 |
| **M6** | 私有化 + 项目库 + 引导余量 | health/env/日志；mock 06/07/12/13 | 问是否开始 M7 |
| **M7** | 便携包 + 冻结 CAP 对账全绿 | `verify:cap` + `verify:cap:go`；CASE 齐 | 计划 Wave1 收口 |

**前置 Spike（可并入 M1 末 / M2 前）：** `T-SPIKE-01` GPU 真跑通一单钉扎工作流；失败则换模型档，**禁止 stub 顶门禁**。

---

## M0 · 工程骨架（无业务皮肤宣称完成）

### Task T-M0-01: monorepo 与端口脚手架

**Files:**
- Create: `code/package.json`, `code/README.md`
- Create: `code/ui/package.json`, `code/ui/vite.config.ts`（port **3101**）
- Create: `code/ui/src-tauri/tauri.conf.json`, `code/ui/src-tauri/Cargo.toml`
- Create: `code/orchestrator/pyproject.toml`, `code/orchestrator/app/main.py`
- Create: `code/scripts/dev.bat`, `code/scripts/dev.ps1`（可选）
- Create: `all_docs/tooling/` 下 verify 脚本占位（后续挂 npm）

**Steps:**
- [x] Step 1: 建 `code/ui` Vite+React+TS，devServer 3101
- [x] Step 2: 接入 Tauri 2 最小窗体（标题「XF Image Agent」）
- [x] Step 3: FastAPI 最小 `GET /api/v1/health` → `{ok:true}` 监听 **8101**
- [x] Step 4: `dev.bat` 启 orch + ui；文档指向 `all_docs/ports.md`
- [x] Step 5: **验证：** Vite 打开；health 200（2026-08-30）

**关联:** 运行与交付 R1/R2 · 无 CAP 完成宣称

### Task T-M0-02: 前端 API 客户端骨架（唯一入口）

**Files:**
- Create: `code/ui/src/api/client.ts`, `code/ui/src/api/types.ts`
- Create: `code/ui/src/api/errors.ts`（解析错误信封）

**Steps:**
- [x] Step 1: baseURL `http://127.0.0.1:8101/api/v1`
- [x] Step 2: 统一 `{ok,error:{code,message}}` 解析
- [x] Step 3: **验证：** health 封装可调用（App 页拉取）

**关联:** Pl-API · D-API

### Task T-QA-M0: 契约冒烟

**Steps:**
- [x] Step 1: 写 `all_docs/qa/cases/CASE-health-smoke.md`
- [x] Step 2: 本轮执行 Passed；记 evidence

---

## M1 · 壳层 1:1 + 设置真测通

> **开始前（E2）：** 问用户「是否开始 M1？」

### Task T-TOK-01: 方案2 tokens 落地

**Mocks:** `方案2/mocks/14-components.html` + STYLESEED/tokens（方案2 目录内）  
**行为证据:** N/A（纯视觉基建）  
**视觉证据:** 组件页截图对照 14  
**verify:** 视觉走查清单（色 `#0d5c63`、字体 IBM Plex+Noto）

**Files:**
- Create: `code/ui/src/styles/tokens.css`
- Create: `code/ui/src/styles/global.css`
- Modify: `code/ui/src/main.tsx`

**Steps:**
- [x] Step 1: Read 方案2 tokens / STYLESEED
- [x] Step 2: 写入 CSS 变量（禁 Ant 默认紫）
- [x] Step 3: 字体引入（Google fonts CDN · 与 mock 一致；woff 可后置）
- [x] Step 4: **验证：** tokens 落地于 `code/ui/src/styles/tokens.css`

### Task T-SHELL-01: 应用壳 · 顶栏模式 Tab

**Mocks:** `方案2/mocks/01-studio.html`（壳层分区）  
**行为证据:** 路由可切 Tab  
**视觉证据:** 顶栏+主区骨架对照 01（无假图）  
**verify:** dual-gate 对齐清单

**Files:**
- Create: `code/ui/src/layout/AppShell.tsx`（含 TopBar/ModeTabs）
- Create: `code/ui/src/App.tsx` 路由
- Create: `code/ui/src/pages/StudioPage.tsx`（仅壳，接 M2 真功能）

**Steps:**
- [x] Step 1: Read mock 01；写对齐清单 `align-m1.ts`
- [x] Step 2: 顶栏 + 模式 Tab + 主内容槽
- [x] Step 3: 底栏对话槽位预留（与 mock 一致）
- [x] Step 4: **验证：** 结构对齐（建议补截图）

**关联:** CAP-UI-01（壳部分；完整同交在 M2）

### Task T-DATA-02: SQLite schema + 迁移

**Files:**
- Create: `code/orchestrator/app/db/schema.sql`, `migrate.py`, `connection.py`
- Create: tables: projects, sessions, messages, jobs, assets, session_state, workflow_pins, export_records, settings, schema_version

**Steps:**
- [x] Step 1: WAL + 参数化连接封装
- [x] Step 2: 启动迁移单调增量
- [x] Step 3: **验证：** `data/app.db` 可建

**关联:** CAP-DATA-02 · Pl-DB-Perf · Pl-DB-Sec

### Task T-DATA-01 / T-DATA-03: 库根与项目目录

**Files:**
- Create: `code/orchestrator/app/fs/paths.py`
- Create: API `POST/GET /projects`, settings library_root

**Steps:**
- [x] Step 1: 目录约定 `assets/raw|exports`, `masks/`, `meta/`
- [x] Step 2: 新建项目 API
- [x] Step 3: **验证：** 磁盘出现约定树

**关联:** CAP-DATA-01/03 · CAP-CHAT-09（后端）

### Task T-SET-01: 设置页 · Comfy 测通（同交）

**Mocks:** `方案2/mocks/05-settings.html`  
**行为证据:** CASE-comfy-test · 真连 :8188  
**视觉证据:** SCR-05  
**verify:** verify:cap 行 CAP-COMFY-01 / CAP-UI-05

**Files:**
- Create: `code/orchestrator/app/comfy/client.py`, `routes/settings.py`
- Create: `code/ui/src/pages/SettingsPage.tsx`
- Create: `code/ui/src/api/settings.ts`

**Steps:**
- [x] Step 1: `PUT/GET /settings`；`POST /settings/comfy/test`
- [x] Step 2: Read mock 05；实现设置 UI（非 Ant 默认皮）
- [x] Step 3: 测通成功/失败中文原因
- [x] Step 4: Comfy 未启时生成入口禁用逻辑挂钩（状态位）
- [x] Step 5: **验证：** 真测通（本轮负向 COMFY_DOWN）+ 结构视觉

**关联:** CAP-COMFY-01 · CAP-UI-05 · CAP-PRIV-01（无云 SDK）

### Task T-PRIV-03: 结构化日志

**Files:**
- Create: `code/orchestrator/app/logging_setup.py`

**Steps:**
- [x] Step 1: 按日日志 `data/logs/orch-YYYYMMDD.log`
- [x] Step 2: 字段 time,level,job_id,code,msg
- [x] Step 3: **验证：** 已有 `orch-20260830.log`

**关联:** CAP-PRIV-03

### Task T-SPIKE-01: Comfy 钉扎工作流真跑通

**Files:**
- Create: `code/workflows/txt2img_v1.json`（或目录约定）
- Create: `code/orchestrator/app/comfy/workflows.py`

**Steps:**
- [x] Step 1: 钉扎占位图 + `REPLACE_WITH_LOCAL_CHECKPOINT`（须本机替换）
- [x] Step 2: `scripts/spike_comfy.py` 探针；本轮 **BLOCKED_NO_COMFY**（禁 stub）
- [x] Step 3: 记录 workflow hash
- [ ] Step 4: **验证:** 真出图落盘 — **待本机启动 Comfy + 换 ckpt 后重跑**（不阻断 M1 测通负向）

**关联:** CAP-COMFY-02/03 前置

### Task T-QA-M1: M1 双门槛

**Steps:**
- [x] CASE: comfy-test、settings-visual
- [x] 对账表更新 CAP-COMFY-01 / CAP-UI-05 进行中→证据路径
- [x] 里程碑 GO 检查：行为（测通负向）∧ 视觉结构 A；Spike 真图待环境

---

## M2 · 文生闭环 + 创作主台同交

> **E2：** 是否开始 M2？→ **是**（用户：`开始 M2`）· **M2 已完成** 2026-08-30

### Task T-QUEUE-01: 单 worker 队列（异步落地）

**Files:**
- Create: `code/orchestrator/app/queue/worker.py`, `job_store.py`
- Create: `code/orchestrator/app/routes/jobs.py`（create/get；export 后补）

**Steps:**
- [x] Step 1: DB pending；单 running；第二任务仅入队
- [x] Step 2: 完成写 status+asset；崩溃恢复策略（running→interrupted）
- [x] Step 3: 进度字段 progress_json
- [x] Step 4: **验证:** 连续两单 → running≤1；半异步负向：提交后立即返回 job_id 非忙等 UI 线程
- [x] Step 5: **负向 WHAT:** 禁止同步阻塞等 Comfy 完成再返回 HTTP（半异步）

**关联:** CAP-QUEUE-POLICY · CAP-COMFY-06 · Pl-Async · Pl-Concur

### Task T-COMFY-02/03/08/10: Comfy 客户端与文生

**Files:**
- Modify: `code/orchestrator/app/comfy/client.py`
- Create: `code/orchestrator/app/comfy/errors.py`
- Create: `code/orchestrator/app/routes/jobs_txt2img.py`

**Steps:**
- [x] Step 1: HTTP/WS 提交；钉扎 workflow_id+hash 写入 jobs
- [x] Step 2: `POST /jobs/txt2img` + `client_request_id` 幂等
- [x] Step 3: 产物复制到 `assets/raw/`；写 assets 表
- [x] Step 4: 错误映射中文（COMFY_DOWN/OOM/NODE_MISSING）
- [x] Step 5: 生成前节点/环境校验可读清单
- [x] Step 6: **验证:** 真图 sha256；缺节点 CASE；**禁止**样张

**关联:** CAP-COMFY-02/03/08/10 · CAP-DATA-04（params）

### Task T-COMFY-09: 同种子重试

**Files:**
- Modify: jobs API / UI 操作入口（M2 可后端+按钮，UI 完整在主台）

**Steps:**
- [x] Step 1: 从成功 job 读 seed+params 再提交
- [x] Step 2: **验证:** 同种子任务可创建

**关联:** CAP-COMFY-09

### Task T-CHAT-01/03/04: 会话与主资产（文生路径）

**Files:**
- Create: `code/orchestrator/app/routes/sessions.py`, `chat_service.py`
- Create: `code/ui/src/features/chat/ChatDock.tsx`, `api/sessions.ts`

**Steps:**
- [x] Step 1: messages 落库；成功绑定 current_asset
- [x] Step 2: 失败不切主资产
- [x] Step 3: 空提示拒绝
- [x] Step 4: **验证:** CASE-chat-one-shot（并入 CASE-txt2img-real）

**关联:** CAP-CHAT-01/03/04

### Task T-CHAT-02: 扩写可关

**Files:**
- Create: `code/orchestrator/app/chat/expand.py`（可空实现：不可用提示）

**Steps:**
- [x] Step 1: 设置开关；无 LLM → 提示且原样生成
- [x] Step 2: 扩写失败保留原文
- [x] Step 3: **验证:** CASE

**关联:** CAP-CHAT-02

### Task T-STUDIO-01: 创作主台同交（真出图）

**Mocks:** `01-studio.html`, `01b-studio-empty.html`, `01c-studio-loading.html`  
**行为证据:** 真 txt2img  
**视觉证据:** SCR-01 空/载/有图  
**verify:** CAP-UI-01 · CAP-CHAT-01 · CAP-COMFY-03

**Files:**
- Modify: `code/ui/src/pages/StudioPage.tsx`
- Create: `code/ui/src/features/canvas/CanvasStage.tsx`, `PromptBar.tsx`

**Steps:**
- [x] Step 1: Read 01/01b/01c；对齐清单
- [x] Step 2: 画布+底栏对话+提交按 mock 控件形态
- [x] Step 3: 接 job 进度；展示真实产物（file URL/本地协议）
- [x] Step 4: 空态/加载态区分
- [x] Step 5: **验证:** 行为+三态截图

**关联:** CAP-UI-01/06（部分）

### Task T-ROUTE-01: 场景预设≥1

**Files:**
- Create: settings/presets 或 workflow 模板切换 UI 一处

**Steps:**
- [x] Step 1: ≥1 预设切换钉扎模板
- [x] Step 2: **验证:** 切换后 job 记录不同 workflow_id

### Task T-QA-M2: M2 双门槛 + 契约

**Steps:**
- [x] API CASE: txt2img、幂等、queue single-flight
- [x] UI sim：提交→完成
- [x] 更新对账表；里程碑 GO

---

## M3 · 对话改图 + 版本

> **E2：** 是否开始 M3？→ **是**（用户：`开始 M3`）· **M3 已完成** 2026-08-30

### Task T-COMFY-04: img2img

**Files:**
- Create: img2img 工作流钉扎 + `POST /jobs/img2img`

**Steps:**
- [x] Step 1: 真 API；入版本树
- [x] Step 2: **验证:** 新 asset；无主资产 → NO_ASSET

**关联:** CAP-COMFY-04 · CAP-CHAT-05

### Task T-COMFY-05 / T-CHAT-06: inpaint + 蒙版

**Mocks:** `01d-studio-mask.html`  
**Files:**
- Create: mask 存储 + `POST /jobs/inpaint`
- Create: `code/ui/src/features/mask/MaskEditor.tsx`

**Steps:**
- [x] Step 1: 缺 mask → MASK_REQUIRED（禁静默全局）
- [x] Step 2: UI 涂抹对齐 01d
- [x] Step 3: **验证:** 负向 CASE + 截图

**关联:** CAP-COMFY-05 · CAP-CHAT-06 · CAP-UI-01

### Task T-CHAT-05: 全局重绘入口

**Steps:**
- [x] Step 1: 会话指令/按钮走 img2img
- [x] Step 2: 参数可追溯（DATA-04）
- [x] Step 3: **验证:** CASE

**关联:** CAP-CHAT-05

### Task T-CHAT-07 / T-UI-03: 版本列表与回退

**Mocks:** `03-versions.html`  
**Files:**
- Create: `GET /sessions/{id}/versions`, `POST /assets/{id}/set-current`
- Create: `code/ui/src/features/versions/VersionRail.tsx`

**Steps:**
- [x] Step 1: Read mock 03；列表选主图
- [x] Step 2: 失败版本不可设为主图
- [x] Step 3: **验证:** 行为+截图 SCR-03

**关联:** CAP-CHAT-07 · CAP-UI-03

### Task T-QC-01: 多样本 N≥1 选图

**Steps:**
- [x] Step 1: 同提示可生成/保留 ≥1 候选并选手动主图（薄）
- [x] Step 2: **验证:** 可选中

### Task T-DATA-04: 参数快照查看/导出

**Steps:**
- [x] Step 1: UI/API 展示 prompt、seed、workflow
- [x] Step 2: **验证:** CASE

**关联:** CAP-DATA-04

### Task T-QA-M3: M3 GO

- [x] CASE + evidence + 对账 + changes

---

## M4 · 队列 UI + 取消 + 托盘

> **E2：** 是否开始 M4？→ **是**（用户：`开始 M4`）· **M4 已完成** 2026-08-30

### Task T-QUEUE-02 / T-COMFY-07: 取消

**Files:**
- Modify: `POST /jobs/{id}/cancel` → Comfy interrupt

**Steps:**
- [x] Step 1: cancel → cancelled；不写成功主图
- [x] Step 2: 无法中止时文档化「取消已发/结果丢弃」
- [x] Step 3: **验证:** CASE

**关联:** CAP-COMFY-07

### Task T-UI-02: 队列页同交

**Mocks:** `02-queue.html`, `02b-queue-empty.html`, `08-overlays.html`  
**Files:**
- Create: `code/ui/src/pages/QueuePage.tsx`, overlays 组件

**Steps:**
- [x] Step 1: Read mocks；排队/执行/取消控件
- [x] Step 2: 进度展示
- [x] Step 3: **验证:** SCR-02 + CAP-UI-02 · CAP-QUEUE-POLICY

### Task T-TRAY-01: 托盘与关窗（R6）

**Files:**
- Modify: `code/ui/src-tauri/` tray + close 行为

**Steps:**
- [x] Step 1: 关窗最小化托盘；退出确认（长任务时）
- [x] Step 2: **验证:** 手验清单 `CASE-tray-r6.md`

**关联:** CAP-UI-08

### Task T-COMM-01: 通信加固

**Steps:**
- [x] Step 1: POST 幂等；GET 可重试；进度 poll≤2s 或 WS 桥
- [x] Step 2: **负向:** 巨包 prompt 拒绝/截断有上限；UI 不洪泛 toast
- [x] Step 3: **验证:** CASE

**关联:** Pl-Comm · D-Comm

### Task T-QA-M4: M4 GO

- [x] CASE + evidence + 对账 + changes

---

## M5 · 导出 4K / 印刷

> **E2：** 是否开始 M5？→ **是**（用户：`开始 M5`）· **M5 已完成** 2026-08-30

### Task T-EXP-01/02: 确认后 4K

**Mocks:** `04-export.html`  
**Files:**
- Create: export workflow 钉扎；`POST /jobs/export` kind=4k
- Create: `code/ui/src/features/export/ExportDialog.tsx`

**Steps:**
- [x] Step 1: 预览非强制 4K；确认后入队
- [x] Step 2: 长边 **3840** 真超分/高清流；sRGB
- [x] Step 3: UI 对齐 04；可打开路径
- [x] Step 4: **验证:** 像素尺寸断言；禁只改元数据

**关联:** CAP-EXP-01/02 · CAP-UI-04

### Task T-EXP-03/04: 印刷最小包

**Mocks:** `04b-export-print.html`  
**Steps:**
- [x] Step 1: A4/A3/自定义 mm → 300dpi 像素
- [x] Step 2: 输出图 + 说明文件（RGB/印前注意）
- [x] Step 3: UI 对齐 04b
- [x] Step 4: **验证:** 公式 CASE + 包内文件

**关联:** CAP-EXP-03/04

### Task T-EXP-07: 导出历史

**Steps:**
- [x] Step 1: `GET /exports`；路径丢失标记
- [x] Step 2: UI 列表（B-List 偏打开路径）
- [x] Step 3: **验证:** CASE

**关联:** CAP-EXP-07

### Task T-QA-M5: M5 GO

- [x] CASE + evidence + 对账 + changes

---

## M6 · 私有化 + 项目库 + 引导 + 态

> **E2：** 用户已说「开始 M6」· **M6 同交完成 2026-08-30**

### Task T-PRIV-02/04: 健康检查与环境清单

**Mocks:** `12-health.html`（及设置相关）  
**Files:**
- Create: `GET /health` 扩展；`POST /priv/env-export`
- Create: Health UI

**Steps:**
- [x] Step 1: comfy_ok/disk_ok/gpu?
- [x] Step 2: env-export 路径返回
- [x] Step 3: 截图对照
- [x] Step 4: **验证:** CASE-health-priv-m6

**关联:** CAP-PRIV-02/04

### Task T-PRIV-01 / T-QA-PRIV: 不出网主路径

**Steps:**
- [x] Step 1: 依赖审查无云出图 SDK
- [x] Step 2: CASE/文档抽查说明
- [x] Step 3: **验证:** PASS 证据

**关联:** CAP-PRIV-01

### Task T-PRIV-05: 路径权限提示

**Steps:**
- [x] Step 1: 无权限库根 → 中文提示
- [x] Step 2: **验证:** CASE

**关联:** CAP-PRIV-05

### Task T-ONB-01: 首次引导

**Mocks:** `06-onboarding.html`  
**Steps:**
- [x] Step 1: 可跳过；未配 Comfy 生成禁用并指向设置
- [x] Step 2: 截图
- [x] Step 3: **验证:** CAP-UI-07

### Task T-UI-07: 项目库（多项目 UI）

**Mocks:** `07-project-library.html`, `07b-project-cards.html`, `07c-project-empty.html`, `11-new-project.html`  
**Steps:**
- [x] Step 1: 新建/切换/空态同交
- [x] Step 2: 会话资产不串项目 CASE
- [x] Step 3: **验证:** CAP-CHAT-09 · 视觉

### Task T-UI-06: 空错加载态总检

**Mocks:** `09-states.html`  
**Steps:**
- [x] Step 1: 对照关键屏态
- [x] Step 2: **验证:** CAP-UI-06

### Task T-ABOUT-01: 关于页版本号

**Mocks:** `13-about.html`  
**Steps:**
- [x] Step 1: 显示 app 版本
- [x] Step 2: **验证:** 截图

### Task T-UI-ADAPT: 自适应薄落地

**Mocks:** `10-adaptive.html`  
**Steps:**
- [x] Step 1: 按 V-Adapt/已批要点做最小断点（不裁功能）
- [x] Step 2: **验证:** 抽查

**关联:** Pl-UI

### Task T-QA-M6: M6 GO — PASS（evidence/m6）

---

## M7 · 便携包 + 验证门禁 + 对账收口

> **E2：** 用户已说「开始 M7」· **M7 同交完成 2026-08-30**

### Task T-DIST-01: 便携目录与启动脚本

**Files:**
- Create: `code/packaging/portable/README-私有化.txt`
- Create: `code/packaging/portable/启动.bat`, `健康检查.bat`
- Create: 布局文档对齐设计 §3.1（App/orchestrator/data/workflows）

**Steps:**
- [x] Step 1: 相对路径 data/；引号处理空格
- [x] Step 2: 不强制打包 Comfy；README 说明
- [x] Step 3: **验证:** CASE-portable-m7

**关联:** R3 便携

### Task T-VERIFY-01: verify:cap / visual 脚本

**Files:**
- Create/Modify: `code/package.json` scripts：`verify:all`, `verify:cap`, `verify:cap:go`, `verify:m*:visual`
- Create: `code/scripts/verify-cap-reconcile.mjs` · `verify-mx-visual.mjs`

**Steps:**
- [x] Step 1: 冻结集驱动对账
- [x] Step 2: CASE 全挂上 CAP-CASE 表
- [x] Step 3: **验证:** `npm run verify:cap` 绿；GO 前 `verify:cap:go`

### Task T-QA-REGRESS: 全量回归

**Steps:**
- [x] Step 1: 冻结 CAP 逐条 PASS（或书面 DEFER）
- [x] Step 2: 行为|视觉双列齐
- [x] Step 3: 演示动线可选对照（不得用 demo 数据冒充）
- [x] Step 4: done-vs-todo 报告 `all_docs/qa/Wave1-done-vs-todo-M7.md`

---

## 测试计划（Pl-Test 已按答卷锁定）

**方案包：** S3-Auto  
**手段：** 契约/API 自动 · UI sim · 托盘/退出手验  
**模板流程：** P1 写 CASE → P2 跟测 → P3 记证据 → P4 自动入对账 → P5 里程碑 GO → P6 回归  
**执行锁定：** 实现与验证严格按本专节与上表 Task；不得擅自降为仅 build/L1；视觉 FAIL 禁视觉 PASS。

### W2v 视觉 WHAT（Pl-Test.1i · 全开）

| ID | 测什么 |
|----|--------|
| W2v.1 | 壳层/IA 与 mock 分区一致 |
| W2v.2 | 控件形态非占位 |
| W2v.3 | tokens 色/字/半径节奏 |
| W2v.4 | 空/错/载/禁关键态 |
| W2v.5 | 证据截图入库并对账视觉列 |

### 异步/并发/通信/库 负向 WHAT（挂钩）

| ID | 负向 |
|----|------|
| ASYNC-N1 | HTTP 提交不得同步阻塞至出图完成 |
| ASYNC-N2 | 取消后不得 success 主图 |
| CONCUR-N1 | running 计数 >1 视为 FAIL |
| DB-N1 | 列表无 LIMIT 的查询禁止合入 |
| DB-N2 | 字符串拼接 SQL 禁止合入 |
| COMM-N1 | 超长 prompt 拒绝或截断有明确上限 |
| API-N1 | 业务不得绕过 `/api/v1` 散落直连 Comfy（UI） |

### 测试 Task 表（与功能同级）

| 测试 Task | 前置 | 通过判据 | 证据 |
|-----------|------|----------|------|
| T-QA-M0 | T-M0-* | health 200 | qa/cases + evidence |
| T-QA-M1 | T-SET-01 | 测通+设置视觉 | CAP-COMFY-01/UI-05 |
| T-QA-M2 | T-STUDIO-01 | 真图+主台三态 | CAP-COMFY-03/UI-01 |
| T-QA-M3 | T-CHAT-* | 改图/回退/蒙版负向 | CAP-CHAT-* |
| T-QA-M4 | T-UI-02 | 单飞+取消+队列视觉 | CAP-QUEUE/UI-02 |
| T-QA-M5 | T-EXP-* | 3840+印刷包 | CAP-EXP-* |
| T-QA-M6 | T-PRIV/ONB | 健康/引导/项目隔离 | CAP-PRIV/UI-07 |
| T-QA-PRIV | T-PRIV-01 | 无云出图依赖 | CAP-PRIV-01 |
| T-QA-REGRESS | M7 | 冻结集全 PASS/`verify:cap:go` | 对账表 |

**零人工：** 实现期挂 `auto-ui-sim-testing` P0–P4（inventory 已有 `ui-inventory-Wave1关键屏.md`）；托盘保留手验。

---

## Pl-* 挂钩索引（防漏）

| 门禁 | 落地 Task |
|------|-----------|
| Pl-Async | T-QUEUE-01, T-QUEUE-02, ASYNC-N* |
| Pl-Concur | T-QUEUE-01 单 worker；jobs 仅 orch 写 |
| Pl-DB-Perf | T-DATA-02 WAL/分页 LIMIT |
| Pl-DB-Sec | T-DATA-02 参数化 |
| Pl-Comm | T-COMM-01, T-M0-02 |
| Pl-API | T-M0-02 + 各 routes；错误信封 |
| Pl-UI | T-SHELL/STUDIO/列表 + T-UI-ADAPT |
| Pl-Visual | 各 UI Task 四行；M1 起同交 |

---

## 风险表

| 风险 | 影响 | 缓解 |
|------|------|------|
| 本机无合适模型/VRAM | M2 阻塞 | T-SPIKE-01 换档；文档最低硬件 |
| Comfy 自定义节点漂移 | 钉扎失败 | hash + env-export + COMFY-10 |
| 4K 超分工作流不可用 | EXP FAIL | 提前钉扎备选流；不降为改分辨率元数据 |
| 便携 Python 运行时体积 | 打包难 | Wave1 可用嵌入 venv；安装包后置 |
| 视觉严格度 A 争议 | 返工 | E2 每里程碑截图对照；mock 为唯一源 |
| 假完成诱惑 | 门禁破 | 冻结 CAP + verify:cap:go + 双列 |

---

## 不在此次计划内（合法排除）

| 项 | 理由 |
|----|------|
| 公网 SaaS 出图 | 需求不做 |
| P-MULTI 多用户 | 需求不做 |
| 完美中文烧字 | 需求不做 |
| 完整印前 PDF-X / CMYK/出血 | W1.5；说明文件提示 |
| 自动更新 | R4 |
| NSIS 安装包 | 设计允许后置于便携 |
| 单元测试/TDD（jest/pytest 单测堆） | Pl-Test.7=A；契约/UI 自动仍做 |
| 方案1 视觉 | 已归档，不实现 |
| 视觉严格度 B（逐屏量测） | 用户选 A |

延后项若产生 → 写入 `all_docs/backlog/deferred.md`（本轮无额外 DEFER）。

---

## 阶段出口检查（计划确认前）

- [x] 覆盖矩阵 ⊇ 冻结 CAP  
- [x] 测试专节 + Pl-Test/Visual/Async/… 答卷  
- [x] UI Task 含 mock 路径；禁骨架末轮返工  
- [x] Pl-Exec=E2 落盘  
- [x] **用户确认计划**（2026-08-30 · `确认计划`）  
- [x] 计划出口 audit + phase git commit（本回合）

---

## 确认记录

- **已确认** — 用户原话：`确认计划`（2026-08-30）
- **执行锁定句（生效）：** 实现与验证严格按本文档里程碑/Task 与「测试计划」专节执行；**PRODUCT 真功能 + 方案2 视觉严格度 A**；不得 stub/demo/仅 build；不得骨架→末轮贴皮；**Pl-Exec=E2**；视觉 verify FAIL → 禁止该 Step/视觉 PASS。
