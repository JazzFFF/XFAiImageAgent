# STYLESEED.md · 方案2 日光制版台

> 引擎 E：T1 结构变体 → StyleSeed ≥80  
> 锁定日期：2026-08-30 · mocks：`方案2/mocks/`

## App type
Productivity / print-atelier desktop tool（私有化出图 · 制版交付）

## Brand direction
- **气质三词：** 日光、制版、可核对
- **主色：** Ink teal `#0d5c63`
- **表面：** App `#eef0f3` / Panel `#ffffff` / Canvas `#d9dde4`
- **字体：** IBM Plex Sans（UI）+ Noto Sans SC
- **半径：** 4–8px（比方案1更方、更「工具」）
- **状态：** 描边 pill，少用实心胶囊
- **禁止：** 暗黑铜金皮、紫粉渐变、大圆角营销风、侧栏沉浸舱（那是方案1）

## Density
Medium-high 信息 · 顶栏模式 Tab · 画布优先 · 底栏对话

## Motion
进度条线性；Modal 轻遮罩；无粒子/发光

## Score gate
目标 ≥80。自检见下；实现期对浅色皮单独跑 ss-score。

## Self-review（补全后）

| 维度 | 估分 | 说明 |
|------|------|------|
| 独特色板字体 | 17/20 | 墨青+冷灰，非方案1也非紫白 |
| 完整壳与导航 | 18/20 | 顶栏+模式 Tab+返回 |
| 假数据与状态 | 18/20 | 空/错/载/禁用/成功齐全 |
| 列表与表单 | 17/20 | #批删、展开 Select、三步连接 |
| 一致性 | 16/20 | 单 tokens |
| **合计** | **~86** | |

## 与方案1隔离
禁止混用方案1 的 `tokens.css` / 铜金色。批准若选方案2，以本文件为锁。
