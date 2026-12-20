# 专题 L3：W2 提示词向导（TR-CHAT-W2）

> 日期：2026-08-31 | 分期：**W2 必有**（用户点名 D · 向导式表单）  
> 对标：CAP-CHAT-01 增强 · 降低提示词门槛  
> 关联：`专题L3-TR-CHAT-会话改图.md` · CAP-CHAT-02 扩写  
> **阻塞批准：否**（Wave1 已批准；W2 加深）

---

## 1. 四分术语

| 术语 | 含义 |
|------|------|
| **本能力** | 结构化中文表单 → 后端合成 Comfy 可用 prompt + negative |
| **易混 A · LLM 扩写** | CAP-CHAT-02 可选 LLM；向导 **不依赖 LLM** |
| **易混 B · 自由输入** | 保留 textarea；向导为并列模式 |
| **易混 C · Agent 工具链** | 非任意 NL→工具；仅 prompt 合成 |

---

## 2. L2

| ID | L2 | 分期 |
|----|-----|------|
| CAP-CHAT-W2-01 | 五步向导（画什么→预览） | **W2 必有** |
| CAP-CHAT-W2-02 | 后端规则合成 prompt | **W2 必有** |
| CAP-CHAT-W2-03 | 创作台 自由/向导切换 | **W2 必有** |

---

## 3. 范围

| 做 | 不做 |
|----|------|
| 主体/风格/构图/光线/色彩/用途/补充 | 多语言自动翻译 API |
| 预览后填入或填入并生成 | 向导内直接改 Comfy 节点 |
| negative 按用途模板 | 完整 LLM 对话 Agent |

---

## 技术实现标准

- **PRODUCT：** `POST /chat/prompt-wizard/compose` 返回 `prompt`/`negative`/`user_summary`
- **禁止：** 空主体合成；假预览（前端拼接与后端不一致）
- **契约：** 入 structured fields；出与 Job txt2img 同格式 prompt

---

## 验收 SC

| SC-ID | 场景 | 期望 |
|-------|------|------|
| SC-W2-01 | 仅填「红苹果」 | prompt 含 subject + 默认增强词 |
| SC-W2-02 | 选产品图用途 | negative 含 product 模板 |
| SC-W2-03 | UI 向导切换 | 可预览、填入、生成 |

## B2（2026-08-31 · 用户选 D）

| 题 | 决策 |
|----|------|
| 默认模式 | **both**（自由 + 向导可切换） |
| 合成引擎 | **规则映射**（无 LLM 硬依赖） |
| 语言 | 表单中文 · prompt 英文 |

---

## 挂接

Catalog CHAT · SCR-01 创作台 · 本文件
