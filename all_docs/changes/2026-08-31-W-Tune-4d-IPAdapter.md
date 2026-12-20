# 变更：W-Tune-4d 参考像 IP-Adapter

- **日期：** 2026-08-31
- **类型：** feature
- **用户：** `确认计划并开始 W-Tune-4d`
- **计划：** `all_docs/plans/2026-08-31-TR-TUNE-W-Tune-4d-plan.md`

## 做了什么

1. 新建 `ipadapter_graph.py`（与 ControlNet 分离）：Loader + CLIPVision + Apply → KSampler.model  
2. `GET /models/ipadapters` · `GET /models/clip-visions`  
3. jobs/worker：`type=ipadapter` 专用分支；缺件中文  
4. ControlPanel 启用「参考像」；HIST 回填  
5. `verify:tune:w4d`（回归 w4a–4c）

## 注意

- 重启 orch 8101  
- 实机需 ComfyUI_IPAdapter_plus + ipadapter + clip_vision  
- 视觉截图待补  
- TR-TUNE 结构控制四类（姿势/线稿/深度/参考像）至此齐套
