"""Sessions / messages / current asset / history attempts."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app import settings_store
from app.chat.expand import maybe_expand
from app.db.connection import connect, execute
from app.queue import job_store

router = APIRouter(tags=["sessions"])


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


class CreateSession(BaseModel):
    project_id: str = Field(min_length=1)


class PostMessage(BaseModel):
    text: str = Field(min_length=1)
    role: str = "user"


def _touch_last_session(session_id: str) -> None:
    settings_store.put_many({"last_session_id": session_id})


@router.get("/sessions")
def list_sessions(project_id: str | None = None, limit: int = 30) -> dict[str, Any]:
    items = job_store.list_sessions(project_id=project_id, limit=min(limit, 100))
    return {"ok": True, "items": items, "count": len(items)}


@router.post("/sessions")
def create_session(body: CreateSession) -> dict[str, Any]:
    sid = uuid.uuid4().hex
    conn = connect()
    try:
        execute(
            conn,
            "INSERT INTO sessions (id, project_id, created_at) VALUES (?, ?, ?)",
            (sid, body.project_id, _now()),
        )
        conn.commit()
    finally:
        conn.close()
    _touch_last_session(sid)
    return {"ok": True, "session": {"id": sid, "project_id": body.project_id}}


@router.get("/sessions/{session_id}")
def get_session(session_id: str) -> dict[str, Any]:
    sess = job_store.get_session(session_id)
    if not sess:
        return {"ok": False, "error": {"code": "NOT_FOUND", "message": "会话不存在"}}
    aid = job_store.get_current_asset_id(session_id)
    asset = job_store.get_asset(aid) if aid else None
    attempts = job_store.list_session_attempts(session_id, limit=40)
    return {
        "ok": True,
        "session": sess,
        "current_asset_id": aid,
        "asset": asset,
        "attempts": attempts,
    }


@router.post("/sessions/{session_id}/open")
def open_session(session_id: str) -> dict[str, Any]:
    """Mark session as last opened (续作)."""
    sess = job_store.get_session(session_id)
    if not sess:
        return {"ok": False, "error": {"code": "NOT_FOUND", "message": "会话不存在"}}
    _touch_last_session(session_id)
    aid = job_store.get_current_asset_id(session_id)
    asset = job_store.get_asset(aid) if aid else None
    return {"ok": True, "session": sess, "current_asset_id": aid, "asset": asset}


@router.get("/sessions/{session_id}/attempts")
def list_attempts(session_id: str, limit: int = 50) -> dict[str, Any]:
    sess = job_store.get_session(session_id)
    if not sess:
        return {"ok": False, "error": {"code": "NOT_FOUND", "message": "会话不存在"}}
    items = job_store.list_session_attempts(session_id, limit=min(limit, 100))
    return {"ok": True, "items": items, "count": len(items)}


@router.get("/sessions/{session_id}/messages")
def list_messages(session_id: str) -> dict[str, Any]:
    conn = connect()
    try:
        rows = execute(
            conn,
            "SELECT id, session_id, role, text, job_id, created_at FROM messages "
            "WHERE session_id = ? ORDER BY created_at ASC LIMIT 200",
            (session_id,),
        ).fetchall()
        return {"ok": True, "items": [dict(r) for r in rows]}
    finally:
        conn.close()


@router.post("/sessions/{session_id}/messages")
def add_message(session_id: str, body: PostMessage) -> dict[str, Any]:
    text = body.text.strip()
    if not text:
        return {"ok": False, "error": {"code": "EMPTY_PROMPT", "message": "提示词不能为空"}}
    mid = uuid.uuid4().hex
    conn = connect()
    try:
        execute(
            conn,
            "INSERT INTO messages (id, session_id, role, text, job_id, created_at) "
            "VALUES (?, ?, ?, ?, NULL, ?)",
            (mid, session_id, body.role, text, _now()),
        )
        conn.commit()
    finally:
        conn.close()
    return {
        "ok": True,
        "message": {"id": mid, "session_id": session_id, "role": body.role, "text": text},
    }


@router.get("/sessions/{session_id}/current")
def current_state(session_id: str) -> dict[str, Any]:
    aid = job_store.get_current_asset_id(session_id)
    asset = job_store.get_asset(aid) if aid else None
    return {"ok": True, "current_asset_id": aid, "asset": asset}


@router.get("/sessions/{session_id}/versions")
def list_versions(session_id: str) -> dict[str, Any]:
    items = job_store.list_session_versions(session_id)
    return {"ok": True, "items": items, "count": len(items)}


@router.post("/sessions/{session_id}/expand-preview")
def expand_preview(session_id: str, body: PostMessage) -> dict[str, Any]:
    result = maybe_expand(body.text)
    return {"ok": True, "session_id": session_id, **result}
