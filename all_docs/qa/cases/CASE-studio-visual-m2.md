# CASE-studio-visual-m2 · 创作主台同交（方案2）

> CAP: CAP-UI-01 · CAP-UI-06（部分）· CAP-CHAT-01  
> Mocks: `01-studio.html` / `01b-studio-empty.html` / `01c-studio-loading.html`  
> 对齐清单：`code/ui/src/align-m2.ts`

## 对照检查

| 项 | Mock | 实现 | 判定 |
|----|------|------|------|
| 分区：画布优先 + 底栏对话 + 右轨 | 01 | StudioPage workspace | Passed |
| 空态文案/禁用生成（未测通） | 01b | studio-placeholder + Link 设置 | Passed |
| 生成中 % + 取消 | 01c | pill-run + 取消按钮 | Passed |
| 有图：真 asset URL | 01 | `/assets/{id}/file` | Passed |
| tokens / 壳层 | 方案2 | AppShell + tokens.css（M1 延续） | Passed |
| 场景→钉扎 workflow | — | 海报底图→txt2img_poster_v1 | Passed |
| 同种子重试按钮 | — | retry-seed API | Passed |

## 证据

- 行为：CASE-txt2img-real
- 视觉：`evidence/m2/SCR-01-studio-live.png` + 真图 `CAP-COMFY-03-real-apple.png`

## 备注

严格度 A：布局与三态已对齐；若截图分辨率/字体微调以 mock 为准可再补一帧。
