"""Settings persistence in SQLite."""

from __future__ import annotations

import json
from typing import Any

from app.db.connection import connect, execute

DEFAULTS: dict[str, Any] = {
    # ComfyUI Desktop 默认 --port 8000（经典源码版多为 8188）
    "comfy_base_url": "http://127.0.0.1:8000",
    "library_root": "",  # empty → use default data root
    "prompt_expand_enabled": False,
    "llm_api_key": "",
    "theme": "light",
    "comfy_last_test_ok": None,
    "comfy_last_test_at": None,
    "comfy_last_test_detail": "",
    "active_workflow_id": "txt2img_v1",
    "default_checkpoint": "",
    "prepress_cmyk_profile": "iso_coated_v2",
    "prepress_cmyk_custom_path": "",
    "prompt_input_mode": "both",
    "last_session_id": "",
    "comfy_models_root": "",
    "modelscope_endpoint": "https://www.modelscope.cn",
}


def get_all() -> dict[str, Any]:
    conn = connect()
    try:
        rows = execute(conn, "SELECT key, value_json FROM settings").fetchall()
        data = dict(DEFAULTS)
        for row in rows:
            data[row["key"]] = json.loads(row["value_json"])
        return data
    finally:
        conn.close()


def get_value(key: str) -> Any:
    return get_all().get(key, DEFAULTS.get(key))


def put_many(patch: dict[str, Any]) -> dict[str, Any]:
    conn = connect()
    try:
        for key, value in patch.items():
            execute(
                conn,
                "INSERT INTO settings (key, value_json) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json",
                (key, json.dumps(value, ensure_ascii=False)),
            )
        conn.commit()
    finally:
        conn.close()
    return get_all()
