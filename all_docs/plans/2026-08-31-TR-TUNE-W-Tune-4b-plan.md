# TR-TUNE · W-Tune-4b 实现计划（结构控制 · 线稿/草图 Canny·Scribble）

> **状态：** **代码已交** 2026-08-31 · 用户原话：`确认计划并开始 W-Tune-4b`  
> **For agentic workers:** 已授权并完成实现。  
> **Pl-Exec：** E2 已满足。  
> **verify：** `verify:tune:w4b`（回归 `verify:tune:w4a`）  
> **视觉：** `SCR-tune-w4b-canny.png` 待实机

**Goal:** 创作台结构控制在姿势之外，可选 **线稿（canny）** 或 **草图（scribble）**：上传参考图 → 选已装对应 ControlNet → 设强度；真注入 SD1.5 文生/改图；与姿势**互斥**（同时仅一种）；缺模/缺预处理器 → 拒绝并中文指引（CAP-TUNE-06b + CAP-TUNE-07）；`params.control` 可 HIST 回填。

**Architecture:**  
1. 复用 4a 的 `refs/`、`control` 契约壳、`ControlNetApply*` 接线；在 `control_graph` 增加 canny/scribble 预处理器探测与拼装（或泛化为 `apply_controlnet_hint`）。  
2. UI：结构控制类型下拉启用「线稿」「草图」；切换类型清空/重筛 `controlnets?hint=`，**禁止**多类型叠加。  
3. Worker：按 `control.type` 分支选预处理器与权重匹配；未知类型仍拒绝。

**Tech Stack:** 现有 `control_graph` · `POST /refs` · `GET /models/controlnets` · Studio `ControlPanel`  

**引用：** `专题L3-TR-TUNE-常用微调与模型中心.md` · 已落地 `W-Tune-4a`  
**本波次 CAP：** CAP-TUNE-06b · CAP-TUNE-07（线稿/草图路径）  
**不做：** 深度（4c）、IP-Adapter（4d）、多 ControlNet 叠加、手绘线稿编辑器、Z-Image ControlNet、放宽 inpaint（仍沿 4a：局部重绘开结构控制 → `CONTROL_UNSUPPORTED`）

---

## 范围钉死

| 做 | 不做 |
|----|------|
| `type: "canny"` / `"scribble"` + 参考图 + strength（0–2，默认 1.0） | 与 openpose 同时启用 |
| 权重默认匹配 filename 含 `canny` / `scribble`（或 `scribble`/`sketch`） | 无模型时静默无控成功 |
| txt2img + img2img；inpaint 仍拒绝结构控制 | 4c/4d |
| 缺预处理器/ControlNetLoader/权重 → fail 中文 | 自动装自定义节点包 |

### 契约（相对 4a 扩展）

```text
control: {
  type: "canny" | "scribble" | "openpose",  // 互斥，仅一种
  enabled: true,
  strength: 1.0,
  controlnet_name: "control_v11p_sd15_canny.pth",  // 可选
  ref_id / ref_path: "...",
  preprocessor: "auto" | 具体 class_type
}
```

`normalize_control`：允许 `openpose|canny|scribble`；其它 type → 调用方 `CONTROL_UNSUPPORTED`。  
jobs `_attach_control`：去掉「仅 openpose」硬拒绝；按 type 校验 ref；inpaint 仍拒。

### 预处理器探测（object_info · 按 type）

**canny（顺序）：**

1. `CannyEdgePreprocessor`  
2. `CannyPreprocessor`  
3. `AIO_Preprocessor` 且可设 mode=canny（若输入形态清晰；否则跳过）  

**scribble（顺序）：**

1. `ScribblePreprocessor`  
2. `Scribble_XDOGpreprocessor` / `ScribbleXdogPreprocessor`（探测实际 class_type）  
3. 无则 `NODE_MISSING`（文案：需 ControlNetAux 草图预处理器；勿静默改用 canny）

都无 → `NODE_MISSING`，message 含 ComfyUI-ControlNetAux + 模型中心 `controlnet_canny`（scribble 同目录说明）。

### 权重匹配

| type | `pick_*_model` 子串优先 |
|------|-------------------------|
| canny | `canny` |
| scribble | `scribble`，其次 `sketch` |
| （沿用）openpose | `openpose` |

`GET /models/controlnets?hint=canny|scribble` 已支持 hint 过滤；UI 随类型切换。

### 图拼装

复用 Apply/Loader/LoadImage 接线模式；预处理器 inputs 按类填默认（canny：典型 `low_threshold`/`high_threshold`/`resolution`；以 object_info 有则写、无则最小集）。  
优先抽公共：`apply_hint_control(graph, *, hint_type, preprocessor_class, ...)`，openpose 可保留薄包装以免大改 4a 行为。

### 与 LoRA / 姿势

LoRA 之后再 ControlNet（同 4a）。  
UI：类型下拉三选一（姿势/线稿/草图）；换类型时重置 `controlnet_name` 并重拉列表。

---

## 文件地图

| 文件 | 职责 |
|------|------|
| `code/orchestrator/app/comfy/control_graph.py` | canny/scribble normalize、resolve、apply；错误文案按 type |
| `code/orchestrator/app/routes/jobs.py` | 允许 canny/scribble；互斥仅契约层（单 type） |
| `code/orchestrator/app/queue/worker.py` | 按 type 分支探测/匹配/注入 |
| `code/ui/src/features/tune/ControlPanel.tsx` | 启用线稿/草图；hint 随 type |
| `code/ui/src/pages/StudioPage.tsx` | 提交任意已启用 type（非仅 openpose） |
| `code/ui/src/api/jobs.ts` | ControlParam.type 扩展 |
| `code/orchestrator/scripts/verify_tune_w4b.py` | 图断言 canny/scribble 路径；openpose 回归不破坏 |
| `all_docs/qa/cases/CASE-tune-w4b.md` | CASE |
| `all_docs/changes/…-W-Tune-4b-线稿.md` | 变更 |

**Mocks:** 方案2 规格轨（类型切换）  
**行为证据:** CASE-tune-w4b + `verify:tune:w4b`  
**视觉证据:** `all_docs/qa/evidence/tune/SCR-tune-w4b-canny.png`  
**verify:** `verify:tune:w4b`

---

## Task 1：control_graph + jobs/worker

**Files:** `control_graph.py` · jobs · worker · verify

- [x] **Step 1:** `normalize_control` 支持 canny/scribble（strength clamp 同 4a）。  
- [x] **Step 2:** `resolve_preprocessor(object_info, type=...)` 分表探测。  
- [x] **Step 3:** `pick_control_model(names, type, preferred)`（合并 openpose 匹配逻辑）。  
- [x] **Step 4:** `apply_canny_control` / `apply_scribble_control` 或统一 `apply_hint_control`。  
- [x] **Step 5:** jobs 允许三类型；非三者 → `CONTROL_UNSUPPORTED`；inpaint 仍拒。  
- [x] **Step 6:** worker 按 type 走探测/匹配；`MODEL_MISSING`/`NODE_MISSING` 文案含 canny/scribble。  
- [x] **Step 7:** `verify:tune:w4b`：假 object_info 拼装 canny；缺预处理器分支；可选 scribble 一类断言。

**验收：** canny 无 ref / 无模 / 无节点可测；图中出现对应 Preprocessor + ControlNet*。

---

## Task 2：ControlPanel + HIST

**Files:** ControlPanel · StudioPage · api

- [x] **Step 1:** 类型下拉启用「线稿 · Canny」「草图 · Scribble」（深度/IP 仍禁用）。  
- [x] **Step 2:** 切换 type → `fetchControlnets(hint)`；清空不匹配的 controlnet_name。  
- [x] **Step 3:** 生成 payload 带实际 `control.type`（非写死 openpose）。  
- [x] **Step 4:** HIST 回填 type/strength/name；缺 ref 提示重传。  
- [ ] **Step 5:** 截图 + CASE。

**验收:** 线稿路径 SC 级实机（有模时）；缺模拒绝。

---

## Task 3：文档与对账

- [x] CAP-CASE 增 CAP-TUNE-06b；changes；deferred；计划「代码已交」。  
- [x] 对账表行为|视觉双列；视觉未截则 PARTIAL。

---

## 风险

| 风险 | 缓解 |
|------|------|
| Aux 节点类名版本不一 | 多候选探测；verify 用假名表 |
| scribble 权重命名杂 | 子串 scribble→sketch；允许手选全列表 fallback（hint 空时列 controlnet 全量供选，默认仍 hint） |
| 与 openpose 回归 | verify_w4a 仍绿；w4b 不删 openpose 路径 |
| canny 阈值不当 | 用节点默认；本波次不做 UI 暴露阈值（可写 deferred） |

---

## 确认口令

- **`确认计划 W-Tune-4b`**  
- **`确认计划并开始 W-Tune-4b`**  
- 或修改（例如：P0 只要 canny、scribble 延后到 4b+）
