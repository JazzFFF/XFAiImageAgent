"""Models inventory / download / import HTTP API (W-Tune-2)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, File, UploadFile
from pydantic import BaseModel, Field

from app import settings_store
from app.comfy import client as comfy
from app.modelhub import download as dl
from app.modelhub import import_pack
from app.modelhub.inventory import INVENTORY_FOLDERS, build_recommended, summarize_gaps

router = APIRouter(tags=["models"])


class DownloadBody(BaseModel):
    recommended_id: str = Field(min_length=1)


class ImportDirBody(BaseModel):
    source_dir: str = Field(min_length=1)


@router.get("/models/loras")
async def list_loras() -> dict[str, Any]:
    settings = settings_store.get_all()
    base = str(settings.get("comfy_base_url") or "")
    if not base:
        return {"ok": True, "items": [], "detail": "未配置 Comfy 地址"}
    try:
        items = await comfy.list_models(base, "loras")
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": {"code": "COMFY_ERROR", "message": str(exc)}}
    return {"ok": True, "items": items, "count": len(items)}


@router.get("/models/controlnets")
async def list_controlnets(hint: str | None = None) -> dict[str, Any]:
    """List controlnet weights; optional filename hint filter (e.g. openpose)."""
    settings = settings_store.get_all()
    base = str(settings.get("comfy_base_url") or "")
    if not base:
        return {"ok": True, "items": [], "detail": "未配置 Comfy 地址"}
    try:
        items = await comfy.list_models(base, "controlnet")
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": {"code": "COMFY_ERROR", "message": str(exc)}}
    needle = (hint or "").strip().lower()
    if needle:
        items = [n for n in items if needle in n.lower()]
    return {"ok": True, "items": items, "count": len(items), "hint": needle or None}


@router.get("/models/ipadapters")
async def list_ipadapters() -> dict[str, Any]:
    settings = settings_store.get_all()
    base = str(settings.get("comfy_base_url") or "")
    if not base:
        return {"ok": True, "items": [], "detail": "未配置 Comfy 地址"}
    try:
        items = await comfy.list_models(base, "ipadapter")
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": {"code": "COMFY_ERROR", "message": str(exc)}}
    return {"ok": True, "items": items, "count": len(items)}


@router.get("/models/clip-visions")
async def list_clip_visions() -> dict[str, Any]:
    settings = settings_store.get_all()
    base = str(settings.get("comfy_base_url") or "")
    if not base:
        return {"ok": True, "items": [], "detail": "未配置 Comfy 地址"}
    try:
        items = await comfy.list_models(base, "clip_vision")
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": {"code": "COMFY_ERROR", "message": str(exc)}}
    return {"ok": True, "items": items, "count": len(items)}


@router.get("/models/inventory")
async def models_inventory() -> dict[str, Any]:
    settings = settings_store.get_all()
    base = str(settings.get("comfy_base_url") or "")
    models_root = str(settings.get("comfy_models_root") or "").strip() or None

    folders: dict[str, list[str]] = {}
    comfy_ok = True
    comfy_detail = ""
    if not base:
        comfy_ok = False
        comfy_detail = "未配置 Comfy 地址"
    else:
        probe = await comfy.test_connection(base)
        if not probe.get("ok"):
            comfy_ok = False
            comfy_detail = str(probe.get("detail") or "Comfy 不可达")
        else:
            for folder in INVENTORY_FOLDERS:
                try:
                    folders[folder] = await comfy.list_models(base, folder)
                except Exception:  # noqa: BLE001
                    folders[folder] = []

    recommended = build_recommended(folders, models_root=models_root)
    gaps = summarize_gaps(recommended)
    # checkpoint presence from live folder even if recommend hint misses
    if folders.get("checkpoints"):
        gaps["has_any_checkpoint"] = True

    return {
        "ok": True,
        "comfy_ok": comfy_ok,
        "comfy_detail": comfy_detail,
        "comfy_models_root": models_root or "",
        "folders": folders,
        "recommended": recommended,
        "gaps": gaps,
        "note": "下载/导入前请配置 comfy_models_root；列表可仅依赖 Comfy API。",
    }


@router.post("/models/download")
def models_download(body: DownloadBody) -> dict[str, Any]:
    return dl.start_download(body.recommended_id)


@router.get("/models/downloads")
def models_downloads(limit: int = 20) -> dict[str, Any]:
    return {"ok": True, "items": dl.list_jobs(limit=min(limit, 50))}


@router.get("/models/downloads/{job_id}")
def models_download_job(job_id: str) -> dict[str, Any]:
    job = dl.get_job(job_id)
    if not job:
        return {"ok": False, "error": {"code": "NOT_FOUND", "message": "下载任务不存在"}}
    return {"ok": True, "job": job}


@router.post("/models/import")
async def models_import_zip(file: UploadFile = File(...)) -> dict[str, Any]:
    raw = await file.read()
    return import_pack.import_from_zip_bytes(raw, filename=file.filename or "pack.zip")


@router.post("/models/import-dir")
def models_import_dir(body: ImportDirBody) -> dict[str, Any]:
    return import_pack.import_from_dir(body.source_dir)
