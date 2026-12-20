# TR-TUNE · W-Tune-2 实现计划（模型中心）

> **状态：** **已确认计划** 2026-08-31 · 用户原话：`确认计划 W-Tune-2` · **代码已交**（`开始 W-Tune-2`）  
> **用户触发：** 计划阶段由 `开始计划 W-Tune-2` 起草  
> **For agentic workers:** 用户 `确认计划 W-Tune-2` 后再生效；`开始 W-Tune-2` 后才改代码。  
> **Pl-Exec：** E2 — 开始写代码前须用户确认「开始 W-Tune-2」。

**Goal:** 本平台可**检测** Comfy 已装模型、用中文说明缺件路径，并支持**国内源下载**与**离线包导入**到 Comfy 约定目录（CAP-TUNE-03/04）；为后续 LoRA/ControlNet 铺路。

**Architecture:** Orchestrator 聚合 Comfy `GET /models/{folder}` + 本地「清单清单（manifest）」对比 → `GET /models/inventory`；下载任务异步落盘到可配置的 Comfy `models/` 根（或用户指定路径）；离线包 = zip/目录按 manifest 解压映射。UI：设置页「模型中心」主面板 + 创作台规格轨入口条（缺件时提示）。

**Tech Stack:** FastAPI · httpx 下载 · 现有 `comfy.client.list_models` · React Settings/Studio  

**引用：** `all_docs/requirements/专题L3-TR-TUNE-常用微调与模型中心.md`  
**本波次 CAP：** CAP-TUNE-03 · CAP-TUNE-04（及为 4* 预留的缺件文案结构）  
**不做：** LoRA 多选（W-Tune-3）、ControlNet 生成（W-Tune-4）、完整节点安装器、破解源、擅自捆绑商用权重二进制进 git  

---

## 范围钉死（本计划）

| 做 | 不做 |
|----|------|
| inventory：checkpoints / loras / controlnet / diffusion_models / text_encoders / vae / clip_vision（按 Comfy 文件夹名探测） | 保证所有第三方自定义节点自动安装 |
| 推荐清单（YAML/JSON 仓内）：每项 id、显示名、目标子目录、可选 ModelScope 模型 id、体积提示、用途（文生/LoRA/姿势…） | 运行时爬全网搜模 |
| 下载：settings 可配 `modelscope_endpoint` / 镜像；任务状态可查；失败中文 | 无断点续传极致优化（P1） |
| 离线导入：选 zip 或目录 → 校验 manifest → 复制到 `comfy_models_root/...` | 自动改用户 Comfy 配置文件（除非已有路径设置） |
| 创作台：缺推荐基础件时规格区黄条 +「打开模型中心」 | 本波次因缺 ControlNet 拦截生成（属 W-Tune-4 + CAP-TUNE-07；本波次只做**检测与获取**） |

### 关键路径设置

新增 settings（或复用扩展）：

```text
comfy_models_root: ""   # 空则尝试从 comfy_base_url 同机启发式 / 要求用户填写
                        # 例：<COMFY_MODELS_DIR> 或 Desktop 安装下的 models
modelscope_endpoint: "https://www.modelscope.cn"  # 可改镜像
```

若 `comfy_models_root` 未配置：inventory **仍可通过 Comfy API 列已装文件名**；下载/导入按钮要求先填路径（中文引导）。

---

## 文件地图

| 文件 | 职责 |
|------|------|
| `code/orchestrator/app/models/manifest.json`（或 `catalog/recommended_models.json`） | 推荐清单（无大文件） |
| `code/orchestrator/app/models/inventory.py` | 扫描 Comfy API + 对照 manifest → 缺件列表 |
| `code/orchestrator/app/models/download.py` | 下载任务队列（单飞/简单状态机） |
| `code/orchestrator/app/models/import_pack.py` | 离线包解压/拷贝 |
| `code/orchestrator/app/routes/models.py` | HTTP：inventory / download / import / jobs |
| `code/orchestrator/app/main.py` | 挂载 router |
| `code/orchestrator/app/settings_store.py` + `routes/settings.py` | 新 settings 键 |
| `code/ui/src/pages/ModelsPage.tsx` 或 Settings 内嵌 `ModelCenter.tsx` | 模型中心 UI（优先 Settings 第三栏/子页，避免新顶栏过早） |
| `code/ui/src/features/models/ModelCenterPanel.tsx` | 列表、下载、导入、重测 |
| `code/ui/src/pages/StudioPage.tsx` | 缺件黄条入口 |
| `code/ui/src/api/models.ts` | 客户端 |
| `code/orchestrator/scripts/verify_tune_w2.py` | manifest+normalize+假 inventory 测 |
| `all_docs/qa/cases/CASE-tune-w2.md` | CASE |
| `all_docs/changes/…-W-Tune-2模型中心.md` | 变更 |

**Mocks:** 方案2 settings / studio 规格轨 tokens；模型中心以表格+状态 pill 对齐现 UI  
**行为证据:** CASE-tune-w2 + verify  
**视觉证据:** `all_docs/qa/evidence/tune/SCR-tune-w2-models.png`  
**verify:** `verify:tune:w2`

---

## Task 1：清单 + inventory API

**Files:** `manifest.json` · `inventory.py` · `routes/models.py` · settings 键

- [ ] **Step 1:** 落盘推荐清单（至少覆盖后续波次占位）：
  - SD1.5 checkpoint 示例（可选，不强制下载）
  - 空槽：`loras`、`controlnet`（openpose/canny/depth）、`ipadapter`/`clip_vision` 各 1 条「占位推荐」带目标子目录与说明
  - 每条：`id`, `label`, `folder`, `filename_hint`, `modelscope_id?`, `purpose`, `required_for`（如 `tune4a_pose`）
- [ ] **Step 2:** `GET /api/v1/models/inventory` → `{ folders: {checkpoints: [...], loras: [...]}, recommended: [{... , installed: bool, match?: str, hint_path: "models/controlnet/..." }] }`
- [ ] **Step 3:** 已装判定：Comfy `list_models(folder)` 文件名包含 hint 或精确匹配；API 失败则 `ok:false` 中文。
- [ ] **Step 4:** `PUT /settings` 支持 `comfy_models_root`、`modelscope_endpoint`；Settings UI 可编辑。
- [ ] **Step 5:** `verify_tune_w2.py`：manifest 可解析；用假 list 测 installed 判定。

**验收：** 无 Comfy 时脚本仍绿；有 Comfy 时 inventory 返回真实 checkpoints。

---

## Task 2：下载 + 离线导入

**Files:** `download.py` · `import_pack.py` · routes

- [ ] **Step 1:** `POST /models/download` `{ recommended_id }` → 若无 `comfy_models_root` 或无 `modelscope_id` → 明确错误码 `MODELS_ROOT_REQUIRED` / `NO_DOWNLOAD_URL`。
- [ ] **Step 2:** 后台任务：从 ModelScope（或可配置镜像 URL 模板）拉文件到 `{comfy_models_root}/{folder}/`；`GET /models/downloads/{id}` 查进度/失败原因。
- [ ] **Step 3:** `POST /models/import`：multipart zip **或** JSON `{ source_dir }`（本机路径，私有化桌面信任本机）；按 zip 内 `xfai-models-manifest.json` 或扁平 folder 映射拷贝。
- [ ] **Step 4:** 导入/下载完成后可选提示「请在 Comfy 刷新模型」；再调 inventory。
- [ ] **Step 5:** 安全：路径限制在 `comfy_models_root` 下（防 path traversal）；拒绝把文件写到仓库 `code/`。

**验收：** 离线：准备最小假 zip（小文件）导入后 inventory `installed=true`（可用临时 root）；下载：无网环境允许 DEFER 实机，但错误路径可测。

---

## Task 3：UI 模型中心 + 创作台入口

**Files:** `ModelCenterPanel.tsx` · Settings 或轻量路由 · Studio 黄条 · `api/models.ts`

**Mocks:** 方案2 settings  
**行为证据:** CASE-tune-w2  
**视觉证据:** SCR-tune-w2-models.png  
**verify:** verify:tune:w2

- [ ] **Step 1:** Settings 增加「模型」分区（或子页）：展示 recommended 表（用途、已装/缺、路径提示、下载、重测）。
- [ ] **Step 2:** 「导入离线包」按钮（Tauri/web：选文件；web 可用 file input）。
- [ ] **Step 3:** Studio 规格轨：若 inventory 报「后续姿势推荐缺件」或基础 catalog 空，显示黄条 + 链到设置模型区（本波次不阻断生成）。
- [ ] **Step 4:** 截图 + CASE；对账表追加 CAP-TUNE-03/04。

**验收:** SC-TUNE-03 路径可演示；中文缺件路径可读。

---

## 风险

| 风险 | 缓解 |
|------|------|
| 不知 Comfy Desktop 真实 models 路径 | 强制用户填 `comfy_models_root`；API 列表仍可用 |
| ModelScope API/条款变化 | URL 可配置；失败给手动下载说明链接字段 |
| 大文件撑爆盘 | 清单标体积；下载前确认文案 |
| 许可 | 清单注明「用户自备权重」；仓内不提交 `.safetensors` |

---

## 与后续波次接口

W-Tune-3/4 只消费：

- `inventory.recommended` 的 `required_for` / `installed`
- `comfy_models_root` 已配置

---

## 确认口令

- **`确认计划 W-Tune-2`** — 计划生效  
- **`确认计划并开始 W-Tune-2`** — 生效并立刻实现  
- 或指出修改（例如：模型中心必须独立顶栏路由）
