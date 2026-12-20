# TR-TUNE · W-Tune-4c 实现计划（结构控制 · 深度 Depth）

> **状态：** **代码已交** 2026-08-31 · 用户原话：`确认计划并开始 W-Tune-4c`  
> **For agentic workers:** 已授权并完成实现。  
> **Pl-Exec：** E2 已满足。  
> **verify：** `verify:tune:w4c`（回归 w4a/w4b）  
> **视觉：** `SCR-tune-w4c-depth.png` 待实机

**Goal:** 结构控制增加 **深度（depth）**：上传参考图 → 选已装 depth 类 ControlNet → 设强度；真注入 SD1.5 文生/改图；与姿势/线稿/草图**互斥**；缺模/缺预处理器拒绝并中文指引（CAP-TUNE-06c + CAP-TUNE-07）；HIST 可回填。

**Architecture:**  
在已落地的 `control_graph` / `ControlPanel` / worker 分支上，把 `depth` 并入 `SUPPORTED_CONTROL_TYPES` 与预处理器/权重表；UI 下拉启用「深度」；`verify:tune:w4c`。**不做**新上传通道或新 Apply 接线（复用 4a/4b）。

**Tech Stack:** 现有 `apply_hint_control` · `refs/` · `GET /models/controlnets?hint=depth` · inventory `controlnet_depth`

**引用：** 专题 TR-TUNE · `W-Tune-4b` 已交代码  
**本波次 CAP：** CAP-TUNE-06c · CAP-TUNE-07（深度路径）  
**不做：** IP-Adapter（4d）、多 ControlNet、MiDaS/Zoe 选型 UI、inpaint 结构控制、Z-Image

---

## 范围钉死

| 做 | 不做 |
|----|------|
| `type: "depth"` + 参考图 + strength（0–2，默认 1.0） | 与其它结构类型同时开 |
| 权重匹配 filename 含 `depth`（次选 `midas`/`zoe` 仅当无 depth 子串时可选，**P0 默认只 depth**） | 静默无控成功 |
| txt2img + img2img；inpaint 仍拒 | 4d；暴露预处理器型号高级选项 |

### 契约

```text
control.type ∈ openpose | canny | scribble | depth
```

### 预处理器探测（object_info · depth）

顺序：

1. `MiDaS-DepthMapPreprocessor`  
2. `DepthAnythingPreprocessor` / `DepthAnythingV2Preprocessor`（若存在）  
3. `Zoe-DepthMapPreprocessor` / `ZoeDepthPreprocessor`  
4. `LeReS-DepthMapPreprocessor`（可选末位）  

都无 → `NODE_MISSING`（文案：需 ControlNetAux 深度预处理器 + 模型中心 depth 权重）。  
**禁止**缺深度预处理器时改用 canny/openpose。

### 权重匹配

| type | 子串 |
|------|------|
| depth | `depth`（P0）；手选仍可用全列表中用户点的项 |

### 图拼装

`apply_hint_control`；深度预处理器默认 `resolution: 512`（有则写）；不在本波次暴露 near/far 滑条。

---

## 文件地图

| 文件 | 职责 |
|------|------|
| `control_graph.py` | `depth` 入 SUPPORTED / PREPROCESSOR_BY_TYPE / MODEL_HINTS / 文案 |
| `jobs.py` | 随 SUPPORTED 自动允许（若写死集合则更新） |
| `worker.py` | 已按 type 分支；确认 depth 走通 |
| `ControlPanel.tsx` | 启用「深度」选项；hint=`depth` |
| `verify_tune_w4c.py` | 拼装断言 + 缺节点消息含「深度」 |
| `CASE-tune-w4c.md` · changes · 对账 | 文档 |

**行为证据:** CASE + `verify:tune:w4c`（回归 w4a/w4b）  
**视觉证据:** `all_docs/qa/evidence/tune/SCR-tune-w4c-depth.png`  
**verify:** `verify:tune:w4c`

---

## Task 1：control_graph + verify

- [x] **Step 1:** `SUPPORTED` + 预处理器表 + `pick` hints + `control_type_label`/`control_missing_message`。  
- [x] **Step 2:** `_prep_inputs` 为 MiDaS/DepthAnything/Zoe 填最小默认。  
- [x] **Step 3:** `verify:tune:w4c`；确认 `verify:tune:w4a`/`w4b` 仍绿。

**验收：** depth 图含 Depth*Preprocessor + ControlNet*；无预处理器探测返回 None。

---

## Task 2：UI + HIST

- [x] **Step 1:** ControlPanel 启用 depth；禁用项仅剩 IP（4d）。  
- [x] **Step 2:** `controlFromUnknown` 识别 `depth`。  
- [ ] **Step 3:** CASE + 截图（实机）。

---

## Task 3：文档

- [x] 对账 CAP-TUNE-06c；changes；deferred；计划「代码已交」。

---

## 风险

| 风险 | 缓解 |
|------|------|
| Aux 深度类名版本多 | 多候选；verify 用假表 |
| depth 与 depth_zoe 权重混名 | P0 子串 `depth`；允许手选 |
| 回归破坏 4a/4b | 三 verify 同跑 |

---

## 确认口令

- **`确认计划 W-Tune-4c`**  
- **`确认计划并开始 W-Tune-4c`**  
- 或修改（例如：P0 只要 MiDaS、不要 Zoe 候选）
