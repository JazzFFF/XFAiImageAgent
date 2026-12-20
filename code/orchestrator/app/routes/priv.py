"""Privatization HTTP routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.priv.health import run_health, write_env_export

router = APIRouter(tags=["priv"])


@router.post("/priv/env-export")
async def env_export() -> dict[str, Any]:
    payload = await run_health()
    path = write_env_export(payload)
    return {
        "ok": True,
        "path": str(path),
        "checked_at": payload.get("checked_at"),
        "overall_ok": payload.get("overall_ok"),
    }
