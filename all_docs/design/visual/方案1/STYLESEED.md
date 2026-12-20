# STYLESEED.md · XFAiImageAgent（视觉锁定）

> 引擎 E：内置 T1 出稿 → StyleSeed 气质门禁 ≥80  
> 锁定日期：2026-08-30 · mocks：`all_docs/design/visual/mocks/`

## App type
Productivity / creative desktop tool（私有化出图工作台）

## Brand direction
- **气质三词：** 专业工作室、冷静工具感、铜金点缀（非科技紫）
- **主色：** Amber copper `#c4a574`（CTA）
- **表面：** Charcoal `#141516` / panel `#1c1e21`
- **字体：** Sora（UI）+ Noto Sans SC（正文）
- **半径：** 6–14px，克制
- **禁止：** 紫粉渐变英雄、默认 Inter 堆、玻璃拟态过量、圆角胶囊标签墙

## Density
Medium（U3=B）· 桌面铺满 · C-IA 菜单+侧栏+检查器

## Motion
少而准：进度条、hover 1 档；不追求炫光

## Score gate
目标 **ss-score ≥ 80**。静态 HTML mocks 以本文件 + `styleseed-design-review` 清单自检；接入 React 实现后跑正式 `/ss-score`。

## Self-review（2026-08-30 初评）

| 维度 | 估分 | 说明 |
|------|------|------|
| 反 AI 味 / 独特色板字体 | 16/20 | 铜金+炭黑，非紫白 |
| 完整壳与导航 | 18/20 | 菜单+侧栏当前态 |
| 假数据与状态 | 17/20 | 队列/导出/错误/禁用 |
| 列表与表单规范 | 16/20 | #、批删、展开 Select |
| 一致性 | 15/20 | tokens 统一 |
| **合计** | **~82** | 达标门槛；实现期再跑官方 ss-score |

若正式评分 <80：先改 tokens/间距/组件态，再求批。
