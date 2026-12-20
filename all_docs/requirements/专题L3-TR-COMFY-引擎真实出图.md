# 专题 L3：Comfy 引擎真实出图（TR-COMFY）

> 日期：2026-08-30 | 分期：**W1 必有** + Spike `S-COMFY-01`（环境探路）  
> 对标：ComfyUI API 工作流执行 / 队列  
> 关联：TR-CHAT（消费产物）· TR-QUEUE（调度）· TR-EXPORT（高清流）· TR-PRIV（本机连接）  
> **Wave1：** 交付；**阻塞批准：是**  
> **定位：** 经钉扎工作流调用本机 Comfy **真实生成并落盘**；**不是** UI 壳、不是库存假图、不是云出图 API。

---

## 1. 术语（四分钉死）

| 术语 | 含义 |
|------|------|
| **本能力** | 应用通过 Comfy HTTP/WS API 提交钉扎工作流，取得真实图像字节并写入项目目录 + 元数据 |
| **易混 A · 假完成出图** | UI 显示成功但文件为内置样张/上次缓存冒充 — **禁止** |
| **易混 B · 云出图主路径** | Midjourney 等公网 API 作为发布门禁主路径 — **不做**（对照评测除外） |
| **易混 C · 仅打开 Comfy 网页** | 用户自己在浏览器点 Comfy — 非本产品能力验收 |

> 四分：本能力 ≠ A ≠ B ≠ C。

---

## 2. L2 能力（本专题）

| ID | L2 | 分期 |
|----|-----|------|
| CAP-COMFY-01 | Comfy 服务发现/连接配置 | **W1 必有** |
| CAP-COMFY-02 | 工作流模板注册与版本钉扎 | **W1 必有** |
| CAP-COMFY-03 | 文生图执行（真实 API） | **W1 必有** |
| CAP-COMFY-04 | 图生图执行 | **W1 必有** |
| CAP-COMFY-05 | Inpaint 执行 | **W1 必有** |
| CAP-COMFY-06 | 任务状态/进度上报 | **W1 必有**（与 TR-QUEUE 分工：本专题产出进度事件） |
| CAP-COMFY-07 | 取消进行中任务 | **W1 必有** |
| CAP-COMFY-08 | 失败分类与可读错误 | **W1 必有** |
| CAP-COMFY-09 | 种子/参数回放 | **W1 必有** |
| CAP-COMFY-10 | 自定义节点/模型环境校验 | **W1 必有** |
| CAP-COMFY-11 | 多 GPU / 远程机房 Comfy | **W3+ 可后** |

---

## 3. 范围裁决与 Spike

| 做（W1） | 不做（本期） |
|----------|----------------|
| localhost（或用户配置的本机/内网 URL）Comfy API | 公网云出图主路径 |
| 至少 1 条文生、1 条图生、1 条 inpaint **钉扎**工作流 | 任意用户拖拽节点编辑器内嵌（可后） |
| 测通、缺节点/缺模型可读报错 | 自动从网上下载模型（可后；默认可后） |
| 任务结果落盘 + DB 元数据 | 假进度条跑满无文件 |

### Spike `S-COMFY-01`（环境探路 · 实现前）

| 项 | 验收 |
|----|------|
| S1 | 目标 GPU 上选定基座工作流可手动跑通 1 张文生图 |
| S2 | 应用能用同一 API 提交并取回图片 |
| S3 | 记录最低显存/模型名单写入运维说明草案 |
| S4 | NO-GO → `COMFY_BASELINE_DISABLED`；**阻塞**该基座进 W1 门禁，须换档或改分期；**不**用软实现顶替 |

---

## 4. 总开关与入口

| REQ | 验收 |
|-----|------|
| REQ-COMFY-SET | 设置页可配置 `base_url`；默认 `http://127.0.0.1:8188`（可改） |
| REQ-COMFY-TEST | 「测通」调用健康/系统接口或轻量 prompt；成功/失败均有中文结果 |
| REQ-COMFY-GATE | 未测通成功时，生成主按钮禁用或点击仅引导设置（与 UI 一致） |

---

## 5. 数据模型

| REQ | 验收 |
|-----|------|
| REQ-COMFY-JOB | Job 含：id、类型(txt2img/img2img/inpaint)、状态、workflow_ref、seed、prompt、起止时间、error_code |
| REQ-COMFY-ASSET | 成功产出 Asset：文件相对路径、宽高、sha256（或等价）、来源 job_id |

```text
Job { id, type, status, workflow_id, workflow_hash, seed, params_json, comfy_prompt_id?, error? }
Asset { id, job_id, path, w, h, created_at }
WorkflowPin { id, name, path_or_json_ref, hash, kind }
```

---

## 6. 交互 / 执行

| REQ | 验收 |
|-----|------|
| REQ-COMFY-RUN-T2I | 文生：提交钉扎流 → Comfy 执行 → 图像写入 `assets/` → Job=success |
| REQ-COMFY-RUN-I2I | 图生：输入主资产路径存在；否则失败可读 |
| REQ-COMFY-RUN-INP | Inpaint：蒙版文件或等价输入齐全；缺则失败不静默转全局 |
| REQ-COMFY-PROG | 执行中向上游发进度事件（queue/running/percent-or-step） |
| REQ-COMFY-CANCEL | 取消：尽量调用 Comfy interrupt；Job=cancelled；不得把取消结果标 success |
| REQ-COMFY-RETRY | 「同种子重试」复制 params + seed 新 Job |

---

## 7. 导入导出

| REQ | 验收 |
|-----|------|
| REQ-COMFY-PIN-IMPORT | 可将官方/项目提供的 workflow JSON 登记为钉扎模板（只读版本） |
| REQ-COMFY-ENV-EXPORT | 可导出当前钉扎列表 + 测通状态（供 TR-PRIV 环境清单复用） |

---

## 8. 与其它能力边界

| REQ | 验收 |
|-----|------|
| REQ-COMFY-≠CHAT | 不负责对话意图解析（TR-CHAT） |
| REQ-COMFY-≠QUEUE | 全局「仅 1 执行 + 预排队 UI」策略权威在 TR-QUEUE；本专题提供可取消的执行单元 |
| REQ-COMFY-≠EXPORT | 4K/印刷超分工作流可由本引擎执行，但导出产品规则在 TR-EXPORT |
| REQ-COMFY-≠CLOUD | 默认连接目标不得指向公网出图 SaaS 作为 PRODUCT 完成定义 |

---

## 9. Agent / 编排

| REQ | 验收 |
|-----|------|
| REQ-COMFY-ORCH | Python（或等价）编排进程持有 Comfy 客户端；Tauri UI 不直连伪造结果 |
| REQ-COMFY-TIMEOUT | 可配置超时；超时 Job=failed 可读 |

---

## 技术实现标准（00-v）

- **真实现（PRODUCT）：** 用户从应用发起 → 编排层调 Comfy API → 磁盘出现新图像文件 → UI 显示该文件预览。
- **禁止：** stub 返回；软实现（写死成功）；Demo 档样张；假进度；仅 UI 壳；前端假同步；无 Comfy 时冒充 PASS。
- **分档：** Spike 探路 ≠ PRODUCT 交付；门禁切片必须 PRODUCT。
- **模块：** UI 设置/触发 · 编排 API · Comfy 引擎 · SQLite+文件系统。
- **契约：** 入：workflow_kind + params +（可选）image/mask 路径；出：Job 终态 + Asset 路径事件。

---

## 验收标准

### A. SC + 证据类型

| SC-ID | 场景 | 期望 | 证据 |
|-------|------|------|------|
| SC-CFY-01 | 测通成功 | 设置显示成功 | UI + 日志 |
| SC-CFY-02 | Comfy 关闭时生成 | 失败可读，无假图 | UI 错误 + Job.failed + 无新成功 Asset |
| SC-CFY-03 | 文生成功 | 新文件存在且预览一致 | 文件系统 + DB + UI |
| SC-CFY-04 | 图生成功 | 基于主图新版本 | 同上 |
| SC-CFY-05 | Inpaint 无蒙版 | 拒绝或失败提示 | UI + Job |
| SC-CFY-06 | 取消 | 非 success；主资产不更新为取消产物 | Job 状态 + UI |
| SC-CFY-07 | 缺节点 | 生成前或失败时列出缺失 | UI/日志 |
| SC-CFY-08 | 同种子重试 | 参数一致可核对 | DB params_json |

### B. 业务逻辑

- 状态：`queued → running → success|failed|cancelled`
- 成功才写「可设为主图」资产；失败/取消不替换主资产
- 工作流 hash 变更须显式迁移/提示，禁止静默改钉扎

### C. 跨专题

| 上游 | 产出 | 本专题 | 下游 | 要点 |
|------|------|--------|------|------|
| TR-CHAT | 结构化生成请求 | 执行 Comfy | TR-CHAT | 回写 Asset |
| TR-QUEUE | 调度许可 | 执行单元 | TR-QUEUE | 进度/结束事件 |
| TR-EXPORT | 导出 Job 类型 | 可跑超分流 | TR-EXPORT | 文件交导出规则 |
| TR-PRIV | 不出网策略 | URL 默认本机 | — | 不强制公网 |

### D. E2E 链

`UI：点生成 → 编排：POST Comfy prompt → Comfy：出图 → 磁盘：写 png/webp → DB：Asset → UI：预览更新`

### E. 零人工 / 自动化对锁（WHAT）

| 自动用例草案 ID | 覆盖 SC | 禁令 |
|-----------------|---------|------|
| auto.comfy.test_connection | SC-CFY-01 | 禁止仅断言按钮可点 |
| auto.comfy.txt2img_file_exists | SC-CFY-03 | 禁止无文件哈希/存在性断言 |
| auto.comfy.fail_when_down | SC-CFY-02 | 禁止用 mock 成功冒充 |
| auto.comfy.cancel_not_success | SC-CFY-06 | 禁止只测 UI 文案 |

> HOW 在设计 D-Test 锁定；建议 B2.5=是时 → S3-Auto。

---

## 挂接六件套（摘要）

| 件 | 路径/说明 |
|----|-----------|
| Catalog | `catalog-能力全集.md` CAP-COMFY-* |
| 主需求 | `2026-08-30-XFAiImageAgent-需求-Wave1.md` §4.2 |
| 本 L3 | 本文件 |
| UI Inventory | SCR-05 设置；SCR-01/02 触发与进度 |
| CASE（后） | qa/cases 对 SC-CFY-* |
| Changes | 本回合 changes |
