"""Asset file serving + set current + mask upload."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.fs.paths import ensure_project_layout
from app.queue import job_store

router = APIRouter(tags=["assets"])


class SetCurrentBody(BaseModel):
    session_id: str


@router.get("/assets/{asset_id}/file")
def asset_file(asset_id: str) -> FileResponse:
    asset = job_store.get_asset(asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="资产不存在")
    path = Path(asset["path"])
    if not path.is_file():
        raise HTTPException(status_code=404, detail="文件丢失")
    return FileResponse(path, media_type="image/png", filename=path.name)


@router.post("/assets/{asset_id}/set-current")
def set_current(asset_id: str, body: SetCurrentBody) -> dict:
    result = job_store.set_current_asset_checked(body.session_id, asset_id)
    if not result.get("ok"):
        return {
            "ok": False,
            "error": {
                "code": result.get("code") or "SET_CURRENT_FAILED",
                "message": result.get("message") or "无法设为主图",
            },
        }
    return result


@router.post("/masks")
async def upload_mask(
    project_id: str = Form(...),
    session_id: str = Form(...),
    file: UploadFile = File(...),
) -> dict:
    """Store painted mask under project masks/; white=repaint region."""
    raw = await file.read()
    if not raw:
        return {"ok": False, "error": {"code": "MASK_REQUIRED", "message": "蒙版为空"}}
    mid = uuid.uuid4().hex
    root = ensure_project_layout(project_id)
    path = root / "masks" / f"{mid}.png"
    path.write_bytes(raw)
    return {
        "ok": True,
        "mask_id": mid,
        "session_id": session_id,
        "path": str(path),
        "bytes": len(raw),
    }


@router.post("/refs")
async def upload_ref(
    project_id: str = Form(...),
    session_id: str = Form(...),
    file: UploadFile = File(...),
) -> dict:
    """Store control-net reference image under project refs/."""
    raw = await file.read()
    if not raw:
        return {"ok": False, "error": {"code": "REF_REQUIRED", "message": "参考图为空"}}
    rid = uuid.uuid4().hex
    root = ensure_project_layout(project_id)
    # keep extension if possible
    suffix = Path(file.filename or "ref.png").suffix.lower() or ".png"
    if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
        suffix = ".png"
    path = root / "refs" / f"{rid}{suffix}"
    path.write_bytes(raw)
    return {
        "ok": True,
        "ref_id": rid,
        "session_id": session_id,
        "path": str(path),
        "bytes": len(raw),
    }


@router.get("/refs/{ref_id}/file")
def ref_file(ref_id: str, project_id: str) -> FileResponse:
    root = ensure_project_layout(project_id)
    matches = list((root / "refs").glob(f"{ref_id}.*"))
    if not matches:
        raise HTTPException(status_code=404, detail="参考图不存在")
    path = matches[0]
    return FileResponse(path, media_type="image/png", filename=path.name)
