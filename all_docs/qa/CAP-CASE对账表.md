<!-- cap-reconcile:v1 -->
# CAP ↔ CASE 对账表

> 项目：XFAiImageAgent | 须 ⊇ `本期必有CAP冻结.md`  
> 状态随实现/验证更新；需求未批准前为收口对齐骨架。

| CAP-ID | 分期 | 专题验收摘录（可测） | CASE | 行为证据 | 视觉证据 | 状态 | 备注 |
|--------|------|----------------------|------|----------|----------|------|------|
| CAP-COMFY-01 | 本期必有 | Comfy URL 可配可测通 | CASE-comfy-test | evidence/m1/2026-08-30-comfy-test-ok.txt | SCR-05-settings | PASS | Desktop :8000 测通 |
| CAP-COMFY-02 | 本期必有 | 工作流版本钉扎 | CASE-txt2img-real | evidence/m2/2026-08-30-txt2img-api.txt | N/A | PASS | workflow_id+hash 入 job；海报预设异 hash |
| CAP-COMFY-03 | 本期必有 | 文生真实落盘 | CASE-txt2img-real | evidence/m2/CAP-COMFY-03-real-apple.png | SCR-01 | PASS | Comfy 真 PNG · sha a437f1a3… |
| CAP-COMFY-04 | 本期必有 | 图生图 | CASE-img2img-inpaint | evidence/m3/CAP-COMFY-04-img2img.png | SCR-01 | PASS | img2img_v1 真落盘 |
| CAP-COMFY-05 | 本期必有 | Inpaint | CASE-img2img-inpaint · CASE-mask-visual-m3 | evidence/m3/CAP-COMFY-05-inpaint.png | SCR-01d | PASS | MASK_REQUIRED 负向+真 inpaint |
| CAP-COMFY-06 | 本期必有 | 进度事件 | CASE-txt2img-real | evidence/m2/2026-08-30-txt2img-api.txt | SCR-01 | PASS | percent/phase 轮询；完整 UI 进度条可在 M3 加厚 |
| CAP-COMFY-07 | 本期必有 | 取消非 success | CASE-cancel-m4 | evidence/m4/2026-08-30-m4-api.txt | SCR-02 | PASS | 取消已发/结果丢弃；不写主图 |
| CAP-COMFY-08 | 本期必有 | 失败可读 | CASE-txt2img-real | MODEL_INCOMPLETE/EMPTY_PROMPT | — | PASS | 中文 error_code+detail |
| CAP-COMFY-09 | 本期必有 | 同种子重试 | CASE-txt2img-real | evidence/m2/… | — | PASS | seed=2145017512 再成功 |
| CAP-COMFY-10 | 本期必有 | 缺节点可读 | CASE-node-missing-m7 | evidence/m7/CAP-COMFY-10-node-missing.txt | N/A | PASS | validate_workflow_nodes mock 缺节点 |
| CAP-CHAT-01 | 本期必有 | 一句话生成 | CASE-txt2img-real · CASE-studio-visual-m2 | evidence/m2 | SCR-01 | PASS | TR-CHAT |
| CAP-CHAT-02 | 本期必有 | 扩写可关 | CASE-txt2img-real | expand used_expand=false | SCR-01 | PASS | 无 LLM 不阻断 |
| CAP-CHAT-03 | 本期必有 | 会话历史 | CASE-txt2img-real | messages API | SCR-01 | PASS | 时间序落库 |
| CAP-CHAT-04 | 本期必有 | 主资产绑定 | CASE-txt2img-real | current_asset=e4b16ab4… | SCR-01 | PASS | 成功才切 |
| CAP-CHAT-05 | 本期必有 | 全局重绘 | CASE-img2img-inpaint | evidence/m3 | SCR-01 | PASS | Studio「全局重绘」→ img2img |
| CAP-CHAT-06 | 本期必有 | 局部须蒙版 | CASE-img2img-inpaint · CASE-mask-visual-m3 | MASK_REQUIRED | SCR-01d | PASS | 禁静默全局 |
| CAP-CHAT-07 | 本期必有 | 版本回退 | CASE-versions-m3 | set-current ok | evidence/m3/SCR-03-versions.png | PASS | |
| CAP-CHAT-09 | 本期必有 | 项目隔离 | CASE-projects-m6 | evidence/m6/2026-08-30-m6-api.txt | SCR-07 | PASS | 双项目不同 root + active_project |
| CAP-EXP-01 | 本期必有 | 确认后再高清 | CASE-export-4k-print · CASE-export-visual-m5 | 确认入队 | SCR-04 | PASS | TR-EXPORT |
| CAP-EXP-02 | 本期必有 | 长边 3840 | CASE-export-4k-print | evidence/m5/CAP-EXP-02-4k.png | SCR-04 | PASS | 真像素 |
| CAP-EXP-03 | 本期必有 | 300dpi 像素 | CASE-export-4k-print | A4=2480×3508 | — | PASS | |
| CAP-EXP-04 | 本期必有 | 印刷说明包 | CASE-export-4k-print | print.png+说明.txt | SCR-04 | PASS | |
| CAP-EXP-07 | 本期必有 | 导出历史 | CASE-export-4k-print | GET /exports · path_missing | SCR-04 | PASS | |
| CAP-PRIV-01 | 本期必有 | 默认不出网主路径 | CASE-health-priv-m6 | evidence/m6 · cloud_sdk 未加载 | N/A | PASS | TR-PRIV · 依赖审查 |
| CAP-PRIV-02 | 本期必有 | 健康检查 | CASE-health-priv-m6 | GET /health checks | SCR-12-health | PASS | |
| CAP-PRIV-03 | 本期必有 | 日志 job_id | CASE-health-priv-m6 · CASE-portable-m7 | evidence/m7/CAP-PRIV-03-job-id-log.txt | N/A | PASS | orch 日志含真实 job_id |
| CAP-PRIV-04 | 本期必有 | 环境清单 | CASE-health-priv-m6 | env-export-sample.json | SCR-12 | PASS | |
| CAP-PRIV-05 | 本期必有 | 权限提示 | CASE-health-priv-m6 | PATH_PERMISSION 中文 | — | PASS | |
| CAP-DATA-01 | 本期必有 | 库根项目 | CASE-projects-m6 | data/projects/* | SCR-07 | PASS | M6 项目库同交 |
| CAP-DATA-02 | 本期必有 | SQLite | CASE-portable-m7 | evidence/m7/CAP-DATA-layout.txt · app.db | N/A | PASS | WAL 库文件存在 |
| CAP-DATA-03 | 本期必有 | 外置文件 | CASE-portable-m7 | evidence/m7/CAP-DATA-layout.txt · assets/masks | N/A | PASS | 项目树约定 |
| CAP-DATA-04 | 本期必有 | 参数快照 | CASE-txt2img-real | job.params+seed+wf hash | — | PASS | |
| CAP-UI-01 | 本期必有 | 创作主台 | CASE-studio-visual-m2 | 真出图闭环 | evidence/m2/SCR-01-studio-live.png | PASS | M2 同交 |
| CAP-UI-02 | 本期必有 | 进度取消 | CASE-queue-visual-m4 | 队列执行卡片+取消 | evidence/m4/SCR-02*.png | PASS | |
| CAP-UI-03 | 本期必有 | 历史版本 | CASE-versions-m3 | 时间线+表格真缩略图 | evidence/m3/SCR-03-versions.png | PASS | |
| CAP-UI-04 | 本期必有 | 导出框 | CASE-export-visual-m5 | 三步确认+历史 | evidence/m5/SCR-04-export.png | PASS | |
| CAP-UI-05 | 本期必有 | 设置 | CASE-settings-visual-m1 | 测通/库根 | evidence/m1/SCR-05-settings.png | PASS | M7 补截图 |
| CAP-UI-06 | 本期必有 | 空错加载 | CASE-studio-visual-m2 · CASE-states-about-m6 | 主台+标本页 | SCR-01 · SCR-09 | PASS | M6 总检 |
| CAP-UI-07 | 本期必有 | 首次引导 | CASE-onboarding-m6 | 可跳过+生成门禁 | SCR-06-onboarding | PASS | |
| CAP-UI-08 | 本期必有 | 托盘关窗 | CASE-tray-r6 | tray+CloseRequested+退出浮层 | 08 | PASS | 完整手验见 CASE；cargo check 通过 |
| CAP-QUEUE-POLICY | 本期必有 | 单执行预排队 | CASE-txt2img-real · CASE-queue-visual-m4 | max_running=1 + 队列 UI | SCR-02 | PASS | TR-QUEUE |
| CAP-TUNE-01 | 专题增补 | 画质旋钮注入 | CASE-tune-w1 | verify_tune_w1.py ok | 待 SCR-tune-w1-panel | PARTIAL | W-Tune-1 · 视觉待截 |
| CAP-TUNE-02 | 专题增补 | tune 进 Job/回填 | CASE-tune-w1 | params.tune + HIST | 同上 | PARTIAL | 行为已接 |
| CAP-TUNE-03 | 专题增补 | 模型 inventory | CASE-tune-w2 | verify_tune_w2.py ok | 待 SCR-tune-w2-models | PARTIAL | W-Tune-2 |
| CAP-TUNE-04 | 专题增补 | 下载/离线导入 | CASE-tune-w2 | zip 导入 + NO_DOWNLOAD_URL | 同上 | PARTIAL | 直链多为引导 |
| CAP-TUNE-05 | 专题增补 | LoRA 多选+权重 | CASE-tune-w3 | verify_tune_w3.py ok | 待 SCR-tune-w3-lora | PARTIAL | W-Tune-3 |
| CAP-TUNE-06a | 专题增补 | 姿势 OpenPose | CASE-tune-w4a | verify_tune_w4a.py | 待 SCR-tune-w4a-control | PARTIAL | W-Tune-4a · 视觉待截 |
| CAP-TUNE-06b | 专题增补 | 线稿/草图 | CASE-tune-w4b | verify_tune_w4b.py | 待 SCR-tune-w4b-canny | PARTIAL | W-Tune-4b · 视觉待截 |
| CAP-TUNE-06c | 专题增补 | 深度 Depth | CASE-tune-w4c | verify_tune_w4c.py | 待 SCR-tune-w4c-depth | PARTIAL | W-Tune-4c · 视觉待截 |
| CAP-TUNE-06d | 专题增补 | 参考像 IP-Adapter | CASE-tune-w4d | verify_tune_w4d.py | 待 SCR-tune-w4d-ipadapter | PARTIAL | W-Tune-4d · 视觉待截 |
| CAP-TUNE-07 | 专题增补 | 缺模/缺节点拒绝 | CASE-tune-w4a～d | NODE/MODEL_MISSING 文案 | 同上 | PARTIAL | 结构四类路径已接 |

## 状态枚举

`未开始` | `进行中` | `PASS` | `PARTIAL` | `DEFER`（须用户书面）
