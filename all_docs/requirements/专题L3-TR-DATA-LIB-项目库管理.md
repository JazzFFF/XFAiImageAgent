# 专题 L3：项目库管理台（TR-DATA-LIB）

> 日期：2026-08-31 | 分期：**Lib-1 必有** · Lib-2/3 后续  
> 对标：CAP-DATA-01…04 增强 · CAP-DATA-06（Lib-2）· CAP-DATA-05（Lib-3）  
> 设计：`all_docs/design/2026-08-31-项目库管理台-设计.md`  
> 视觉：**已批准** 07d（2026-08-31）  
> **定位：** 私有化库内治理（CRUD + 钻取）；**不是**创作台「最近」续作（HIST）；**不是** Comfy output 双源。

---

## 1. L2

| ID | L2 | 分期 |
|----|-----|------|
| CAP-DATA-LIB-01 | 项目改名（仅 DB 显示名） | **Lib-1** |
| CAP-DATA-LIB-02 | 项目详情路由 `/projects/:id` 库视图 | **Lib-1** |
| CAP-DATA-LIB-03 | 会话打开创作 / 删除（默认 purge 文件） | **Lib-1** |
| CAP-DATA-LIB-04 | 资产删除（主图则清空指针） | **Lib-1** |
| CAP-DATA-LIB-05 | 导出记录删除（含文件） | **Lib-1** |
| CAP-DATA-LIB-06 | 未引用 GC preview/apply | **Lib-2** |
| CAP-DATA-LIB-07 | 备份 / 打开库外 | **Lib-3** |

---

## 2. 范围

| 做（Lib-1） | 不做（本波） |
|-------------|--------------|
| PATCH 项目名；GET library 摘要 | 重命名磁盘文件夹 |
| DELETE session/asset/export + purge | 云同步、多用户 |
| 详情三 Tab UI 对齐 07d | GC / 备份（Lib-2/3） |
| 删项目确认（已有增强文案） | 把 Comfy output 当权威 |

---

## 3. 验收 SC（Lib-1）

| SC-ID | 场景 | 期望 |
|-------|------|------|
| SC-LIB-01 | 项目改名 | 列表与详情标题更新；root_path 不变 |
| SC-LIB-02 | 打开详情 | 会话/资产/导出可见 |
| SC-LIB-03 | 删当前主图资产 | 行与文件无；会话主图空 |
| SC-LIB-04 | 删会话 | 最近与详情不再列出 |
| SC-LIB-05 | 删项目 | 项目与目录按确认清除 |

---

## 4. 契约（Lib-1）

- `PATCH /projects/{id}` `{name}`  
- `GET /projects/{id}/library`  
- `DELETE /sessions/{id}?purge_files=1`  
- `PATCH /sessions/{id}` `{title?}`（可选同波）  
- `DELETE /assets/{id}?purge_files=1`  
- `DELETE /exports/{id}?purge_files=1`  

---

## 5. 技术标准

- **PRODUCT：** 真删 DB + 文件；确认框；路径限制在库根内  
- **禁止：** 假列表；仅藏 UI 不删盘；骨架详情顶替 07d  
- **视觉：** 行为证据 + SCR 对照 07 / 07d  
