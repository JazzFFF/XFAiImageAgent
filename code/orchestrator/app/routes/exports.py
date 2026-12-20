"""Export history API."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.export.prepress import list_cmyk_profile_options, print_spec_with_bleed
from app.queue import job_store

router = APIRouter(tags=["exports"])


@router.get("/exports")
def list_exports(project_id: str | None = None, limit: int = 50) -> dict[str, Any]:
    items = job_store.list_exports(project_id=project_id, limit=min(limit, 100))
    return {"ok": True, "items": items}


@router.get("/exports/cmyk-profiles")
def cmyk_profiles(custom_path: str | None = None) -> dict[str, Any]:
    from app import settings_store

    settings = settings_store.get_all()
    path = custom_path if custom_path is not None else str(settings.get("prepress_cmyk_custom_path") or "")
    profiles = list_cmyk_profile_options(path)
    active = str(settings.get("prepress_cmyk_profile") or "iso_coated_v2")
    return {"ok": True, "profiles": profiles, "active_profile_id": active}


@router.get("/exports/print-preview")
def print_preview(
    template: str = "A4_portrait",
    width_mm: float | None = None,
    height_mm: float | None = None,
    dpi: int = 300,
    bleed_mm: float = 3.0,
    cmyk_profile: str | None = None,
    cmyk_custom_path: str | None = None,
) -> dict[str, Any]:
    from app import settings_store

    settings = settings_store.get_all()
    profile_id = cmyk_profile or str(settings.get("prepress_cmyk_profile") or "iso_coated_v2")
    custom = (
        cmyk_custom_path
        if cmyk_custom_path is not None
        else str(settings.get("prepress_cmyk_custom_path") or "")
    )
    try:
        spec = print_spec_with_bleed(
            template=template,
            width_mm=width_mm,
            height_mm=height_mm,
            dpi=dpi,
            bleed_mm=bleed_mm,
            cmyk_profile_id=profile_id,
            cmyk_custom_path=custom,
        )
    except ValueError as exc:
        return {"ok": False, "error": {"code": "PRINT_SPEC", "message": str(exc)}}
    except FileNotFoundError as exc:
        return {"ok": False, "error": {"code": "PREPRESS_ICC", "message": str(exc)}}
    return {"ok": True, "spec": spec}
