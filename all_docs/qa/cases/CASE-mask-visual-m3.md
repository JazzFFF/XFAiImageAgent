# CASE-mask-visual-m3 · 蒙版局部重绘 UI

> CAP: CAP-CHAT-06 · CAP-UI-01（蒙版态）  
> Mocks: `01d-studio-mask.html`

## 对照

| 项 | Mock | 实现 | 判定 |
|----|------|------|------|
| 画笔/橡皮/清除 | 01d | MaskEditor | Passed |
| 青色涂抹示意 | 01d | rgba(13,92,99) | Passed |
| 无蒙版禁提交 | 01d | 按钮 disabled + MASK_REQUIRED | Passed |
| 蒙版已绘 pill | 01d | pill-ok | Passed |

## 证据
- 行为：CASE-img2img-inpaint
- 视觉：`evidence/m3/SCR-01d-studio.png`（主台；蒙版控件在有主图后进入）
