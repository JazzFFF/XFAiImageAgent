# CASE-comm-m4 · 通信加固

> Pl-Comm · D-Comm · T-COMM-01

| # | 步骤 | 期望 | 实际 | 判定 |
|---|------|------|------|------|
| 1 | prompt >4000 | PROMPT_TOO_LONG | Passed | Passed |
| 2 | client_request_id 幂等 | 同 job（M2 已验） | 保持 | Passed |
| 3 | GET jobs 轮询 | ≤2s | 队列 1.5s / 退出检测 2s | Passed |
| 4 | toast | 单条覆盖不洪泛 | ToastHost | Passed |
