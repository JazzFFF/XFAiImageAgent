# Agent 提示词 · 视觉同交与验收纪律

> 本仓钉选：`.cursor/rules/00-project-visual-dual-gate-pin.mdc`  
> 配合：`00-x` / `00-g` / `00-k` / `visual-dual-gate-implement`

## 给 Agent 的硬约束（实现期）

1. **禁止擅自降配**：不得把「先骨架、后视觉」当成默认；有 UI 则行为+视觉同交。
2. **禁止假完成**：`verify:all` 绿 ≠ 专题/Wave GO；须冻结集 CAP 对账 +（UI）视觉证据。
3. **每个 UI Task 四件套**：Mocks 路径 · 行为证据 · 视觉证据路径 · verify 命令。
4. **引擎点菜**：未走 `sdlc-visual-design` 选定引擎前，不启用 open-design / StyleSeed / ss-* 全家桶。
5. **改冻结集**：只能用户书面同意后改 `本期必有CAP冻结.md` 并记 changes。

## 本项目备注

- 产品含创作工作台 UI 时，预览区/对话改图/导出面板均属视觉门禁范围。
- 纯 Comfy 工作流 JSON / 无界面后端任务：视觉列可标 N/A，但须在对账表备注依据。
