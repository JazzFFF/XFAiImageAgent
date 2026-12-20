# XFAiImageAgent · 技术设计

> 状态：**已批准技术设计** 2026-08-30  
> 日期：2026-08-30 | D-Tech-Depth=**B**  
> 门禁答卷：`设计门禁答卷.md`  
> 需求权威：已批准 Wave1 + 五专题 L3  
> 用户原话：`批准技术设计`

---

## 1. 目标与边界

将已批准需求落地为：**本机多进程**私有出图工作台——Tauri UI + Python 编排 + ComfyUI；Wave1 真实出图/改图/4K/印刷最小包；S3-Auto 对锁专题 SC。

**不做（设计期）：** 公网云出图主路径；多用户；完整印前 PDF-X（W1.5）；实现期业务代码（本文仅设计）。

---

## 2. 技术栈与运行时（D-Stack / D-Proc）

### 2.1 栈（已确认）

| 层 | 选型 |
|----|------|
| 桌面壳 | Tauri 2 |
| UI | React + TypeScript + Vite |
| 编排 | Python 3.11+（FastAPI 或等价 ASGI） |
| 引擎 | ComfyUI（用户自备，HTTP/WS API） |
| DB | SQLite（WAL） |
| 大文件 | 项目目录外置 |

### 2.2 进程拓扑（D-Proc=B · 已确认）

```text
┌─────────────────┐   HTTP :3101(dev)    ┌──────────────────┐
│ Tauri WebView   │◄────────────────────►│ 仅开发：Vite      │
│ React UI        │   invoke / fetch      └──────────────────┘
└────────┬────────┘
         │ HTTP JSON :8101
         ▼
┌─────────────────┐   HTTP/WS :8188      ┌──────────────────┐
│ orchestrator.py │◄────────────────────►│ ComfyUI 进程      │
│ 队列/DB/文件IO   │                      │ （外部）           │
└─────────────────┘                      └──────────────────┘
```

| 进程 | 职责 | 常驻 |
|------|------|------|
| UI (Tauri) | 展示、托盘、打开目录、调编排 API | 是 |
| orchestrator | Job 队列、SQLite、调 Comfy、落盘、日志 | 是（随应用启停） |
| ComfyUI | 推理 | 用户启；应用测通 |

**启动顺序：** Comfy（可后）→ orchestrator → UI。UI 可在 Comfy 未启时打开，生成入口禁用。

---

## 3. 运行与交付（R-Env）

| 项 | 确认 |
|----|------|
| 脚本 | `scripts/dev.bat`（启 orchestrator + tauri/vite）；可选 `dev.ps1` |
| 端口 | 见 `all_docs/ports.md`：3101 / 8101；Comfy 8188 |
| 开发 | **源码运行**为主 |

### 3.1 便携包设计（R3 用户要求 · 必写）

Wave1 **须可设计并实现便携目录布局**（安装包可后置，但便携为交付形态之一）。

```text
XFAiImageAgent-portable/
  App/                    # UI 可执行 + WebView 资源
  orchestrator/           # Python 嵌入或 venv 运行时 + 代码
  data/                   # 默认库根（可改）
    app.db
    logs/
    projects/
  workflows/              # 钉扎工作流只读副本
  README-私有化.txt
  启动.bat                # 启 orchestrator → 启 App（不强制启 Comfy）
  健康检查.bat
```

**约束：**

- 不写死 `C:\`；默认 `data/` 相对便携根。
- Comfy **不强制打进便携包**（体积/授权）；README 写明自备与 URL 配置。
- 便携包 **不出网** 生成；首次引导测通 localhost。
- 路径含中文/空格：启动脚本用引号；测试 CASE 覆盖。

安装包（NSIS 等）可与便携共用同一 `data` 约定，实现波次可后于便携。

---

## 4. 架构模块

| 模块 | 职责 |
|------|------|
| `ui` | 创作台、队列、导出、设置、引导、托盘 |
| `orch.api` | HTTP 契约唯一入口 |
| `orch.queue` | 单执行 + 预排队（TR-QUEUE） |
| `orch.comfy` | 客户端、钉扎工作流、进度/取消 |
| `orch.chat` | 会话/版本/主资产（TR-CHAT） |
| `orch.export` | 4K/印刷 Job（TR-EXPORT） |
| `orch.db` | SQLite 访问 |
| `orch.fs` | 项目目录布局 |
| `orch.priv` | 健康检查、环境清单、日志（TR-PRIV） |

---

## 5. 数据与存储（D-DB）

### 5.1 库表轮廓（Depth B）

| 表 | 关键字段 |
|----|----------|
| projects | id, name, root_path, created_at |
| sessions | id, project_id, created_at |
| messages | id, session_id, role, text, job_id?, created_at |
| jobs | id, type, status, workflow_id, workflow_hash, seed, params_json, progress_json, error_code, created_at, finished_at |
| assets | id, job_id, session_id, path, w, h, sha256, created_at |
| session_state | session_id, current_asset_id |
| workflow_pins | id, name, kind, path, hash |
| export_records | id, asset_id, kind, path, spec_json, created_at |
| settings | key, value_json |

**Migration：** 启动时版本表 `schema_version`；单调增量 SQL。

### 5.2 Perf / Sec（已确认包）

- WAL；写经单队列；列表分页（默认 50）
- 仅参数化查询；禁止拼 SQL / 动态 ORDER BY 白名单列
- 库文件位于用户 data 目录；错误不回显 SQL
- 备份说明：停写后复制 `app.db` + `projects/`

### 5.3 目录约定

```text
{library_root}/{project_id}/
  assets/raw/       # 生成原图
  assets/exports/   # 4K/印刷
  masks/
  meta/             # 可选 JSON 快照
```

---

## 6. 异步解耦（D-Async）

| 操作 | 同步/异步 | 说明 |
|------|-----------|------|
| 设置读写 | 同步短 | |
| 测通 Comfy | 异步 | 超时 |
| 文生/图生/inpaint/导出 | 异步 Job | 单 running |
| 健康检查 | 异步 | |
| UI 输入 | 同步 | 不阻塞 |

**2b 选型：** 生产者=UI API；消费者=queue worker；缓冲=DB pending 表；背压=拒绝第二 running、只入队。

**可靠性：** 进程崩溃后 pending 可恢复；running 标 failed/interrupted 可配置。

---

## 7. 循环（D-Loop）

| 允许 | 禁止 |
|------|------|
| WS 事件优先；必要时进度 poll ≤2s 退避 | `while True` 空转 |
| 日志轮转按日检查 | UI 热路径紧循环 |

---

## 8. 并发（D-Concur）

| 线程/进程 | 规则 |
|-----------|------|
| UI | 主线程；网络 await |
| orch worker | 单 worker 跑 Comfy Job |
| DB | 单写连接或写锁 |

共享状态：`jobs.status` 仅 orch 写；UI 只读刷新。

---

## 9. 通信（D-Comm）

| 边 | 协议 | 失败 |
|----|------|------|
| UI→orch | HTTP JSON :8101 | 重试幂等 GET；POST 用 client_request_id |
| orch→Comfy | HTTP + WS | 超时、interrupt、映射错误码 |
| UI 托盘 | Tauri 事件 | |

取消：UI cancel → orch → Comfy interrupt → job=cancelled。

---

## 10. 数据交互契约（D-API）

**唯一入口：** `http://127.0.0.1:8101/api/v1/...`  
Tauri `invoke` 仅封装 fetch/开目录/托盘，不复制业务。

### 10.1 错误信封

```json
{ "ok": false, "error": { "code": "COMFY_DOWN", "message": "中文可读", "job_id": "..." } }
```

### 10.2 接口表（字段级要点）

| Method | Path | 请求要点 | 响应要点 |
|--------|------|----------|----------|
| GET | /health | — | comfy_ok, disk_ok, gpu? |
| POST | /settings/comfy/test | `{base_url}` | `{ok, detail}` |
| GET/PUT | /settings | 部分更新 | settings |
| POST | /projects | `{name}` | project |
| GET | /projects | page,page_size | list |
| POST | /sessions | `{project_id}` | session |
| GET | /sessions/{id}/messages | | list |
| POST | /jobs/txt2img | `{session_id,prompt,seed?,client_request_id}` | `{job_id}` |
| POST | /jobs/img2img | `{session_id,asset_id,prompt,...}` | job_id |
| POST | /jobs/inpaint | `{session_id,asset_id,mask_path,prompt}` | job_id |
| POST | /jobs/export | `{asset_id,kind:4k\|print,print_spec?}` | job_id |
| GET | /jobs/{id} | | status,progress,error |
| POST | /jobs/{id}/cancel | | ok |
| POST | /assets/{id}/set-current | `{session_id}` | ok |
| GET | /sessions/{id}/versions | | assets |
| GET | /exports | project_id | list |
| POST | /priv/env-export | | `{path}` |

**写路径幂等：** 同 `client_request_id` 24h 内返回同一 job_id。

**校验：** prompt 非空；inpaint 缺 mask → `MASK_REQUIRED`；无 current → `NO_ASSET`。

---

## 11. 前端 UI 技术要点（D-UI）

- 路由：创作 / 设置 /（可选）项目库
- 状态：会话 current、job 订阅（poll 1–2s 或 WS 桥）
- 列表：版本/导出/项目 — B-List 全能力（排序列宽显隐分页搜索 # CRUD 批删按实体需要裁剪：**版本列表偏选主图，导出历史偏打开路径**）
- C-IA：菜单 + 侧栏分区，禁止按钮墙
- 不在 UI 算印刷像素公式以外的推理

---

## 12. 可观测（D-Log）

- 文件：`data/logs/orch-YYYYMMDD.log`；级别开发 debug / 发布 info
- 字段：time, level, job_id, code, msg
- 诊断包：日志尾 + env-export + settings（脱敏 URL）
- Prompt 默认截断 200 字进日志；可设置关闭全文

---

## 13. 安全

- 单用户；无账号
- 默认 loopback；不捆绑云生图 SDK
- capabilities：文件系统仅库根与用户选定目录
- secure-dev：密钥若有本地 LLM 则 OS 保密存储（W1 可选）

---

## 14. 性能

- 长任务：进度 + 取消；单执行
- 启动：orchestrator 健康后 UI 可交互；不阻塞等 Comfy
- 印刷/4K：独立 Job，确认后触发

---

## 15. 测试策略（D-Test · 已确认）

| 项 | 值 |
|----|-----|
| 出门 | **S3-Auto** |
| WHAT | 冻结 CAP + 专题 SC 全量 |
| HOW | API/契约自动 + UI sim；托盘/退出补手验 |
| 时机 | 功能点同回合；里程碑切片；发布全回归 |
| 对锁 | TR-COMFY/CHAT/EXPORT/QUEUE/PRIV 的 00-v |

计划阶段出 Pl-Test 任务表；实现按 plan 步骤。

---

## 16. 已知坑规避（problem-fix 摘要）

| 坑 | 规避 |
|----|------|
| 假进度/样张图 | PRODUCT 门禁；CASE 断言文件哈希 |
| Comfy 自定义节点漂移 | workflow hash 钉扎 + env-export |
| 关窗杀任务 | R6 托盘；退出确认 |
| 端口冲突 | registry 3101/8101；8188 提示 |
| 便携路径空格 | bat 引号；CASE |
| Ant 默认皮 | 视觉引擎 E + U4 重定制 |

---

## 17. 视觉设计挂钩（已批准）

| 项 | 值 |
|----|-----|
| 采用方案 | **方案2 日光制版台** |
| 引擎 | E：T1 结构变体 → StyleSeed ≥80 |
| 模板气质 | 浅色制版台（非内置 T1 暗壳照搬） |
| V-Scope | V2 |
| V-Depth | C |
| 权威路径 | `all_docs/design/visual/方案2/` |
| 批准 | **已批准视觉设计** 2026-08-30（`视觉设计批准.md`） |

方案1 仅归档对比，实现不得默认采用。

---

## 18. 方案对比（取舍）

| 方案 | 利 | 弊 | 结论 |
|------|----|----|------|
| Comfy 内嵌同进程 | 部署简 | 稳性/GIL/崩溃拖死 UI | **不采用** |
| 仅 Tauri 调 Comfy、无 orch | 少一层 | 队列/DB/幂难 | **不采用** |
| UI+orch+Comfy | 清晰、可测 | 三进程运维 | **采用（已确认）** |

---

## 19. 批准

- [x] 用户 `批准技术设计` — **2026-08-30**
- [x] 用户 `批准视觉设计` — **2026-08-30**（采用方案2）
- **技术 + 视觉均已批 → 可进入 planning**
