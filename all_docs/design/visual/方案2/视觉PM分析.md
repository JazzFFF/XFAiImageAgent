# 视觉 PM 分析 · 方案2 日光制版台

## 1. 产品与关键时刻
- 用户：专业创作者，亮环境审图、对规格、交印刷/4K。
- 成功感：像「印前台」——规格清楚、步骤可核对，而非暗房沉浸。
- 关键时刻：①画布优先创作 ②底栏改图 ③队列单飞 ④版本轨 ⑤三步导出 ⑥三步连接 ⑦项目表 ⑧空/错态 ⑨退出浮层 ⑩窄屏自适应示意。

## 2. IA
- **顶栏**：品牌 + 全局搜索 + 连接状态 + 主 CTA
- **模式 Tab**：项目 / 创作 / 队列 / 版本 / 交付 / 设置（平权）
- **创作**：中心画布 + 右侧规格轨 + 底栏会话（非左对话）
- `chromeIA`: 顶栏模式聚合（等价 C-IA，形态不同于方案1侧栏）

## 3. 列表
- 项目库：表优先；版本：时间线为主、表格为辅
- 状态：描边 pill（就绪/执行/排队/失败）

## 4. 反馈
- 主按钮墨青；危险描边红；Toast 浅底；退出三分支 Modal

## 5. 原则
- 关键词：日光、制版、可核对
- 对比方案1：明暗、主色、主台重心、导航模型全面拉开

## 决策表

| 键 | 值 |
|----|-----|
| schemeId | 2-daylight-press |
| designEngine | E |
| vScope | V2（已补全至质量门禁） |
| vDepth | C |
| chromeIA | top-mode-tabs |
| listCapabilities | full |
| modelConnectionUI | full（三步均画出） |
| adaptiveFillScale | true（见 10-adaptive.html） |
| emptyErrorStates | 09-states.html |
