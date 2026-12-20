# 视觉 PM 分析 · XFAiImageAgent

> 出 mocks 前完成 · V-Scope=**V2** · V-Depth=**C** · 引擎=**E** · 模板=**T1**

## 1. 产品是谁、在干什么
- **用户：** 专业创作者，本机私有出图与改图。
- **成功感：** 「工作室控台」——稳、清晰、长任务可控，而非玩具聊天皮。
- **关键时刻（必画）：** ①主台对话+预览 ②排队进度/取消 ③版本回退 ④导出 4K/印刷 ⑤Comfy 三步连接 ⑥首次引导 ⑦项目库列表 ⑧退出确认浮层。

## 2. IA / C-IA
- 顶栏菜单 + 左侧分区导航（工作区/系统）+ 主台右侧检查器。
- `chromeIA: enabled`
- 深页（版本/导出/设置）提供返回。

## 3. 列表心智
- 主列表=项目库；次列表=版本、导出历史、队列。
- 状态色：ok / run / wait / fail。
- 空态：队列空闲引导去主台生成。

## 4. 操作与反馈
- 主 CTA：铜金「生成 / 开始导出 / 保存」
- 危险：取消/中止/批删
- 长任务：进度条 + 百分比 + 取消
- Toast：取消结果；Modal：退出三分支

## 5. 视觉原则
- 关键词：冷静、工作室、铜金点缀
- 语义色：ok/warn/danger/info 见 tokens
- 参考：U5=无 → 自建 T1 工作室变体

## 决策表（摘录）

| 键 | 值 |
|----|-----|
| designEngine | E (T1→StyleSeed≥80) |
| template | T1 |
| vScope | V2 |
| vDepth | C |
| chromeIA | true |
| listCapabilities | full (default) |
| modelConnectionUI | full |
| adaptiveFillScale | true |
| themeDefault | system + toggle |

## 未画清单
W2 文字层、多用户、CMYK 向导、自动更新。
