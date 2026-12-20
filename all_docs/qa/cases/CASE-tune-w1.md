# CASE-tune-w1 · W-Tune-1 画质旋钮

> CAP：CAP-TUNE-01 / CAP-TUNE-02  
> 专题：TR-TUNE · 计划：`2026-08-31-TR-TUNE-W-Tune-1-plan.md`

## 步骤

| # | 操作 | 期望 |
|---|------|------|
| 1 | `cd code && orchestrator\.venv\Scripts\python.exe orchestrator\scripts\verify_tune_w1.py` | ok JSON · CAP-TUNE-01 |
| 2 | 创作台「画质调参」改 CFG=5.5、steps=28，空画布生成 | Job.params.tune 含 cfg/steps；Comfy 真出图 |
| 3 | 「最近」点该成功图 | 回填 prompt；tune 滑条恢复 |
| 4 | 不传 tune 的旧客户端/旧 Job | 仍可用 pin 默认（回归） |

## 证据

| 类型 | 路径 |
|------|------|
| 行为 | verify 输出 / Job.params |
| 视觉 | `all_docs/qa/evidence/tune/SCR-tune-w1-panel.png`（实机截右侧画质区） |

## 结果

| SC | 状态 |
|----|------|
| SC-TUNE-01 | 行为：verify 绿；实机生成待用户确认 |
| SC-TUNE-02+ | 本波次不做 |
