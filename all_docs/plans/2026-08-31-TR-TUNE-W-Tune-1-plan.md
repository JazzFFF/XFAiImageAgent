# TR-TUNE · W-Tune-1 实现计划（采样/画质旋钮）

> **状态：** **已确认计划** 2026-08-31 · 用户原话：`确认计划 W-Tune-1` · **实现中/代码已交**（`开始 W-Tune-1`）  
> **For agentic workers:** 确认计划后用 executing-plans / subagent-driven-development 按 Task 勾选执行。  
> **Pl-Exec：** 开始写代码前须用户确认「开始 W-Tune-1」。

**Goal:** 创作台规格轨可调 steps / CFG / sampler / scheduler / 宽高 / seed / denoise，并真实注入 Comfy；参数进 Job.params 且历史可回填。

**Architecture:** 扩展 `jobs` body + `workflows.prepare_*` 注入 KSampler/尺寸；UI 右侧「画质」折叠区 + 中文预设；与 HIST attempts 的 `tune` 回填对齐。不做 LoRA/ControlNet/模型中心（属后续波次）。

**Tech Stack:** FastAPI orch · 现有钉扎 workflow JSON · React Studio 规格轨  

**引用：** `all_docs/requirements/专题L3-TR-TUNE-常用微调与模型中心.md`（CAP-TUNE-01/02）  
**本波次 CAP：** CAP-TUNE-01 · CAP-TUNE-02  
**不做：** CAP-TUNE-03～07、完整节点编辑器、Z-Image 全套 ControlNet  

---

## 文件地图

| 文件 | 职责 |
|------|------|
| `code/orchestrator/app/comfy/workflows.py` | `prepare_*` 增加 cfg/sampler/scheduler/denoise/seed 注入 |
| `code/orchestrator/app/routes/jobs.py` | Txt2Img/Img2Img/Inpaint body 增加 `tune` 字段并写入 params |
| `code/orchestrator/app/queue/worker.py` | 读 params.tune 传给 prepare_* |
| `code/ui/src/pages/StudioPage.tsx` | 规格轨「画质」控件 + 预设 + 提交/HIST 回填 |
| `code/ui/src/features/tune/TunePanel.tsx` | （新建）画质表单组件，避免 Studio 继续膨胀 |
| `code/ui/src/api/jobs.ts` | 类型与 submit 载荷 |
| `code/orchestrator/scripts/verify_tune_w1.py` | 无 Comfy 也可测：prepare graph 注入断言 |
| `all_docs/qa/cases/CASE-tune-w1.md` | 行为 CASE |
| `all_docs/changes/YYYY-MM-DD-W-Tune-1画质旋钮.md` | 实现变更 |

**Mocks:** 沿用方案2 `01-studio` / `01d` 规格轨形态；本波次以控件可读+分区清晰为视觉 A（无新整页 mock 则对照现规格轨 tokens）  
**verify:** `npm run verify:w2:hist` 不破坏；新增 `verify:tune:w1`

---

## Task 1：后端 tune 契约 + graph 注入

**Files:** `workflows.py` · `jobs.py` · `worker.py` · `verify_tune_w1.py`

- [ ] **Step 1:** 定义 `tune` 字典约定（写入专题附录或代码注释）：

```text
tune: {
  steps?: int,          # 1–50
  cfg?: float,          # 1–20
  sampler_name?: str,   # euler | euler_ancestral | dpmpp_2m | ...
  scheduler?: str,      # normal | karras | ...
  width?: int, height?: int,
  seed?: int | null,    # null=随机
  denoise?: float       # img2img/inpaint 0–1
}
```

- [ ] **Step 2:** 扩展 `_prepare_common` / `prepare_txt2img_graph` / img2img / inpaint：当传入 cfg/sampler/scheduler 时写入 KSampler；宽高写 EmptyLatent；denoise 写 KSampler。
- [ ] **Step 3:** `Txt2ImgBody` 等增加 `tune: dict | None`；`params["tune"] = body.tune`；若 `tune.seed` 有值则覆盖随机 seed。
- [ ] **Step 4:** worker 从 `job["params"]["tune"]` 取字段调用 prepare（缺省保持今日行为）。
- [ ] **Step 5:** `verify_tune_w1.py`：load pin → prepare 带 cfg=5.5、steps=28 → 断言图中 KSampler 值；`npm` 脚本 `verify:tune:w1`。
- [ ] **Step 6:** 写 `all_docs/changes/…-W-Tune-1…` 草稿骨架（实现结束补全）。

**验收：** `verify:tune:w1` 绿；旧请求不传 tune 仍可生成（回归手工或 smoke）。

---

## Task 2：创作台 TunePanel + 提交

**Files:** `TunePanel.tsx` · `StudioPage.tsx` · `jobs.ts`

**Mocks:** `all_docs/design/visual/方案2/mocks/` 中 studio 规格轨  
**行为证据:** `all_docs/qa/cases/CASE-tune-w1.md`  
**视觉证据:** `all_docs/qa/evidence/tune/SCR-tune-w1-panel.png`（实现时截）  
**verify:** `verify:tune:w1` + 实机一发生成

- [ ] **Step 1:** 新建 `TunePanel`：预设「更快 / 更稳 / 更锐」；滑条/下拉绑定本地 state。
- [ ] **Step 2:** 空画布：可编辑宽高、steps、CFG、sampler、scheduler、seed；有主图：突出 denoise，尺寸可只读或禁用（与现 img2img 行为一致处写清）。
- [ ] **Step 3:** `submitTxt2Img` / img2img / inpaint 带上 `tune`；自由输入与向导共用同一 tune state。
- [ ] **Step 4:** HIST `onReuseAttempt`：若 `params.tune` 或顶层字段存在则回填 TunePanel（与 wizard 回填并列）。
- [ ] **Step 5:** 截图入 evidence；CASE 勾 SC-TUNE-01。

**验收：** UI 改 CFG 后 Job.params.tune.cfg 一致；历史点击回填。

---

## Task 3：文档与对账轻挂

**Files:** `CASE-tune-w1.md` · `CAP-CASE对账表.md`（增行，不擅自改冻结集文件除非用户批冻结） · changes 定稿

- [ ] **Step 1:** CASE 覆盖 SC-TUNE-01；注明 SC-TUNE-02+ 属后续波次。
- [ ] **Step 2:** 对账表追加 CAP-TUNE-01/02 行为|视觉列（视觉可先「待截图」再补）。
- [ ] **Step 3:** 变更记录定稿；会话日志追加。

**验收：** 文档与代码一致；用户可宣布 W-Tune-1 完成仅当 CASE+verify+（UI）截图齐。

---

## 风险

| 风险 | 缓解 |
|------|------|
| sampler 名与本机 Comfy 不一致 | 下拉用常见子集；未知值回退 workflow 默认 |
| Studio 文件过大 | 强制 TunePanel 拆分 |
| 与向导 suggested_steps 冲突 | 向导应用时可写入 tune.steps，用户仍可再改 |

---

## 确认口令

用户回复 **`确认计划 W-Tune-1`** 后本计划生效；再回复 **`开始 W-Tune-1`** 后才允许改业务代码。
