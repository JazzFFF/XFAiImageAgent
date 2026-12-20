# TR-TUNE · W-Tune-3 实现计划（LoRA 多选 + 权重）

> **状态：** **已确认计划** 2026-08-31 · 用户原话：`确认计划 W-Tune-3` · **代码已交**（`开始 W-Tune-3`）  
> **用户触发：** 计划阶段由 `开始计划 W-Tune-3` 起草  
> **For agentic workers:** `确认计划 W-Tune-3` 后再生效；`开始 W-Tune-3` 后才改代码。  
> **Pl-Exec：** E2 — 开始写代码前须用户确认「开始 W-Tune-3」。

**Goal:** 创作台可从 Comfy 已装 LoRA 列表中**多选**并设 **model/clip 权重**，真实注入 SD1.5 文生/改图/局部工作流；参数写入 `Job.params.loras` 且 HIST 可回填（CAP-TUNE-05）。

**Architecture:** `list_models(..., "loras")` 供 UI；提交时 `params.loras = [{name, strength_model, strength_clip}]`；`workflows.prepare_*` 在 Checkpoint 与 KSampler/CLIPEncode 之间链式插入标准 `LoraLoader` 节点（Comfy 核心节点，非自定义）。Z-Image **本波次不接 LoRA**（UI 禁用并中文说明）。

**Tech Stack:** 现有 pin JSON + graph 改写 · FastAPI jobs · Studio 规格轨 `LoraPanel` · W-Tune-2 inventory 仅作「目录空」提示  

**引用：** `专题L3-TR-TUNE-常用微调与模型中心.md`  
**本波次 CAP：** CAP-TUNE-05  
**不做：** ControlNet/IP-Adapter（W-Tune-4）、LoRA 训练、自动从 Civitai 搜模、Z-Image LoRA、超过 N 条无上限堆叠（见下）

---

## 范围钉死

| 做 | 不做 |
|----|------|
| 多选已装 LoRA（最多 **5** 条，防图爆炸） | 无限条数 |
| 每条 `strength_model` / `strength_clip`（0–2，默认 0.8 / 0.8） | 逐层 block 权重（高级后置） |
| txt2img / img2img / inpaint（SD1.5）注入 | Z-Image 本波次 |
| `params.loras` + attempts 回填 | 静默丢掉用户选择 |
| 列表为空 → 链到模型中心（不阻断无 LoRA 的生成） | 因无 LoRA 禁止文生 |

### 契约

```text
loras: [
  { "name": "foo.safetensors", "strength_model": 0.8, "strength_clip": 0.8 }
]
```

空数组 / 缺省 = 行为与今日一致（无 LoraLoader）。

### Graph 注入策略

1. 找到 `CheckpointLoaderSimple` 节点 id（ckpt）。  
2. 对每条 LoRA 新建 `LoraLoader`：`model`/`clip` 接上一条输出；`lora_name`/`strength_*` 注入。  
3. 所有原引用 ckpt `model`/`clip` 的边（KSampler.model、CLIPTextEncode.clip）改接到链尾。  
4. 缺 `LoraLoader` 类（极旧 Comfy）→ Job 失败 `NODE_MISSING` 中文，**禁止**静默跳过仍报成功。

---

## 文件地图

| 文件 | 职责 |
|------|------|
| `code/orchestrator/app/comfy/lora_graph.py` | 纯函数：给 graph 挂 LoraLoader 链 |
| `code/orchestrator/app/comfy/workflows.py` | prepare_* 增加 `loras` 参数并调用 |
| `code/orchestrator/app/comfy/tune.py` 或新 `loras.py` | normalize_loras 校验 |
| `code/orchestrator/app/routes/jobs.py` | body.`loras` → params |
| `code/orchestrator/app/queue/worker.py` | 读 params.loras 传入 prepare；Z-Image 若带 loras → 失败或忽略策略：**失败并提示** |
| `code/orchestrator/app/routes/models.py` 或 settings catalog | `GET /models/loras` 快捷列表（可复用 inventory.folders.loras） |
| `code/ui/src/features/tune/LoraPanel.tsx` | 多选 + 权重滑条 |
| `code/ui/src/pages/StudioPage.tsx` | 规格轨折叠「LoRA」；提交/回填 |
| `code/ui/src/api/jobs.ts` | 类型 |
| `code/orchestrator/scripts/verify_tune_w3.py` | 图上断言 LoraLoader 数量与强度 |
| `all_docs/qa/cases/CASE-tune-w3.md` | CASE |
| `all_docs/changes/…-W-Tune-3-LoRA.md` | 变更 |

**Mocks:** 方案2 规格轨  
**行为证据:** CASE-tune-w3 + verify  
**视觉证据:** `all_docs/qa/evidence/tune/SCR-tune-w3-lora.png`  
**verify:** `verify:tune:w3`

---

## Task 1：normalize + graph 注入 + jobs/worker

**Files:** `lora_graph.py` · `workflows.py` · `jobs.py` · `worker.py` · `verify_tune_w3.py`

- [ ] **Step 1:** `normalize_loras(raw) -> list`：去重 name、夹紧权重、最多 5 条；非法丢弃并记日志可选。  
- [ ] **Step 2:** `apply_loras(graph, loras) -> graph`：链式 LoraLoader；单测/verify 用 txt2img_v1 pin。  
- [ ] **Step 3:** `prepare_txt2img/img2img/inpaint` 增加 `loras=`；prepare 末尾 apply。  
- [ ] **Step 4:** Job body + params.`loras`；worker 传入；Z-Image + 非空 loras → `UNSUPPORTED_ENGINE` 中文。  
- [ ] **Step 5:** attempts 已含 params；确保 list_session_attempts 暴露 `loras` 字段（与 wizard/tune 并列）。  
- [ ] **Step 6:** `verify:tune:w3` 绿。

**验收：** 2 条 LoRA 时图中恰有 2 个 LoraLoader；KSampler.model 指向链尾。

---

## Task 2：LoraPanel + Studio 接线

**Files:** `LoraPanel.tsx` · `StudioPage.tsx` · `api/jobs.ts` · 可选 `GET /models/loras`

**Mocks:** 方案2 studio 规格轨  
**行为证据:** CASE-tune-w3  
**视觉证据:** SCR-tune-w3-lora.png  

- [ ] **Step 1:** 拉取 loras 列表（inventory 或专用 endpoint）。  
- [ ] **Step 2:** UI：勾选 + 两条权重；「清空」；空列表提示链模型中心。  
- [ ] **Step 3:** submit* 带 `loras`；HIST 回填。  
- [ ] **Step 4:** Z-Image 场景隐藏/禁用面板。  
- [ ] **Step 5:** 截图 + CASE + 对账 CAP-TUNE-05。

**验收:** 实机选 1 个 LoRA 出图且 params 可回看（有 Comfy+文件时）；无文件时 UI 仍可用且不崩。

---

## Task 3：文档收口

- [ ] changes 定稿；计划状态「代码已交」；deferred 更新。

---

## 风险

| 风险 | 缓解 |
|------|------|
| LoRA 与 checkpoint 架构不匹配 | 失败由 Comfy 返回；映射中文 COMFY_ERROR |
| 节点 id 冲突 | 使用 `lora_{i}` / uuid 短后缀 |
| 多 LoRA 显存 | 上限 5 + UI 提示 |

---

## 确认口令

- **`确认计划 W-Tune-3`**  
- **`确认计划并开始 W-Tune-3`**  
- 或修改（例如上限改为 3、或 clip 权重默认 1.0）
