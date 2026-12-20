# CASE-queue-visual-m4 · 队列页同交

> CAP: CAP-UI-02 · CAP-QUEUE-POLICY  
> Mocks: `02-queue.html` / `02b-queue-empty.html`

## 对照

| 项 | Mock | 实现 | 判定 |
|----|------|------|------|
| 空闲态 CTA | 02b | QueuePage idle panel | Passed |
| 执行卡片进度+取消 | 02 | progress + 取消当前 | Passed |
| 表：排队/移出/状态 pill | 02 | table + 移出 | Passed |
| poll≤2s | D-Comm | 1500ms | Passed |

## 证据
- `evidence/m4/SCR-02-queue.png`
- `evidence/m4/SCR-02b-queue-empty.png`
