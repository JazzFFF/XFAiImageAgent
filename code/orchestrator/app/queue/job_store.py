"""Job persistence helpers."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.db.connection import connect, execute


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def count_running() -> int:
    conn = connect()
    try:
        row = execute(
            conn,
            "SELECT COUNT(*) AS c FROM jobs WHERE status = ?",
            ("running",),
        ).fetchone()
        return int(row["c"])
    finally:
        conn.close()


def interrupt_stale_running() -> int:
    conn = connect()
    try:
        cur = execute(
            conn,
            "UPDATE jobs SET status = ?, error_code = ?, finished_at = ? "
            "WHERE status = ?",
            ("interrupted", "CRASH_RECOVERY", _now(), "running"),
        )
        conn.commit()
        return cur.rowcount or 0
    finally:
        conn.close()


def find_by_client_request_id(client_request_id: str) -> dict[str, Any] | None:
    conn = connect()
    try:
        rows = execute(
            conn,
            "SELECT id, type, status, workflow_id, workflow_hash, seed, params_json, "
            "progress_json, error_code, created_at, finished_at FROM jobs "
            "ORDER BY created_at DESC LIMIT 200",
        ).fetchall()
        for row in rows:
            params = json.loads(row["params_json"] or "{}")
            if params.get("client_request_id") == client_request_id:
                return _row_to_job(row)
        return None
    finally:
        conn.close()


def create_job(
    *,
    job_type: str,
    workflow_id: str,
    workflow_hash: str,
    seed: int | None,
    params: dict[str, Any],
) -> dict[str, Any]:
    jid = uuid.uuid4().hex
    conn = connect()
    try:
        execute(
            conn,
            "INSERT INTO jobs (id, type, status, workflow_id, workflow_hash, seed, "
            "params_json, progress_json, error_code, created_at, finished_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, NULL)",
            (
                jid,
                job_type,
                "pending",
                workflow_id,
                workflow_hash,
                seed,
                json.dumps(params, ensure_ascii=False),
                json.dumps({"phase": "queued", "percent": 0}, ensure_ascii=False),
                _now(),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return get_job(jid)  # type: ignore[return-value]


def get_job(job_id: str) -> dict[str, Any] | None:
    conn = connect()
    try:
        row = execute(
            conn,
            "SELECT id, type, status, workflow_id, workflow_hash, seed, params_json, "
            "progress_json, error_code, created_at, finished_at FROM jobs WHERE id = ?",
            (job_id,),
        ).fetchone()
        return _row_to_job(row) if row else None
    finally:
        conn.close()


def list_jobs(limit: int = 50) -> list[dict[str, Any]]:
    conn = connect()
    try:
        rows = execute(
            conn,
            "SELECT id, type, status, workflow_id, workflow_hash, seed, params_json, "
            "progress_json, error_code, created_at, finished_at FROM jobs "
            "ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [_row_to_job(r) for r in rows]
    finally:
        conn.close()


def claim_next_pending() -> dict[str, Any] | None:
    """Atomically move one pending → running if no other running."""
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        running = execute(
            conn, "SELECT COUNT(*) AS c FROM jobs WHERE status = ?", ("running",)
        ).fetchone()["c"]
        if int(running) > 0:
            conn.commit()
            return None
        row = execute(
            conn,
            "SELECT id FROM jobs WHERE status = ? ORDER BY created_at ASC LIMIT 1",
            ("pending",),
        ).fetchone()
        if not row:
            conn.commit()
            return None
        execute(
            conn,
            "UPDATE jobs SET status = ?, progress_json = ? WHERE id = ?",
            (
                "running",
                json.dumps({"phase": "running", "percent": 1}, ensure_ascii=False),
                row["id"],
            ),
        )
        conn.commit()
        return get_job(row["id"])
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_job(
    job_id: str,
    *,
    status: str | None = None,
    progress: dict[str, Any] | None = None,
    error_code: str | None = None,
    finished: bool = False,
    params_patch: dict[str, Any] | None = None,
) -> None:
    conn = connect()
    try:
        job = execute(conn, "SELECT params_json FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not job:
            return
        params = json.loads(job["params_json"] or "{}")
        if params_patch:
            params.update(params_patch)
        sets: list[str] = ["params_json = ?"]
        vals: list[Any] = [json.dumps(params, ensure_ascii=False)]
        if status is not None:
            sets.append("status = ?")
            vals.append(status)
        if progress is not None:
            sets.append("progress_json = ?")
            vals.append(json.dumps(progress, ensure_ascii=False))
        if error_code is not None:
            sets.append("error_code = ?")
            vals.append(error_code)
        if finished:
            sets.append("finished_at = ?")
            vals.append(_now())
        vals.append(job_id)
        execute(conn, f"UPDATE jobs SET {', '.join(sets)} WHERE id = ?", tuple(vals))
        conn.commit()
    finally:
        conn.close()


def insert_asset(
    *,
    job_id: str,
    session_id: str | None,
    path: str,
    w: int | None,
    h: int | None,
    sha256: str,
) -> str:
    aid = uuid.uuid4().hex
    conn = connect()
    try:
        execute(
            conn,
            "INSERT INTO assets (id, job_id, session_id, path, w, h, sha256, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (aid, job_id, session_id, path, w, h, sha256, _now()),
        )
        conn.commit()
    finally:
        conn.close()
    return aid


def set_current_asset(session_id: str, asset_id: str) -> None:
    conn = connect()
    try:
        execute(
            conn,
            "INSERT INTO session_state (session_id, current_asset_id) VALUES (?, ?) "
            "ON CONFLICT(session_id) DO UPDATE SET current_asset_id = excluded.current_asset_id",
            (session_id, asset_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_current_asset_id(session_id: str) -> str | None:
    conn = connect()
    try:
        row = execute(
            conn,
            "SELECT current_asset_id FROM session_state WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        return row["current_asset_id"] if row else None
    finally:
        conn.close()


def get_asset(asset_id: str) -> dict[str, Any] | None:
    conn = connect()
    try:
        row = execute(
            conn,
            "SELECT id, job_id, session_id, path, w, h, sha256, created_at FROM assets WHERE id = ?",
            (asset_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def insert_export_record(
    *,
    asset_id: str | None,
    kind: str,
    path: str,
    spec: dict[str, Any],
    job_id: str | None = None,
) -> str:
    eid = uuid.uuid4().hex
    payload = dict(spec)
    if job_id:
        payload["job_id"] = job_id
    conn = connect()
    try:
        execute(
            conn,
            "INSERT INTO export_records (id, asset_id, kind, path, spec_json, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (eid, asset_id, kind, path, json.dumps(payload, ensure_ascii=False), _now()),
        )
        conn.commit()
    finally:
        conn.close()
    return eid


def list_exports(project_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
    """List export records; mark missing paths. Optional project filter via asset session→project."""
    conn = connect()
    try:
        rows = execute(
            conn,
            "SELECT id, asset_id, kind, path, spec_json, created_at FROM export_records "
            "ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        out: list[dict[str, Any]] = []
        for row in rows:
            path = row["path"]
            missing = not Path(path).exists()
            spec = json.loads(row["spec_json"] or "{}")
            if project_id and spec.get("project_id") not in (None, project_id):
                continue
            out.append(
                {
                    "id": row["id"],
                    "asset_id": row["asset_id"],
                    "kind": row["kind"],
                    "path": path,
                    "path_missing": missing,
                    "spec": spec,
                    "created_at": row["created_at"],
                }
            )
        return out
    finally:
        conn.close()


def list_sessions(project_id: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
    """Recent sessions with cover asset (current) if any."""
    conn = connect()
    try:
        if project_id:
            rows = execute(
                conn,
                "SELECT s.id, s.project_id, s.created_at, st.current_asset_id "
                "FROM sessions s "
                "LEFT JOIN session_state st ON st.session_id = s.id "
                "WHERE s.project_id = ? "
                "ORDER BY s.created_at DESC LIMIT ?",
                (project_id, limit),
            ).fetchall()
        else:
            rows = execute(
                conn,
                "SELECT s.id, s.project_id, s.created_at, st.current_asset_id "
                "FROM sessions s "
                "LEFT JOIN session_state st ON st.session_id = s.id "
                "ORDER BY s.created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        out: list[dict[str, Any]] = []
        for row in rows:
            cover = None
            aid = row["current_asset_id"]
            if aid:
                cover = get_asset(str(aid))
            # count attempts roughly
            att = execute(
                conn,
                "SELECT COUNT(*) AS c FROM assets WHERE session_id = ?",
                (row["id"],),
            ).fetchone()
            fail = execute(
                conn,
                "SELECT COUNT(*) AS c FROM jobs WHERE status = 'failed' "
                "AND params_json LIKE ?",
                (f'%\"session_id\": \"{row["id"]}\"%',),
            ).fetchone()
            out.append(
                {
                    "id": row["id"],
                    "project_id": row["project_id"],
                    "created_at": row["created_at"],
                    "current_asset_id": aid,
                    "cover": cover,
                    "asset_count": int(att["c"]) if att else 0,
                    "failed_count": int(fail["c"]) if fail else 0,
                }
            )
        return out
    finally:
        conn.close()


def get_session(session_id: str) -> dict[str, Any] | None:
    conn = connect()
    try:
        row = execute(
            conn,
            "SELECT id, project_id, created_at FROM sessions WHERE id = ?",
            (session_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_session_attempts(session_id: str, limit: int = 50) -> list[dict[str, Any]]:
    """
    Unified history: successful assets + failed/cancelled jobs (no asset).
    Newest first for「最近」panel.
    """
    conn = connect()
    try:
        items: list[dict[str, Any]] = []
        # success / any assets
        arows = execute(
            conn,
            "SELECT a.id, a.job_id, a.session_id, a.path, a.w, a.h, a.sha256, a.created_at, "
            "j.type AS job_type, j.status AS job_status, j.seed, j.workflow_id, "
            "j.params_json, j.error_code, j.progress_json "
            "FROM assets a "
            "LEFT JOIN jobs j ON j.id = a.job_id "
            "WHERE a.session_id = ? "
            "ORDER BY a.created_at DESC LIMIT ?",
            (session_id, limit),
        ).fetchall()
        seen_jobs: set[str] = set()
        current = get_current_asset_id(session_id)
        for row in arows:
            params = json.loads(row["params_json"] or "{}") if row["params_json"] else {}
            jid = row["job_id"]
            if jid:
                seen_jobs.add(str(jid))
            path_ok = Path(row["path"]).is_file() if row["path"] else False
            items.append(
                {
                    "kind": "asset",
                    "id": row["id"],
                    "job_id": jid,
                    "status": row["job_status"] or "success",
                    "job_type": row["job_type"] or "unknown",
                    "seed": row["seed"],
                    "workflow_id": row["workflow_id"],
                    "prompt": params.get("prompt"),
                    "negative": params.get("negative"),
                    "wizard": params.get("wizard"),
                    "tune": params.get("tune"),
                    "loras": params.get("loras"),
                    "control": params.get("control"),
                    "error_code": row["error_code"],
                    "error_detail": (json.loads(row["progress_json"] or "{}") or {}).get("detail"),
                    "created_at": row["created_at"],
                    "is_current": row["id"] == current,
                    "path_missing": not path_ok,
                    "asset": {
                        "id": row["id"],
                        "job_id": jid,
                        "session_id": row["session_id"],
                        "path": row["path"],
                        "w": row["w"],
                        "h": row["h"],
                        "sha256": row["sha256"],
                        "created_at": row["created_at"],
                    },
                }
            )

        # failed jobs without asset
        jrows = execute(
            conn,
            "SELECT id, type, status, workflow_id, seed, params_json, progress_json, "
            "error_code, created_at, finished_at FROM jobs "
            "WHERE status IN ('failed', 'cancelled', 'interrupted') "
            "ORDER BY created_at DESC LIMIT ?",
            (limit * 3,),
        ).fetchall()
        for row in jrows:
            if row["id"] in seen_jobs:
                continue
            params = json.loads(row["params_json"] or "{}")
            if params.get("session_id") != session_id:
                continue
            # skip export jobs in studio hist
            if row["type"] == "export":
                continue
            progress = json.loads(row["progress_json"] or "{}")
            items.append(
                {
                    "kind": "attempt",
                    "id": row["id"],
                    "job_id": row["id"],
                    "status": row["status"],
                    "job_type": row["type"],
                    "seed": row["seed"],
                    "workflow_id": row["workflow_id"],
                    "prompt": params.get("prompt"),
                    "negative": params.get("negative"),
                    "wizard": params.get("wizard"),
                    "tune": params.get("tune"),
                    "loras": params.get("loras"),
                    "control": params.get("control"),
                    "error_code": row["error_code"],
                    "error_detail": progress.get("detail"),
                    "created_at": row["created_at"],
                    "is_current": False,
                    "path_missing": True,
                    "asset": None,
                }
            )

        items.sort(key=lambda x: x.get("created_at") or "", reverse=True)
        return items[:limit]
    finally:
        conn.close()


def list_session_versions(session_id: str, limit: int = 100) -> list[dict[str, Any]]:
    """Assets for session that come from successful jobs only (可设为主图)."""
    conn = connect()
    try:
        rows = execute(
            conn,
            "SELECT a.id, a.job_id, a.session_id, a.path, a.w, a.h, a.sha256, a.created_at, "
            "j.type AS job_type, j.status AS job_status, j.seed, j.workflow_id, j.params_json "
            "FROM assets a "
            "LEFT JOIN jobs j ON j.id = a.job_id "
            "WHERE a.session_id = ? "
            "ORDER BY a.created_at ASC LIMIT ?",
            (session_id, limit),
        ).fetchall()
        current = get_current_asset_id(session_id)
        out: list[dict[str, Any]] = []
        for i, row in enumerate(rows):
            status = row["job_status"] or "success"
            # 仅成功任务可设主图；无 job 的旧资产视为可设
            can_set = status == "success" or row["job_id"] is None
            params = json.loads(row["params_json"] or "{}") if row["params_json"] else {}
            out.append(
                {
                    "index": i,
                    "label": f"v{i}",
                    "asset": {
                        "id": row["id"],
                        "job_id": row["job_id"],
                        "session_id": row["session_id"],
                        "path": row["path"],
                        "w": row["w"],
                        "h": row["h"],
                        "sha256": row["sha256"],
                        "created_at": row["created_at"],
                    },
                    "job_type": row["job_type"] or "unknown",
                    "job_status": status,
                    "seed": row["seed"],
                    "workflow_id": row["workflow_id"],
                    "prompt": params.get("prompt"),
                    "is_current": row["id"] == current,
                    "can_set_current": can_set,
                }
            )
        return out
    finally:
        conn.close()


def set_current_asset_checked(session_id: str, asset_id: str) -> dict[str, Any]:
    """Set current only if asset exists and originates from a successful job."""
    asset = get_asset(asset_id)
    if not asset:
        return {"ok": False, "code": "NOT_FOUND", "message": "资产不存在"}
    if asset.get("session_id") and asset["session_id"] != session_id:
        return {"ok": False, "code": "SESSION_MISMATCH", "message": "资产不属于该会话"}
    if asset.get("job_id"):
        job = get_job(str(asset["job_id"]))
        if job and job.get("status") != "success":
            return {
                "ok": False,
                "code": "FAILED_VERSION",
                "message": "失败任务不可设为主图",
            }
    set_current_asset(session_id, asset_id)
    return {"ok": True, "current_asset_id": asset_id, "asset": get_asset(asset_id)}


def _row_to_job(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "type": row["type"],
        "status": row["status"],
        "workflow_id": row["workflow_id"],
        "workflow_hash": row["workflow_hash"],
        "seed": row["seed"],
        "params": json.loads(row["params_json"] or "{}"),
        "progress": json.loads(row["progress_json"] or "{}"),
        "error_code": row["error_code"],
        "created_at": row["created_at"],
        "finished_at": row["finished_at"],
    }
