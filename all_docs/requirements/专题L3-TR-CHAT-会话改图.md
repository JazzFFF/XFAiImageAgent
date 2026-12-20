# 专题 L3：会话资产与对话改图（TR-CHAT）

> 日期：2026-08-30 | 分期：**W1 必有**（CAP-CHAT-08 锁定项 → **W2 可后**）  
> 对标：对话式出图 / 版本迭代  
> 关联：TR-COMFY（执行）· TR-QUEUE（调度）· TR-EXPORT（导出当前主资产）  
> **Wave1：** 交付；**阻塞批准：是**  
> **定位：** 维护会话与主资产版本树，把用户话术变成对 Comfy 的结构化改图请求；**不是** Comfy 本身，**不是**导出规则。

---

## 1. 术语（四分）

| 术语 | 含义 |
|------|------|
| **本能力** | 会话消息、主资产绑定、版本回退、全局/局部改图意图 → 结构化 Job 请求 |
| **易混 A · 引擎出图** | TR-COMFY 执行与落盘 |
| **易混 B · 队列策略** | TR-QUEUE 单执行/托盘 |
| **易混 C · 无状态每次新会话** | 每句独立出图、无版本树 — **非本能力完成定义** |

---

## 2. L2 能力

| ID | L2 | 分期 |
|----|-----|------|
| CAP-CHAT-01 | 一句话提交生成 | **W1 必有** |
| CAP-CHAT-02 | 提示扩写可关 | **W1 必有** |
| CAP-CHAT-03 | 会话线程历史 | **W1 必有** |
| CAP-CHAT-04 | 主资产绑定 | **W1 必有** |
| CAP-CHAT-05 | 全局重绘指令 | **W1 必有** |
| CAP-CHAT-06 | 局部重绘（蒙版） | **W1 必有** |
| CAP-CHAT-07 | 版本树回退 | **W1 必有** |
| CAP-CHAT-08 | 锁定项声明 | **W2 可后** |
| CAP-CHAT-09 | 多项目切换 | **W1 必有** |

---

## 3. 范围与 Spike

| 做 | 不做（本期） |
|----|----------------|
| 文本指令 → txt2img / img2img / inpaint 请求 | 完整自然语言 Agent 任意工具调用（可后） |
| 版本树、设为主图 | 多人实时共编会话 |
| 无 LLM 时关闭扩写仍可出图 | 扩写失败阻断出图 |

### Spike

**无 Spike**（依赖 TR-COMFY 的 S-COMFY-01 作为上游环境）。

---

## 4. 总开关与入口

| REQ | 验收 |
|-----|------|
| REQ-CHAT-NEW | 可新建会话/项目；默认进入空会话引导 |
| REQ-CHAT-SEND | 非空提示可发送；空提示拒绝 |
| REQ-CHAT-EXPAND | 扩写开关；无 LLM 时开关关且可原样生成 |

---

## 5. 数据模型

```text
Project { id, root_path }
Session { id, project_id }
Message { id, session_id, role, text, created_at, job_id? }
AssetVersion { id, session_id, asset_id, parent_id?, job_id, path }
SessionState { session_id, current_asset_id? }
```

| REQ | 验收 |
|-----|------|
| REQ-CHAT-DM | 消息与版本持久化；切换项目不串数据 |

---

## 6. 交互

| REQ | 验收 |
|-----|------|
| REQ-CHAT-T2I | 无主图时「生成」→ txt2img 请求；成功后 current_asset 更新 |
| REQ-CHAT-GEDIT | 有主图时全局改图话术 → img2img（或等价）请求；新版本入树 |
| REQ-CHAT-LEDIT | 局部：必须有蒙版；否则提示，不静默转全局 |
| REQ-CHAT-REVERT | 选历史成功版本设为 current；可继续改 |
| REQ-CHAT-FAIL | Job 失败：消息显示失败；current 不变 |

---

## 7. 导入导出

| REQ | 验收 |
|-----|------|
| REQ-CHAT-SNAP | 可查看某版本当时 prompt/种子（只读，来自 Job 快照） |

---

## 8. 边界

| REQ | 验收 |
|-----|------|
| ≠ COMFY | 不直连伪造图像；只发结构化请求 |
| ≠ QUEUE | 不定义全局并行度 |
| ≠ EXPORT | 导出对话框不在本专题 |

---

## 技术实现标准（00-v）

- **PRODUCT：** 对话/按钮 → 持久化 Message + 真实 Job（经 COMFY）→ 版本树与预览一致。
- **禁止：** 无 Job 的「假回复已改图」；随机换图无版本记录；跨项目串资产。
- **模块：** UI 对话/画布 · 会话服务 · DB ·（调用）编排/Comfy。
- **契约：** 出 `GenerateRequest{kind, prompt, asset?, mask?, seed?}` → COMFY/QUEUE；入 `JobFinished` 更新树。

---

## 验收标准

### A. SC

| SC-ID | 场景 | 期望 | 证据 |
|-------|------|------|------|
| SC-CH-01 | 首句出图成功 | 有 Message+Asset+current | DB+UI+文件 |
| SC-CH-02 | 全局改图 | 新版本；可回退旧版 | 版本数+路径 |
| SC-CH-03 | 局部无蒙版 | 不发起成功 inpaint | UI 提示+无成功 Job |
| SC-CH-04 | 失败 | current 不变 | DB |
| SC-CH-05 | 切项目 | 数据隔离 | DB |
| SC-CH-06 | 关扩写/无 LLM | 仍可原样生成 | UI+Job prompt |

### B. 逻辑

- current 仅指向 success Asset  
- 回退不删除历史，只改指针  

### C. 跨专题

| 上游 | 本专题 | 下游 |
|------|--------|------|
| 用户 UI | 结构化请求 | TR-QUEUE → TR-COMFY |
| COMFY 成功事件 | 写版本/current | EXPORT 读 current |

### D. E2E

`UI：发送改图 → CHAT：写 Message+Request → QUEUE/COMFY → 文件+Job → CHAT：版本+预览`

### E. 零人工 WHAT

| auto ID | SC | 禁令 |
|---------|-----|------|
| auto.chat.first_gen_version | SC-CH-01 | 禁止只断言输入框存在 |
| auto.chat.global_edit_new_version | SC-CH-02 | 禁止无版本数/路径断言 |
| auto.chat.mask_required | SC-CH-03 | 禁止无提示即可 PASS |
| auto.chat.project_isolation | SC-CH-05 | 禁止单项目冒充 |

---

## 挂接

Catalog CAP-CHAT-* · 主需求 §4.1 · UI SCR-01/03 · 本文件 · CASE 后补 · changes
