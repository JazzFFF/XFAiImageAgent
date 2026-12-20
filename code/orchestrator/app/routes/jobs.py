"""Jobs HTTP API — async submit (returns job_id immediately)."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.comfy.workflows import assert_kind, load_pin
from app.comfy.tune import merge_tune_into_params, normalize_tune
from app.comfy.lora_graph import normalize_loras
from app.comfy.control_graph import (
    SUPPORTED_CONTROL_TYPES,
    control_missing_message,
    normalize_control,
)
from app.fs.paths import ensure_project_layout
from app.queue import job_store
from app import settings_store

router = APIRouter(tags=["jobs"])

# D-Comm / T-COMM-01：提示词上限，防巨包
PROMPT_MAX_CHARS = 4000


def _check_prompt(prompt: str) -> dict[str, Any] | None:
    text = prompt.strip()
    if not text:
        return {"ok": False, "error": {"code": "EMPTY_PROMPT", "message": "提示词不能为空"}}
    if len(text) > PROMPT_MAX_CHARS:
        return {
            "ok": False,
            "error": {
                "code": "PROMPT_TOO_LONG",
                "message": f"提示词过长（>{PROMPT_MAX_CHARS} 字），请缩短后重试",
            },
        }
    return None


class Txt2ImgBody(BaseModel):
    session_id: str
    project_id: str
    prompt: str = Field(min_length=1)
    negative: str | None = None
    seed: int | None = None
    client_request_id: str | None = None
    width: int = 512
    height: int = 512
    steps: int = 20
    ckpt_name: str | None = None
    workflow_id: str = "txt2img_v1"
    wizard: dict[str, Any] | None = None
    tune: dict[str, Any] | None = None
    loras: list[dict[str, Any]] | None = None
    control: dict[str, Any] | None = None
    ref_id: str | None = None


class Img2ImgBody(BaseModel):
    session_id: str
    project_id: str
    prompt: str = Field(min_length=1)
    negative: str | None = None
    seed: int | None = None
    client_request_id: str | None = None
    source_asset_id: str | None = None
    denoise: float = 0.65
    steps: int = 20
    ckpt_name: str | None = None
    workflow_id: str = "img2img_v1"
    wizard: dict[str, Any] | None = None
    tune: dict[str, Any] | None = None
    loras: list[dict[str, Any]] | None = None
    control: dict[str, Any] | None = None
    ref_id: str | None = None


class InpaintBody(BaseModel):
    session_id: str
    project_id: str
    prompt: str = Field(min_length=1)
    negative: str | None = None
    seed: int | None = None
    client_request_id: str | None = None
    source_asset_id: str | None = None
    mask_id: str | None = None
    denoise: float = 0.85
    steps: int = 20
    ckpt_name: str | None = None
    workflow_id: str = "inpaint_v1"
    wizard: dict[str, Any] | None = None
    tune: dict[str, Any] | None = None
    loras: list[dict[str, Any]] | None = None
    control: dict[str, Any] | None = None
    ref_id: str | None = None


class RetryBody(BaseModel):
    client_request_id: str | None = None


class ExportBody(BaseModel):
    session_id: str
    project_id: str
    asset_id: str | None = None
    kind: str = Field(pattern="^(4k|print)$")
    client_request_id: str | None = None
    long_edge: int = 3840
    template: str = "A4_portrait"
    width_mm: float | None = None
    height_mm: float | None = None
    dpi: int = 300
    bleed_mm: float = 3.0
    cmyk_profile: str | None = None
    workflow_id: str = "export_local_v1"


def _resolve_source(session_id: str, source_asset_id: str | None) -> dict[str, Any]:
    aid = source_asset_id or job_store.get_current_asset_id(session_id)
    if not aid:
        return {"ok": False, "error": {"code": "NO_ASSET", "message": "无主资产，请先文生图"}}
    asset = job_store.get_asset(aid)
    if not asset or not Path(asset["path"]).is_file():
        return {"ok": False, "error": {"code": "NO_ASSET", "message": "主资产文件不存在"}}
    return {"ok": True, "asset": asset}


def _idempotent(client_request_id: str | None) -> dict[str, Any] | None:
    if not client_request_id:
        return None
    existing = job_store.find_by_client_request_id(client_request_id)
    if existing:
        return {"ok": True, "job_id": existing["id"], "idempotent": True}
    return None


def _attach_control(
    params: dict[str, Any],
    *,
    control_raw: dict[str, Any] | None,
    ref_id: str | None,
    job_type: str,
) -> dict[str, Any] | None:
    """Mutate params with control; return error dict if invalid."""
    ctrl = normalize_control(control_raw)
    if not ctrl:
        return None
    ctype = str(ctrl.get("type") or "")
    if ctype not in SUPPORTED_CONTROL_TYPES:
        return {
            "ok": False,
            "error": {
                "code": "CONTROL_UNSUPPORTED",
                "message": (
                    "本波次仅支持姿势/线稿/草图/深度/参考像"
                    f"（openpose/canny/scribble/depth/ipadapter），收到：{ctype}"
                ),
            },
        }
    if job_type == "inpaint":
        return {
            "ok": False,
            "error": {
                "code": "CONTROL_UNSUPPORTED",
                "message": "局部重绘本波次暂不支持结构控制，请关闭结构控制后再试",
            },
        }
    rid = (ref_id or ctrl.get("ref_id") or "").strip()
    if not rid:
        err = control_missing_message(kind="REF_REQUIRED", control_type=ctype)
        return {"ok": False, "error": err}
    root = ensure_project_layout(str(params["project_id"]))
    matches = list((root / "refs").glob(f"{rid}.*"))
    if not matches:
        return {
            "ok": False,
            "error": {"code": "REF_REQUIRED", "message": "参考图文件不存在，请重新上传"},
        }
    ctrl["ref_id"] = rid
    ctrl["ref_path"] = str(matches[0])
    params["control"] = ctrl
    params["ref_id"] = rid
    return None


@router.post("/jobs/txt2img")
def create_txt2img(body: Txt2ImgBody) -> dict[str, Any]:
    bad = _check_prompt(body.prompt)
    if bad:
        return bad
    prompt = body.prompt.strip()

    hit = _idempotent(body.client_request_id)
    if hit:
        return hit

    try:
        pin = load_pin(body.workflow_id)
        assert_kind(body.workflow_id, "txt2img")
    except FileNotFoundError as exc:
        return {"ok": False, "error": {"code": "WORKFLOW_MISSING", "message": str(exc)}}
    except ValueError as exc:
        return {"ok": False, "error": {"code": "WORKFLOW_KIND", "message": str(exc)}}

    tune = normalize_tune(body.tune)
    seed = body.seed
    if seed is None and "seed" in tune:
        seed = int(tune["seed"])
    if seed is None:
        seed = random.randint(0, 2**31 - 1)
    params: dict[str, Any] = {
        "session_id": body.session_id,
        "project_id": body.project_id,
        "prompt": prompt,
        "negative": body.negative or "text, watermark, low quality",
        "width": body.width,
        "height": body.height,
        "steps": body.steps,
        "ckpt_name": body.ckpt_name,
        "client_request_id": body.client_request_id,
    }
    params = merge_tune_into_params(params, tune)
    loras = normalize_loras(body.loras)
    if loras:
        params["loras"] = loras
    if body.wizard:
        params["wizard"] = body.wizard
    bad_ctrl = _attach_control(
        params, control_raw=body.control, ref_id=body.ref_id, job_type="txt2img"
    )
    if bad_ctrl:
        return bad_ctrl
    job = job_store.create_job(
        job_type="txt2img",
        workflow_id=pin["workflow_id"],
        workflow_hash=pin["hash"],
        seed=seed,
        params=params,
    )
    settings_store.put_many({"last_session_id": body.session_id})
    return {"ok": True, "job_id": job["id"], "seed": seed}


@router.post("/jobs/img2img")
def create_img2img(body: Img2ImgBody) -> dict[str, Any]:
    bad = _check_prompt(body.prompt)
    if bad:
        return bad
    prompt = body.prompt.strip()

    hit = _idempotent(body.client_request_id)
    if hit:
        return hit

    src = _resolve_source(body.session_id, body.source_asset_id)
    if not src.get("ok"):
        return src

    try:
        pin = load_pin(body.workflow_id)
        assert_kind(body.workflow_id, "img2img")
    except FileNotFoundError as exc:
        return {"ok": False, "error": {"code": "WORKFLOW_MISSING", "message": str(exc)}}
    except ValueError as exc:
        return {"ok": False, "error": {"code": "WORKFLOW_KIND", "message": str(exc)}}

    asset = src["asset"]
    tune = normalize_tune(body.tune)
    seed = body.seed
    if seed is None and "seed" in tune:
        seed = int(tune["seed"])
    if seed is None:
        seed = random.randint(0, 2**31 - 1)
    params: dict[str, Any] = {
        "session_id": body.session_id,
        "project_id": body.project_id,
        "prompt": prompt,
        "negative": body.negative or "text, watermark, low quality",
        "steps": body.steps,
        "denoise": body.denoise,
        "ckpt_name": body.ckpt_name,
        "client_request_id": body.client_request_id,
        "source_asset_id": asset["id"],
        "source_path": asset["path"],
    }
    params = merge_tune_into_params(params, tune)
    loras = normalize_loras(body.loras)
    if loras:
        params["loras"] = loras
    if body.wizard:
        params["wizard"] = body.wizard
    bad_ctrl = _attach_control(
        params, control_raw=body.control, ref_id=body.ref_id, job_type="img2img"
    )
    if bad_ctrl:
        return bad_ctrl
    job = job_store.create_job(
        job_type="img2img",
        workflow_id=pin["workflow_id"],
        workflow_hash=pin["hash"],
        seed=seed,
        params=params,
    )
    settings_store.put_many({"last_session_id": body.session_id})
    return {"ok": True, "job_id": job["id"], "seed": seed}


@router.post("/jobs/inpaint")
def create_inpaint(body: InpaintBody) -> dict[str, Any]:
    bad = _check_prompt(body.prompt)
    if bad:
        return bad
    prompt = body.prompt.strip()

    hit = _idempotent(body.client_request_id)
    if hit:
        return hit

    if not body.mask_id:
        return {
            "ok": False,
            "error": {
                "code": "MASK_REQUIRED",
                "message": "局部重绘必须提供蒙版，禁止静默转全局",
            },
        }

    src = _resolve_source(body.session_id, body.source_asset_id)
    if not src.get("ok"):
        return src

    root = ensure_project_layout(body.project_id)
    mask_path = root / "masks" / f"{body.mask_id}.png"
    if not mask_path.is_file():
        return {
            "ok": False,
            "error": {"code": "MASK_REQUIRED", "message": "蒙版文件不存在或为空"},
        }

    try:
        pin = load_pin(body.workflow_id)
        assert_kind(body.workflow_id, "inpaint")
    except FileNotFoundError as exc:
        return {"ok": False, "error": {"code": "WORKFLOW_MISSING", "message": str(exc)}}
    except ValueError as exc:
        return {"ok": False, "error": {"code": "WORKFLOW_KIND", "message": str(exc)}}

    asset = src["asset"]
    tune = normalize_tune(body.tune)
    seed = body.seed
    if seed is None and "seed" in tune:
        seed = int(tune["seed"])
    if seed is None:
        seed = random.randint(0, 2**31 - 1)
    params: dict[str, Any] = {
        "session_id": body.session_id,
        "project_id": body.project_id,
        "prompt": prompt,
        "negative": body.negative or "text, watermark, low quality",
        "steps": body.steps,
        "denoise": body.denoise,
        "ckpt_name": body.ckpt_name,
        "client_request_id": body.client_request_id,
        "source_asset_id": asset["id"],
        "source_path": asset["path"],
        "mask_id": body.mask_id,
        "mask_path": str(mask_path),
    }
    params = merge_tune_into_params(params, tune)
    loras = normalize_loras(body.loras)
    if loras:
        params["loras"] = loras
    if body.wizard:
        params["wizard"] = body.wizard
    bad_ctrl = _attach_control(
        params, control_raw=body.control, ref_id=body.ref_id, job_type="inpaint"
    )
    if bad_ctrl:
        return bad_ctrl
    job = job_store.create_job(
        job_type="inpaint",
        workflow_id=pin["workflow_id"],
        workflow_hash=pin["hash"],
        seed=seed,
        params=params,
    )
    settings_store.put_many({"last_session_id": body.session_id})
    return {"ok": True, "job_id": job["id"], "seed": seed}


@router.get("/jobs")
def list_jobs(limit: int = 50) -> dict[str, Any]:
    return {"ok": True, "items": job_store.list_jobs(limit=min(limit, 100))}


@router.get("/jobs/{job_id}")
def get_job(job_id: str) -> dict[str, Any]:
    job = job_store.get_job(job_id)
    if not job:
        return {"ok": False, "error": {"code": "NOT_FOUND", "message": "任务不存在"}}
    asset = None
    aid = (job.get("params") or {}).get("asset_id")
    if aid:
        asset = job_store.get_asset(str(aid))
    return {"ok": True, "job": job, "asset": asset}


@router.post("/jobs/{job_id}/cancel")
async def cancel_job(job_id: str) -> dict[str, Any]:
    """Cancel pending/running. Running → Comfy interrupt; late results discarded (no success asset)."""
    from app import settings_store
    from app.comfy import client as comfy

    job = job_store.get_job(job_id)
    if not job:
        return {"ok": False, "error": {"code": "NOT_FOUND", "message": "任务不存在"}}
    if job["status"] in ("success", "failed", "cancelled", "interrupted"):
        return {"ok": True, "job": job, "note": "任务已结束"}
    was_running = job["status"] == "running"
    if was_running:
        base = str(settings_store.get_value("comfy_base_url") or "http://127.0.0.1:8000")
        try:
            await comfy.interrupt(base)
        except Exception:  # noqa: BLE001
            pass
    job_store.update_job(
        job_id,
        status="cancelled",
        error_code="CANCELLED",
        finished=True,
        progress={
            "phase": "cancelled",
            "percent": 100,
            "detail": (
                "取消已发；若 Comfy 仍产出结果将丢弃，不写入成功主图"
                if was_running
                else "已从排队移除"
            ),
        },
    )
    return {
        "ok": True,
        "job": job_store.get_job(job_id),
        "note": "取消已发/结果丢弃 · 主资产未因本任务变更",
    }


@router.post("/jobs/cancel-active")
async def cancel_all_active() -> dict[str, Any]:
    """Cancel all pending+running (exit flow)."""
    items = job_store.list_jobs(limit=100)
    cancelled: list[str] = []
    for j in items:
        if j["status"] in ("pending", "running"):
            res = await cancel_job(j["id"])
            if res.get("ok"):
                cancelled.append(j["id"])
    return {"ok": True, "cancelled": cancelled, "count": len(cancelled)}


@router.post("/jobs/export")
def create_export(body: ExportBody) -> dict[str, Any]:
    """Confirm-then-export: preview UI must call this only after user confirms (CAP-EXP-01)."""
    hit = _idempotent(body.client_request_id)
    if hit:
        return hit

    src = _resolve_source(body.session_id, body.asset_id)
    if not src.get("ok"):
        return src

    try:
        pin = load_pin(body.workflow_id)
    except FileNotFoundError as exc:
        return {"ok": False, "error": {"code": "WORKFLOW_MISSING", "message": str(exc)}}

    if body.kind == "print":
        try:
            from app import settings_store
            from app.export.prepress import print_spec_with_bleed

            settings = settings_store.get_all()
            profile_id = body.cmyk_profile or str(settings.get("prepress_cmyk_profile") or "iso_coated_v2")
            custom_path = str(settings.get("prepress_cmyk_custom_path") or "")
            preview = print_spec_with_bleed(
                template=body.template,
                width_mm=body.width_mm,
                height_mm=body.height_mm,
                dpi=body.dpi,
                bleed_mm=body.bleed_mm,
                cmyk_profile_id=profile_id,
                cmyk_custom_path=custom_path,
            )
        except ValueError as exc:
            return {"ok": False, "error": {"code": "PRINT_SPEC", "message": str(exc)}}
        except FileNotFoundError as exc:
            return {"ok": False, "error": {"code": "PREPRESS_ICC", "message": str(exc)}}
    else:
        preview = {"long_edge": body.long_edge}

    asset = src["asset"]
    params = {
        "session_id": body.session_id,
        "project_id": body.project_id,
        "asset_id": asset["id"],
        "kind": body.kind,
        "long_edge": body.long_edge,
        "template": body.template,
        "width_mm": body.width_mm,
        "height_mm": body.height_mm,
        "dpi": body.dpi,
        "bleed_mm": body.bleed_mm,
        "cmyk_profile": body.cmyk_profile,
        "client_request_id": body.client_request_id,
        "preview_spec": preview,
    }
    job = job_store.create_job(
        job_type="export",
        workflow_id=pin["workflow_id"],
        workflow_hash=pin["hash"],
        seed=None,
        params=params,
    )
    return {"ok": True, "job_id": job["id"], "preview_spec": preview}


@router.post("/jobs/{job_id}/retry-seed")
def retry_same_seed(job_id: str, body: RetryBody | None = None) -> dict[str, Any]:
    src = job_store.get_job(job_id)
    if not src or src["status"] != "success":
        return {
            "ok": False,
            "error": {"code": "RETRY_SOURCE", "message": "仅可从成功任务同种子重试"},
        }
    params = dict(src.get("params") or {})
    if body and body.client_request_id:
        params["client_request_id"] = body.client_request_id
    else:
        params.pop("client_request_id", None)
    params.pop("asset_id", None)
    params.pop("prompt_id", None)
    params.pop("sha256", None)
    params.pop("path", None)
    job = job_store.create_job(
        job_type=src.get("type") or "txt2img",
        workflow_id=src.get("workflow_id") or "txt2img_v1",
        workflow_hash=src.get("workflow_hash") or "",
        seed=src.get("seed"),
        params=params,
    )
    return {"ok": True, "job_id": job["id"], "seed": job.get("seed")}
