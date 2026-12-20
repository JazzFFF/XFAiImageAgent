"""Projects API."""

from __future__ import annotations

import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.db.connection import connect, execute
from app.fs.paths import ensure_project_layout, project_dir
from app.logging_setup import log_event
import logging

router = APIRouter(tags=["projects"])


class CreateProject(BaseModel):
    name: str = Field(min_length=1, max_length=120)


@router.get("/projects")
def list_projects(
    page: int = 1,
    page_size: int = 50,
    q: str | None = None,
    sort: str = "updated_at",
    order: str = "desc",
    updated_within: str | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    page = max(1, page)
    page_size = min(max(1, page_size), 100)
    offset = (page - 1) * page_size

    sort_col = "updated_at" if sort in ("updated_at", "updated") else "name"
    order_sql = "ASC" if order.lower() == "asc" else "DESC"

    where_parts: list[str] = []
    params: list[Any] = []
    if q and q.strip():
        where_parts.append("name LIKE ?")
        params.append(f"%{q.strip()}%")

    if updated_within == "today":
        start = datetime.now(timezone.utc).astimezone().replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        where_parts.append("updated_at >= ?")
        params.append(start.isoformat(timespec="seconds"))
    elif updated_within == "7d":
        start = datetime.now(timezone.utc).astimezone().timestamp() - 7 * 86400
        where_parts.append("updated_at >= ?")
        params.append(
            datetime.fromtimestamp(start, tz=timezone.utc)
            .astimezone()
            .isoformat(timespec="seconds")
        )

    if status == "ready":
        where_parts.append("version_count > 0")
    elif status == "empty":
        where_parts.append("version_count = 0")

    where_sql = f"WHERE {' AND '.join(where_parts)}" if where_parts else ""

    base_sub = """
        SELECT
            p.id,
            p.name,
            p.root_path,
            p.created_at,
            COALESCE(
                (SELECT MAX(a.created_at) FROM assets a
                 JOIN sessions s ON a.session_id = s.id
                 WHERE s.project_id = p.id),
                p.created_at
            ) AS updated_at,
            (SELECT COUNT(*) FROM assets a
             JOIN sessions s ON a.session_id = s.id
             WHERE s.project_id = p.id) AS version_count,
            (SELECT a.id FROM assets a
             JOIN sessions s ON a.session_id = s.id
             WHERE s.project_id = p.id
             ORDER BY a.created_at DESC LIMIT 1) AS cover_asset_id
        FROM projects p
    """

    conn = connect()
    try:
        total = execute(
            conn,
            f"SELECT COUNT(*) AS c FROM ({base_sub}) proj {where_sql}",
            tuple(params),
        ).fetchone()["c"]
        rows = execute(
            conn,
            f"SELECT * FROM ({base_sub}) proj {where_sql} "
            f"ORDER BY {sort_col} {order_sql} LIMIT ? OFFSET ?",
            (*params, page_size, offset),
        ).fetchall()
        items = []
        for r in rows:
            item = dict(r)
            vc = int(item.get("version_count") or 0)
            item["version_count"] = vc
            item["status"] = "ready" if vc > 0 else "empty"
            items.append(item)
        return {
            "ok": True,
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    finally:
        conn.close()


@router.post("/projects")
def create_project(body: CreateProject) -> dict[str, Any]:
    name = body.name.strip()
    if not name:
        return {"ok": False, "error": {"code": "EMPTY_NAME", "message": "名称不能为空"}}
    pid = uuid.uuid4().hex[:12]
    root = ensure_project_layout(pid)
    now = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    conn = connect()
    try:
        execute(
            conn,
            "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, ?, ?, ?)",
            (pid, name, str(root), now),
        )
        conn.commit()
    finally:
        conn.close()
    log_event(logging.INFO, f"project created {pid}", code="PROJECT_CREATE")
    return {
        "ok": True,
        "project": {"id": pid, "name": name, "root_path": str(root), "created_at": now},
    }


@router.get("/projects/{project_id}")
def get_project(project_id: str) -> dict[str, Any]:
    conn = connect()
    try:
        row = execute(
            conn,
            "SELECT id, name, root_path, created_at FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()
        if not row:
            return {"ok": False, "error": {"code": "NOT_FOUND", "message": "项目不存在"}}
        return {"ok": True, "project": dict(row)}
    finally:
        conn.close()


@router.delete("/projects/{project_id}")
def delete_project(project_id: str) -> dict[str, Any]:
    conn = connect()
    try:
        row = execute(
            conn, "SELECT id, root_path FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if not row:
            return {"ok": False, "error": {"code": "NOT_FOUND", "message": "项目不存在"}}
        # sessions / messages / assets for this project — best-effort cascade
        sessions = execute(
            conn, "SELECT id FROM sessions WHERE project_id = ?", (project_id,)
        ).fetchall()
        for s in sessions:
            sid = s["id"]
            execute(conn, "DELETE FROM session_state WHERE session_id = ?", (sid,))
            execute(conn, "DELETE FROM messages WHERE session_id = ?", (sid,))
            execute(conn, "DELETE FROM assets WHERE session_id = ?", (sid,))
            execute(conn, "DELETE FROM sessions WHERE id = ?", (sid,))
        execute(conn, "DELETE FROM projects WHERE id = ?", (project_id,))
        conn.commit()
    finally:
        conn.close()
    root = Path(row["root_path"]) if row["root_path"] else project_dir(project_id)
    if root.is_dir() and root.name == project_id:
        shutil.rmtree(root, ignore_errors=True)
    log_event(logging.INFO, f"project deleted {project_id}", code="PROJECT_DELETE")
    return {"ok": True, "deleted": project_id}
