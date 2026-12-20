# TR-TUNE · W-Tune-4d 实现计划（结构控制 · 参考像/风格 IP-Adapter）

> **状态：** **代码已交** 2026-08-31 · 用户原话：`确认计划并开始 W-Tune-4d`  
> **For agentic workers:** 已授权并完成实现。  
> **Pl-Exec：** E2 已满足。  
> **verify：** `verify:tune:w4d`（回归 w4a～w4c）  
> **视觉：** `SCR-tune-w4d-ipadapter.png` 待实机

**Goal:** 结构控制增加 **参考像/风格（IP-Adapter）**：上传参考图 → 选已装 IP-Adapter 权重（及 CLIP Vision）→ 设强度；真注入 SD1.5 文生/改图；与姿势/线稿/草图/深度**互斥**；缺节点/缺模拒绝并中文指引（CAP-TUNE-06d + CAP-TUNE-07）；HIST 可回填。

**Architecture（与 4a–4c 的关键差异）：**  
IP-Adapter **不是** ControlNet 预处理器链路。本波次在 `control_graph`（或新 `ipadapter_graph.py`）拼装常见 **ComfyUI_IPAdapter_plus** 路径：  
`LoadImage(ref) → IPAdapterModelLoader + CLIPVisionLoader → IPAdapterApply（或 IPAdapterAdvanced）` 接到 **model**（LoRA 链之后），conditioning 通常不变。  
Worker 按 `control.type === "ipadapter"` 走专用分支；其它 type 仍走既有 `apply_hint_control`。

**Tech Stack:** 现有 `refs/` · inventory `ipadapter` 文件夹 · Studio `ControlPanel`  

**引用：** 专题 TR-TUNE · 4a–4c 已交  
**本波次 CAP：** CAP-TUNE-06d · CAP-TUNE-07（IP 路径）  
**不做：** FaceID 专用、多参考图、IP+ControlNet 叠加、inpaint IP、Z-Image、训练、自动下载商用权重二进制进 git

---

## 范围钉死

| 做 | 不做 |
|----|------|
| `type: "ipadapter"` + 参考图 + strength（0–2，默认 0.8） | 与 openpose/canny/scribble/depth 同时开 |
| 列表 `models/ipadapter`（及必要时 `clip_vision`）；默认选 filename 含 `ip-adapter` / `ip_adapter` 的第一项 | 无模时静默成功 |
| txt2img + img2img；inpaint 仍拒结构控制 | FaceID / InstantID（可后置） |
| 缺 IPAdapter* / CLIPVisionLoader / 权重 → fail 中文 | 平台内装自定义节点包 |

### 契约

```text
control: {
  type: "ipadapter",
  enabled: true,
  strength: 0.8,
  ipadapter_name: "ip-adapter-plus_sd15.safetensors",  // 可选
  clip_vision_name: "...",  // 可选，空则自动匹配
  ref_id / ref_path: "...",
  weight_type: "standard"   // P0 固定；Advanced 选项后置
}
```

`SUPPORTED_CONTROL_TYPES` 增加 `ipadapter`（UI 展示名「参考像」；勿用易混的裸 `ip`）。  
互斥：同一 Job 仅一种 `control.type`。

### 节点探测（object_info）

**Apply（优先）：**

1. `IPAdapterAdvanced`  
2. `IPAdapter` / `IPAdapterApply`（以本机 Aux/Plus 实际 class 为准，多候选）

**Loader：**

1. `IPAdapterModelLoader`  
2. `CLIPVisionLoader`（必须）

都无 Apply 或缺 CLIPVisionLoader → `NODE_MISSING`，文案含：安装 **ComfyUI_IPAdapter_plus**（或等价）+ 模型中心 `ipadapter_plus`。

### 权重匹配

| 资源 | 来源 | 子串 |
|------|------|------|
| IP-Adapter | `GET /models/ipadapters` 或 `list_models(..., "ipadapter")` | `ip-adapter` / `ip_adapter` / `ipadapter` |
| CLIP Vision | `list_models(..., "clip_vision")` | 优先 `CLIP-ViT-H` / `vit-h`；无则列表第一项；仍无 → `MODEL_MISSING` |

### 图拼装（相对 ControlNet）

1. LoRA 链完成后，取当前 KSampler.`model` 输入作为 IP 的 model in。  
2. 注入 LoadImage(ref) → IPAdapterModelLoader + CLIPVisionLoader → Apply；Apply 输出 model 写回 KSampler。  
3. **不**改写 positive/negative（除非所选 Apply 节点强制要求；P0 以官方 Plus 常见接线为准）。  
4. strength → Apply 的 `weight` / `weight`+`start_at`/`end_at`（Advanced 时 start=0 end=1）。

### UI

- ControlPanel：启用「参考像 · IP-Adapter」；权重下拉改拉 ipadapter 列表（非 controlnets hint）。  
- 可选第二下拉 CLIP Vision（有多项时）；仅一项则隐藏自动用。  
- 缺列表时链模型中心；开启后生成仍拒绝静默。

---

## 文件地图

| 文件 | 职责 |
|------|------|
| `app/comfy/ipadapter_graph.py`（推荐新建）或扩 `control_graph.py` | 探测、拼装、缺件文案 |
| `routes/models.py` | `GET /models/ipadapters`、可选 `GET /models/clip-visions` |
| `routes/jobs.py` | SUPPORTED 含 ipadapter；错误文案 |
| `queue/worker.py` | type=ipadapter 分支（上传 ref + apply_ipadapter） |
| `ControlPanel.tsx` | 启用选项；按 type 拉不同列表 |
| `verify_tune_w4d.py` | 假 object_info 断言 IPAdapter* + KSampler.model 接链 |
| CASE / changes / 对账 | 文档 |

**行为证据:** CASE-tune-w4d + `verify:tune:w4d`（回归 w4a–4c）  
**视觉证据:** `all_docs/qa/evidence/tune/SCR-tune-w4d-ipadapter.png`  
**verify:** `verify:tune:w4d`

---

## Task 1：ipadapter_graph + jobs/worker + API

- [x] **Step 1:** `normalize` 允许 ipadapter；strength 默认 0.8。  
- [x] **Step 2:** `resolve_ipadapter_nodes` / `apply_ipadapter_control`。  
- [x] **Step 3:** `GET /models/ipadapters`（+ clip_vision 列表）。  
- [x] **Step 4:** worker 分支；`MODEL_MISSING`/`NODE_MISSING` 中文。  
- [x] **Step 5:** `verify:tune:w4d`；回归 w4a–4c。

**验收：** 图中出现 IPAdapter* + CLIPVisionLoader；KSampler.model 指向 Apply；缺节点可测。

---

## Task 2：UI + HIST

- [x] **Step 1:** 下拉启用参考像；禁用项清空（结构四类齐）。  
- [x] **Step 2:** type=ipadapter 时拉 ipadapters；提交字段名对齐。  
- [x] **Step 3:** HIST 回填；缺 ref 提示。  
- [ ] **Step 4:** CASE + 截图（实机）。

---

## Task 3：文档

- [x] CAP-TUNE-06d 对账；changes；deferred；计划「代码已交」。

---

## 风险

| 风险 | 缓解 |
|------|------|
| Plus 节点 class_type / 输入名版本不一 | 多候选 + verify 假表；实机以 object_info 为准 |
| CLIP Vision 与 adapter 不匹配 | 中文提示常用 ViT-H；允许手选 |
| 与 ControlNet 接线混淆 | **独立** apply 函数，禁止复用 ControlNetApply |
| SDXL 权重误选 | P0 过滤/提示优先 sd15；手选自负 |

---

## 确认口令

- **`确认计划 W-Tune-4d`**  
- **`确认计划并开始 W-Tune-4d`**  
- 或修改（例如：P0 只要 IPAdapterAdvanced、不要 Face 相关）
