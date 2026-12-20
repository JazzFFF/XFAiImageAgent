"""Settings HTTP routes."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app import settings_store
from app.comfy.client import list_checkpoints, list_models, test_connection
from app.comfy import workflows as wf
from pathlib import Path

from app.export.prepress import list_cmyk_profile_options

from app.fs.paths import get_data_root, probe_writable
from app.logging_setup import log_event
import logging

router = APIRouter(tags=["settings"])


class SettingsPatch(BaseModel):
    comfy_base_url: str | None = None
    library_root: str | None = None
    prompt_expand_enabled: bool | None = None
    llm_api_key: str | None = None
    theme: str | None = None
    active_workflow_id: str | None = None
    default_checkpoint: str | None = None
    prepress_cmyk_profile: str | None = None
    prepress_cmyk_custom_path: str | None = None
    prompt_input_mode: str | None = None
    last_session_id: str | None = None
    comfy_models_root: str | None = None
    modelscope_endpoint: str | None = None


class ComfyTestBody(BaseModel):
    base_url: str | None = Field(default=None)


def _public_settings(raw: dict[str, Any]) -> dict[str, Any]:
    out = dict(raw)
    key = out.get("llm_api_key") or ""
    if isinstance(key, str) and len(key) > 4:
        out["llm_api_key_masked"] = "•" * 12 + key[-4:]
    else:
        out["llm_api_key_masked"] = ""
    out.pop("llm_api_key", None)
    if not out.get("library_root"):
        out["library_root_effective"] = str(get_data_root())
    else:
        out["library_root_effective"] = out["library_root"]
    # workflow pin summary
    wid = out.get("active_workflow_id") or "txt2img_v1"
    try:
        pin = wf.load_pin(wid)
        out["active_workflow"] = {
            "id": pin["workflow_id"],
            "hash": pin["hash"][:12] + "..." + pin["hash"][-4:],
            "path": pin["path"],
        }
    except FileNotFoundError as exc:
        out["active_workflow"] = {"id": wid, "error": str(exc)}
    custom = str(out.get("prepress_cmyk_custom_path") or "")
    out["prepress_cmyk_profiles"] = list_cmyk_profile_options(custom)
    return out


@router.get("/settings")
def get_settings() -> dict[str, Any]:
    return {"ok": True, "settings": _public_settings(settings_store.get_all())}


@router.put("/settings")
def put_settings(body: SettingsPatch) -> dict[str, Any]:
    patch = {k: v for k, v in body.model_dump().items() if v is not None}
    # CAP-PRIV-05：库根无权限 → 中文提示，不静默成功
    if "library_root" in patch:
        raw = patch["library_root"]
        if isinstance(raw, str) and raw.strip():
            target = Path(raw.strip())
            ok, detail = probe_writable(target)
            if not ok:
                return {
                    "ok": False,
                    "error": {"code": "PATH_PERMISSION", "message": detail},
                }
    if "active_workflow_id" in patch:
        wid = str(patch["active_workflow_id"])
        try:
            from app.comfy.workflows import assert_kind

            assert_kind(wid, "txt2img")
        except FileNotFoundError as exc:
            return {"ok": False, "error": {"code": "WORKFLOW_MISSING", "message": str(exc)}}
        except ValueError as exc:
            return {"ok": False, "error": {"code": "WORKFLOW_KIND", "message": str(exc)}}
    updated = settings_store.put_many(patch)
    log_event(logging.INFO, "settings updated keys=%s" % list(patch.keys()), code="SETTINGS_PUT")
    return {"ok": True, "settings": _public_settings(updated)}


@router.post("/settings/comfy/test")
async def comfy_test(body: ComfyTestBody | None = None) -> dict[str, Any]:
    current = settings_store.get_all()
    base = (body.base_url if body and body.base_url else None) or current.get(
        "comfy_base_url", "http://127.0.0.1:8188"
    )
    result = await test_connection(str(base))
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")
    settings_store.put_many(
        {
            "comfy_base_url": str(base),
            "comfy_last_test_ok": bool(result.get("ok")),
            "comfy_last_test_at": now,
            "comfy_last_test_detail": result.get("detail", ""),
        }
    )
    if result.get("ok"):
        log_event(logging.INFO, result.get("detail", "ok"), code="COMFY_TEST_OK")
        return {"ok": True, "detail": result.get("detail"), "tested_at": now}
    log_event(logging.WARNING, result.get("detail", "fail"), code=str(result.get("code", "COMFY_DOWN")))
    return {
        "ok": False,
        "error": {
            "code": result.get("code", "COMFY_DOWN"),
            "message": result.get("detail", "测通失败"),
        },
        "tested_at": now,
    }


@router.get("/settings/comfy/catalog")
async def comfy_catalog() -> dict[str, Any]:
    """List pinned workflows + Comfy model folders for UI pickers."""
    current = settings_store.get_all()
    base = str(current.get("comfy_base_url") or "http://127.0.0.1:8000")
    checkpoints = await list_checkpoints(base)
    diffusion_models = await list_models(base, "diffusion_models")
    text_encoders = await list_models(base, "text_encoders")
    vaes = await list_models(base, "vae")
    workflows = wf.list_pins(generation_only=True)
    return {
        "ok": True,
        "workflows": workflows,
        "models": {
            "checkpoints": checkpoints,
            "diffusion_models": diffusion_models,
            "text_encoders": text_encoders,
            "vae": vaes,
        },
    }
