# 变更：TR-CHAT-HIST 创作历史 P0

- **日期：** 2026-08-31
- **类型：** feature
- **专题：** `all_docs/requirements/专题L3-TR-CHAT-HIST-创作历史.md`

## 做了什么

1. **settings `last_session_id`**：创建/打开会话、提交 Job 时写入；打开创作台优先续作上次会话。
2. **API**
   - `GET /sessions?project_id=&limit=`
   - `GET /sessions/{id}`（含 attempts）
   - `GET /sessions/{id}/attempts`（成功资产 + 失败 Job）
   - `POST /sessions/{id}/open`
3. **Job.params.wizard**：txt2img / img2img / inpaint 可携带向导快照。
4. **创作台**：右侧「最近」缩略（成功图 / 失败标）；点成功 → 设主图 + 回填 prompt/向导；点失败 → 只回填；「新建会话」显式开空白。
5. **验证：** `cd code && npm run verify:w2:hist`

## 验收对照

| SC | 状态 |
|----|------|
| SC-HIST-01 续作上次 | 代码路径已接；需 orch 重启后实机确认 |
| SC-HIST-02 复用成功图 | UI 已接 |
| SC-HIST-03 失败回填 | UI + attempts API |
| SC-HIST-04 向导恢复 | wizard 快照 + PromptWizard restoreKey |
| SC-HIST-05 新建会话 | 按钮 |

## 注意

- 修改 orch 路由后须重启 `8101`。
- 视觉证据 / CASE 可后续补 `CASE-hist-w2`（本轮以行为 API + UI 接线为主）。
