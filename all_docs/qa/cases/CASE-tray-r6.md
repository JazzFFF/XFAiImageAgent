# CASE-tray-r6 · 托盘与关窗（手验清单）

> CAP: CAP-UI-08 · mock 08-overlays  
> 环境：`npm run tauri:dev`（非纯 Vite 时完整生效）

## 手验步骤

| # | 步骤 | 期望 | 结果 |
|---|------|------|------|
| 1 | 启动桌面壳，确认托盘图标 | 托盘可见「XF Image Agent」 | 代码：TrayIconBuilder · cargo check 通过 |
| 2 | 无任务时点窗口关闭 | 窗口隐藏，进程仍在；托盘可恢复 | 代码：CloseRequested prevent + hide |
| 3 | 有 pending/running 时关闭 | 弹出「任务尚未结束」三选一 | ExitConfirmModal 对齐 08 |
| 4 | 等完再退出 | 隐藏到托盘，任务继续 | onWaitAndHide → hide |
| 5 | 中止并退出 | cancel-active 后 destroy | 已接 API |
| 6 | 托盘「退出」 | 进程退出 | menu quit → app.exit |

## 备注
浏览器 Vite 模式无托盘；桌面壳需 Tauri。本里程碑以代码+cargo check + 浮层截图（队列 toast 路径）验收；完整托盘手验可在打包后补勾。
