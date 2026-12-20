# TR-TUNE · W-Tune-4a 实现计划（结构控制 · 姿势 OpenPose）

> **状态：** **代码已交** 2026-08-31 · 用户原话：`确认计划并开始 W-Tune-4a`  
> **用户触发：** `开始计划 W-Tune-4a` 起草后确认并开始  
> **For agentic workers:** 已授权改代码。  
> **Pl-Exec：** E2 已满足。  
> **verify：** `cd code && npm run verify:tune:w4a`（或 venv python `scripts/verify_tune_w4a.py`）  
> **视觉：** `SCR-tune-w4a-control.png` 待实机

**Goal:** 创作台可开关「姿势」结构控制：上传参考图 → 选已装 openpose 类 ControlNet → 设强度；真注入 SD1.5 文生（及可选改图）；缺模/缺预处理器节点时**拒绝生成并中文指引**（CAP-TUNE-06a + CAP-TUNE-07）；`params.control` 可历史回填。

**Architecture:**  
1. UI 提交 `control: { type: "openpose", enabled, strength, controlnet_name, ref_asset_id? }` + 参考图（新上传 → 项目 `refs/` 或复用 upload）。  
2. Worker：上传参考图到 Comfy → 在 pin 图上拼装 **LoadImage → OpenPose 预处理器 → ControlNetLoader → ControlNetApply**，接到 positive（及必要时 model）。  
3. 预处理器优先探测 Comfy `object_info` 中已有类名（见下表）；都没有 → `NODE_MISSING`，链模型中心/安装说明，**禁止**去掉 ControlNet 仍当成功。

**Tech Stack:** 现有 `upload_image` · graph 改写（类似 lora_graph）· inventory 的 `controlnet_openpose` · Studio `ControlPanel`  

**引用：** `专题L3-TR-TUNE-常用微调与模型中心.md`（互斥：同时仅一种结构控制）  
**本波次 CAP：** CAP-TUNE-06a · CAP-TUNE-07（姿势路径）  
**不做：** 线稿/深度/IP-Adapter（4b/c/d）、Z-Image ControlNet、多 ControlNet 叠加、在平台内手动画骨架编辑器

---

## 范围钉死

| 做 | 不做 |
|----|------|
| 姿势开关 + 参考图 + strength（0–2，默认 1.0） | 同时开线稿/深度 |
| 从 `models/controlnet` 列表选 openpose 匹配项（默认选 filename 含 openpose 的第一项） | 无模型时静默跑无控文生 |
| txt2img 必接；img2img **P0 也接**（同一 apply）；inpaint **P0 可延后**（计划默认：inpaint 开姿势 → 中文「局部重绘本波次暂不支持姿势，请关开关」） | 4b/c/d |
| 缺 `LoraLoader` 式：缺预处理器/ControlNet 节点或权重 → fail | 自动下载自定义节点包（仅文案指引） |

### 契约

```text
control: {
  type: "openpose",
  enabled: true,
  strength: 1.0,
  controlnet_name: "control_v11p_sd15_openpose.pth",  // 可选，空则自动匹配
  ref_path: "...",           // worker 侧
  preprocessor: "auto"       // 或具体 class_type
}
```

`enabled=false` / 缺省 = 与今日无 ControlNet 行为一致。

### 预处理器探测顺序（object_info）

1. `DWPreprocessor`（若存在）  
2. `OpenposePreprocessor`  
3. `AIO_Preprocessor` 且 mode=openpose（若 API 形态允许；否则跳过）  
都无 → `NODE_MISSING`，message 含：需安装 ComfyUI-ControlNetAux（或等价）+ 模型中心 openpose 项。

### ControlNet 应用节点

优先：`ControlNetApplyAdvanced`（positive/negative）；否则 `ControlNetApply`。  
强度写入 `strength` / `strength`+`start_percent`/`end_percent`（Advanced 时 start=0 end=1）。

### 与 LoRA 共存

先 apply LoRA 链，再对 **LoRA 之后的 model**（若 Apply 需要 model）及 **CLIP 编码后的 conditioning** 接 ControlNet。实现时在 `lora_graph` 之后调用 `control_graph.apply_openpose(...)`。

---

## 文件地图

| 文件 | 职责 |
|------|------|
| `code/orchestrator/app/comfy/control_graph.py` | 探测节点、拼装 openpose 子图、缺件错误结构 |
| `code/orchestrator/app/comfy/workflows.py` | prepare_txt2img/img2img 接受 `control` |
| `code/orchestrator/app/routes/jobs.py` | body.`control`；校验 enabled 时须有参考图 |
| `code/orchestrator/app/routes/assets.py` 或 jobs | `POST /refs` 上传参考图（或复用 masks 式 Form） |
| `code/orchestrator/app/queue/worker.py` | 上传 ref、apply control；NODE_MISSING / MODEL_MISSING |
| `code/orchestrator/app/queue/job_store.py` | attempts 暴露 `control` |
| `code/ui/src/features/tune/ControlPanel.tsx` | 开关、选图、强度、模型下拉 |
| `code/ui/src/pages/StudioPage.tsx` | 规格轨「结构控制」；提交/回填；互斥占位（仅 openpose） |
| `code/ui/src/api/jobs.ts` / `models.ts` | control 类型；`GET /models/controlnets?hint=openpose` |
| `code/orchestrator/scripts/verify_tune_w4a.py` | 假 object_info + 图断言含 ControlNetApply*；缺节点路径 |
| `all_docs/qa/cases/CASE-tune-w4a.md` | CASE（含 SC-TUNE-02/04 姿势） |
| `all_docs/changes/…-W-Tune-4a-姿势.md` | 变更 |

**Mocks:** 方案2 规格轨  
**行为证据:** CASE-tune-w4a + verify  
**视觉证据:** `all_docs/qa/evidence/tune/SCR-tune-w4a-control.png`  
**verify:** `verify:tune:w4a`

---

## Task 1：control_graph + jobs/worker + 参考图上传

**Files:** `control_graph.py` · workflows · jobs · worker · refs 上传 · verify

- [x] **Step 1:** `normalize_control(raw)`；enabled 时 type 必须 openpose（本波次）。  
- [x] **Step 2:** `apply_openpose_control(graph, *, image_name, controlnet_name, strength, preprocessor_class)`。  
- [x] **Step 3:** `resolve_preprocessor(object_info) -> class_type | None`。  
- [x] **Step 4:** `POST /refs`（project_id, session_id, file）→ `ref_id` + path。  
- [x] **Step 5:** txt2img/img2img body.`control` + `ref_id`；enabled 且无 ref → `REF_REQUIRED`。  
- [x] **Step 6:** worker：list controlnets 匹配；缺权重 → `MODEL_MISSING` 中文 + 模型中心；缺节点 → `NODE_MISSING`。  
- [x] **Step 7:** inpaint + control.enabled → 明确失败码 `CONTROL_UNSUPPORTED`（本波次）。  
- [x] **Step 8:** `verify:tune:w4a`（不依赖真 Comfy：纯图拼装 + 缺节点分支）。

**验收：** 开姿势无 ref / 无模型 / 无节点 三类错误均可测；图中出现 LoadImage+ControlNet*。

---

## Task 2：ControlPanel UI + HIST

**Files:** `ControlPanel.tsx` · StudioPage · api

- [x] **Step 1:** 折叠「结构控制」：类型固定姿势（预留下拉禁用 4b/c/d）。  
- [x] **Step 2:** 参考图 file input → 上传 refs；预览缩略图。  
- [x] **Step 3:** strength 滑条；controlnet 下拉（hint=openpose）。  
- [x] **Step 4:** 开启时生成须带 control；失败展示 error 不静默。  
- [x] **Step 5:** HIST 回填 control（参考图若 path_missing 则提示重选）。  
- [ ] **Step 6:** 截图 + CASE。

**验收:** SC-TUNE-04 实机（有模型时）；SC-TUNE-02 缺模拒绝。

---

## Task 3：文档与对账

- [x] CAP-CASE 增 CAP-TUNE-06a/07；changes；deferred；计划状态「代码已交」。

---

## 风险

| 风险 | 缓解 |
|------|------|
| 预处理器包未装 | 探测 + 中文安装名；不静默 |
| OpenPose 模型命名不一 | filename 子串 `openpose`；允许用户手选 |
| Apply 与 LoRA 边接错 | verify 断言 conditioning 来自 Apply 输出 |
| 参考图像素过大 | worker 侧可选缩到长边 1024（P0 建议做） |

---

## 确认口令

- **`确认计划 W-Tune-4a`**  
- **`确认计划并开始 W-Tune-4a`**  
- 或修改（例如：P0 只要 txt2img、img2img 也延后）
