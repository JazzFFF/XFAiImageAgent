# 验证脚本（M7 已落地）

在 `code/` 下：

```bat
npm run verify:cap
npm run verify:cap:go
npm run verify:visual
npm run verify:all
```

- `verify:cap`：冻结集 ⊆ 对账表；禁软 PASS；UI CAP 视觉列检查  
- `verify:cap:go`：冻结 CAP 须 PASS 或书面 DEFER  
- `verify:m*:visual`：对应里程碑证据文件存在  

便携冒烟：`code/packaging/portable/assemble-dev-layout.ps1` 后运行「健康检查.bat」。
