"""Verify TR-CHAT-HIST P0: last_session, attempts, wizard snapshot."""

from __future__ import annotations

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import settings_store  # noqa: E402
from app.db.migrate import migrate  # noqa: E402
from app.db.connection import connect, execute  # noqa: E402
from app.fs.paths import get_data_root  # noqa: E402
from app.queue import job_store  # noqa: E402


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def main() -> int:
    migrate()
    errors: list[str] = []

    pid = "hist_verify_proj"
    root_path = str(get_data_root() / "projects" / pid)
    conn = connect()
    try:
        execute(
            conn,
            "INSERT OR IGNORE INTO projects (id, name, root_path, created_at) VALUES (?, ?, ?, ?)",
            (pid, "hist-verify", root_path, _now()),
        )
        conn.commit()
    finally:
        conn.close()

    sid = uuid.uuid4().hex
    conn = connect()
    try:
        execute(
            conn,
            "INSERT INTO sessions (id, project_id, created_at) VALUES (?, ?, ?)",
            (sid, pid, _now()),
        )
        conn.commit()
    finally:
        conn.close()
    settings_store.put_many({"last_session_id": sid})
    if settings_store.get_value("last_session_id") != sid:
        errors.append("last_session_id not persisted")

    sessions = job_store.list_sessions(project_id=pid, limit=10)
    if not any(s["id"] == sid for s in sessions):
        errors.append("list_sessions missing new session")

    wizard = {
        "subject": "红苹果",
        "style": "写实摄影",
        "composition": "近景特写",
        "lighting": "自然光",
        "color_mood": "暖色",
        "purpose": "通用",
        "extra": "",
    }
    job = job_store.create_job(
        job_type="txt2img",
        workflow_id="txt2img_v1",
        workflow_hash="deadbeef",
        seed=42,
        params={
            "session_id": sid,
            "project_id": pid,
            "prompt": "a red apple on a wooden table",
            "negative": "text, watermark",
            "wizard": wizard,
        },
    )
    job_store.update_job(
        job["id"],
        status="failed",
        error_code="COMFY_TEST_FAIL",
        progress={"detail": "verify forced fail"},
        finished=True,
    )

    attempts = job_store.list_session_attempts(sid, limit=20)
    failed = [a for a in attempts if a.get("status") == "failed"]
    if not failed:
        errors.append("failed attempt not in list_session_attempts")
    elif not failed[0].get("wizard") or failed[0]["wizard"].get("subject") != "红苹果":
        errors.append("wizard snapshot missing on failed attempt")

    aid = uuid.uuid4().hex
    assets_dir = get_data_root() / "projects" / pid / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    img = assets_dir / f"{aid}.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)

    ok_job = job_store.create_job(
        job_type="txt2img",
        workflow_id="txt2img_v1",
        workflow_hash="cafebabe",
        seed=7,
        params={
            "session_id": sid,
            "project_id": pid,
            "prompt": "success apple",
            "wizard": wizard,
        },
    )
    job_store.update_job(
        ok_job["id"],
        status="success",
        progress={"phase": "done"},
        finished=True,
    )
    conn = connect()
    try:
        execute(
            conn,
            "INSERT INTO assets (id, job_id, session_id, path, w, h, sha256, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (aid, ok_job["id"], sid, str(img), 64, 64, "abc", _now()),
        )
        conn.commit()
    finally:
        conn.close()
    job_store.set_current_asset(sid, aid)

    attempts2 = job_store.list_session_attempts(sid, limit=20)
    kinds = {a["kind"] for a in attempts2}
    if "asset" not in kinds:
        errors.append("success asset missing from attempts")
    if not any(a["status"] == "failed" for a in attempts2):
        errors.append("failed still missing after success insert")

    if not job_store.get_session(sid):
        errors.append("get_session failed")

    if errors:
        print("FAIL CAP-CHAT-HIST")
        for e in errors:
            print(" -", e)
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "cap": "CAP-CHAT-HIST",
                "session_id": sid,
                "attempts": len(attempts2),
                "last_session_id": settings_store.get_value("last_session_id"),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
