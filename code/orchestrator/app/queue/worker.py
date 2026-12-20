"""Single-flight async job worker."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
from pathlib import Path
from typing import Any

from PIL import Image

from app import settings_store
from app.comfy import client as comfy
from app.comfy.workflows import (
    graph_engine,
    graph_meta,
    load_pin,
    prepare_img2img_graph,
    prepare_inpaint_graph,
    prepare_txt2img_graph,
    prepare_z_image_txt2img_graph,
)
from app.comfy.control_graph import (
    SUPPORTED_CONTROL_TYPES,
    apply_hint_control,
    control_missing_message,
    control_type_label,
    pick_control_model,
    resolve_apply_node,
    resolve_preprocessor,
)
from app.comfy.ipadapter_graph import (
    apply_ipadapter_control,
    pick_clip_vision,
    pick_ipadapter_model,
    resolve_ipadapter_apply,
    resolve_ipadapter_loader,
)
from app.comfy.ipadapter_graph import CLIP_VISION_LOADER as IPA_CLIP_VISION_LOADER
from app.comfy.lora_graph import normalize_loras
from app.comfy.tune import resolve_sampler_fields
from app.export.prepress import build_print_pack, print_spec_with_bleed
from app.export.upscale import (
    resize_long_edge,
)
from app.fs.paths import ensure_project_layout
from app.logging_setup import log_event
from app.queue import job_store

logger = logging.getLogger("app")

_worker_task: asyncio.Task[None] | None = None
_stop = asyncio.Event()

# SD1.5 pruned emaonly ≈ 4.27GB；小于此阈值视为未下完/损坏
_MIN_CKPT_BYTES = 3_500_000_000


def _checkpoint_looks_complete(ckpt_name: str) -> bool:
    """Best-effort local size check under Comfy data root / common paths."""
    name = ckpt_name.replace("\\", "/").lstrip("/")
    candidates = [
        Path(r"<COMFY_DATA_DIR>\models\checkpoints") / name,
        Path(r"<COMFY_APP_DIR>\models\checkpoints") / name,
    ]
    root = os.environ.get("COMFY_MODELS_ROOT")
    if root:
        candidates.insert(0, Path(root) / "checkpoints" / name)
    for p in candidates:
        try:
            if p.is_file() and p.stat().st_size >= _MIN_CKPT_BYTES:
                return True
        except OSError:
            continue
    if not any(p.exists() for p in candidates):
        return True
    return False


def _pick_model(name: str | None, available: list[str], fallback: str | None) -> str | None:
    if name and name in available:
        return name
    if fallback and fallback in available:
        return fallback
    if name:
        base = name.replace("\\", "/").split("/")[-1]
        for item in available:
            if item == base or item.endswith("/" + base) or item.endswith("\\" + base):
                return item
    return available[0] if available else None


async def _resolve_z_image_models(
    base: str,
    graph: dict[str, Any],
    params: dict[str, Any],
    settings: dict[str, Any],
) -> dict[str, Any]:
    defaults = graph_meta(graph).get("defaults") or {}
    unets = await comfy.list_models(base, "diffusion_models")
    clips = await comfy.list_models(base, "text_encoders")
    vaes = await comfy.list_models(base, "vae")

    unet = _pick_model(
        params.get("unet_name") or settings.get("default_unet"),
        unets,
        str(defaults.get("unet_name") or ""),
    )
    clip = _pick_model(
        params.get("clip_name") or settings.get("default_clip"),
        clips,
        str(defaults.get("clip_name") or ""),
    )
    vae = _pick_model(
        params.get("vae_name") or settings.get("default_vae"),
        vaes,
        str(defaults.get("vae_name") or ""),
    )

    missing: list[str] = []
    if not unet:
        missing.append(f"diffusion_models/{defaults.get('unet_name', '?')}")
    if not clip:
        missing.append(f"text_encoders/{defaults.get('clip_name', '?')}")
    if not vae:
        missing.append(f"vae/{defaults.get('vae_name', '?')}")
    if missing:
        return {
            "error": "Z-Image Turbo 缺少模型：" + "、".join(missing) + "。请按 Comfy 官方文档放入 models/ 目录。"
        }
    return {
        "unet_name": unet,
        "clip_name": clip,
        "vae_name": vae,
        "clip_type": str(defaults.get("clip_type") or "qwen_image"),
    }


async def _resolve_sd15_checkpoint(
    base: str,
    params: dict[str, Any],
    settings: dict[str, Any],
) -> dict[str, Any]:
    ckpts = await comfy.list_checkpoints(base)
    usable = [c for c in ckpts if _checkpoint_looks_complete(c)]
    if not usable:
        code = "MODEL_MISSING" if not ckpts else "MODEL_INCOMPLETE"
        detail = (
            "Comfy checkpoints 目录无模型，请放入完整 .safetensors"
            if not ckpts
            else "检测到 checkpoint 文件不完整（仍在下载或损坏），请等待下完后再试"
        )
        return {"error": detail, "code": code}
    preferred = params.get("ckpt_name") or settings.get("default_checkpoint")
    preferred = str(preferred).strip() if preferred else ""
    ckpt = preferred if preferred and preferred in usable else usable[0]
    return {"ckpt_name": ckpt}


async def start_worker() -> None:
    global _worker_task
    job_store.interrupt_stale_running()
    _stop.clear()
    if _worker_task and not _worker_task.done():
        return
    _worker_task = asyncio.create_task(_loop(), name="xfai-job-worker")
    log_event(logging.INFO, "job worker started", code="WORKER_START")


async def stop_worker() -> None:
    _stop.set()
    if _worker_task:
        try:
            await asyncio.wait_for(_worker_task, timeout=5)
        except (asyncio.TimeoutError, asyncio.CancelledError):
            _worker_task.cancel()


async def _loop() -> None:
    while not _stop.is_set():
        try:
            if job_store.count_running() == 0:
                job = job_store.claim_next_pending()
                if job:
                    await _run_job(job)
        except Exception as exc:  # noqa: BLE001
            logger.exception("worker loop error: %s", exc)
            log_event(logging.ERROR, str(exc), code="WORKER_ERROR")
        try:
            await asyncio.wait_for(_stop.wait(), timeout=0.5)
        except asyncio.TimeoutError:
            pass


async def _run_job(job: dict[str, Any]) -> None:
    jid = job["id"]
    params = job.get("params") or {}
    base = str(settings_store.get_value("comfy_base_url") or "http://127.0.0.1:8000")
    log_event(logging.INFO, f"job start type={job['type']}", code="JOB_START", job_id=jid)

    try:
        jtype = job["type"]
        if jtype == "export":
            await _run_export(job)
            return
        if jtype not in ("txt2img", "img2img", "inpaint"):
            job_store.update_job(
                jid,
                status="failed",
                error_code="UNSUPPORTED_JOB",
                finished=True,
                progress={"phase": "failed", "percent": 100},
            )
            return

        default_wf = {
            "txt2img": "txt2img_v1",
            "img2img": "img2img_v1",
            "inpaint": "inpaint_v1",
        }[jtype]
        pin = load_pin(job.get("workflow_id") or default_wf)
        missing = await comfy.validate_workflow_nodes(base, pin["graph"])
        if missing:
            job_store.update_job(
                jid,
                status="failed",
                error_code="NODE_MISSING",
                finished=True,
                progress={
                    "phase": "failed",
                    "percent": 100,
                    "detail": "缺少节点：" + ", ".join(missing),
                },
            )
            return

        settings = settings_store.get_all()
        engine = graph_engine(pin["graph"])

        seed = int(job.get("seed") or 0)
        prompt = str(params.get("prompt") or "")
        negative = str(params.get("negative") or "text, watermark, low quality")
        steps = int(params.get("steps") or 20)
        cfg, sampler_name, scheduler = resolve_sampler_fields(params)
        loras = normalize_loras(params.get("loras") if isinstance(params.get("loras"), list) else None)
        ckpt = ""
        z_models: dict[str, Any] | None = None

        if engine == "z_image_turbo":
            if loras:
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code="UNSUPPORTED_ENGINE",
                    finished=True,
                    progress={
                        "phase": "failed",
                        "percent": 100,
                        "detail": "Z-Image Turbo 本波次不支持 LoRA；请切换 SD1.5 工作流或清空 LoRA",
                    },
                )
                return
            if jtype != "txt2img":
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code="UNSUPPORTED_ENGINE",
                    finished=True,
                    progress={
                        "phase": "failed",
                        "percent": 100,
                        "detail": "Z-Image Turbo 当前仅支持文生图；改图请切回 SD1.5 工作流",
                    },
                )
                return
            z_models = await _resolve_z_image_models(base, pin["graph"], params, settings)
            if z_models.get("error"):
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code="MODEL_MISSING",
                    finished=True,
                    progress={"phase": "failed", "percent": 100, "detail": z_models["error"]},
                )
                return
            meta_defaults = graph_meta(pin["graph"]).get("defaults") or {}
            steps = int(params.get("steps") or meta_defaults.get("steps") or 9)
            negative = str(params.get("negative") or "")
        else:
            resolved = await _resolve_sd15_checkpoint(base, params, settings)
            if resolved.get("error"):
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code=str(resolved.get("code") or "MODEL_MISSING"),
                    finished=True,
                    progress={"phase": "failed", "percent": 100, "detail": resolved["error"]},
                )
                return
            ckpt = str(resolved["ckpt_name"])

        if jtype == "txt2img":
            if engine == "z_image_turbo" and z_models:
                meta_defaults = graph_meta(pin["graph"]).get("defaults") or {}
                graph = prepare_z_image_txt2img_graph(
                    pin["graph"],
                    prompt=prompt,
                    negative=negative,
                    seed=seed,
                    unet_name=str(z_models["unet_name"]),
                    clip_name=str(z_models["clip_name"]),
                    vae_name=str(z_models["vae_name"]),
                    clip_type=str(z_models.get("clip_type") or "qwen_image"),
                    width=int(params.get("width") or meta_defaults.get("width") or 1024),
                    height=int(params.get("height") or meta_defaults.get("height") or 1024),
                    steps=steps,
                    cfg=cfg,
                    sampler_name=sampler_name,
                    scheduler=scheduler,
                )
            else:
                graph = prepare_txt2img_graph(
                    pin["graph"],
                    prompt=prompt,
                    negative=negative,
                    seed=seed,
                    ckpt_name=ckpt,
                    width=int(params.get("width") or 512),
                    height=int(params.get("height") or 512),
                    steps=steps,
                    cfg=cfg,
                    sampler_name=sampler_name,
                    scheduler=scheduler,
                    loras=loras,
                )
        else:
            source_path = params.get("source_path")
            if not source_path or not Path(str(source_path)).is_file():
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code="NO_ASSET",
                    finished=True,
                    progress={
                        "phase": "failed",
                        "percent": 100,
                        "detail": "缺少主资产底图，无法改图",
                    },
                )
                return
            src_bytes = Path(str(source_path)).read_bytes()
            up = await comfy.upload_image(
                base, filename=f"xfai_src_{jid[:12]}.png", data=src_bytes
            )
            if not up.get("ok"):
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code="UPLOAD_FAIL",
                    finished=True,
                    progress={
                        "phase": "failed",
                        "percent": 100,
                        "detail": up.get("detail") or "上传底图失败",
                    },
                )
                return
            image_name = str(up["name"])

            if jtype == "img2img":
                graph = prepare_img2img_graph(
                    pin["graph"],
                    prompt=prompt,
                    negative=negative,
                    seed=seed,
                    ckpt_name=ckpt,
                    image_name=image_name,
                    denoise=float(params.get("denoise") or 0.65),
                    steps=steps,
                    cfg=cfg,
                    sampler_name=sampler_name,
                    scheduler=scheduler,
                    loras=loras,
                )
            else:
                mask_path = params.get("mask_path")
                if not mask_path or not Path(str(mask_path)).is_file():
                    job_store.update_job(
                        jid,
                        status="failed",
                        error_code="MASK_REQUIRED",
                        finished=True,
                        progress={
                            "phase": "failed",
                            "percent": 100,
                            "detail": "局部重绘必须提供蒙版",
                        },
                    )
                    return
                try:
                    with Image.open(Path(str(mask_path))) as mim:
                        extrema = mim.convert("L").getextrema()
                        if extrema and extrema[1] <= 0:
                            job_store.update_job(
                                jid,
                                status="failed",
                                error_code="MASK_REQUIRED",
                                finished=True,
                                progress={
                                    "phase": "failed",
                                    "percent": 100,
                                    "detail": "蒙版为空，请先涂抹再提交",
                                },
                            )
                            return
                except Exception:  # noqa: BLE001
                    pass
                mask_bytes = Path(str(mask_path)).read_bytes()
                mup = await comfy.upload_image(
                    base, filename=f"xfai_mask_{jid[:12]}.png", data=mask_bytes
                )
                if not mup.get("ok"):
                    job_store.update_job(
                        jid,
                        status="failed",
                        error_code="UPLOAD_FAIL",
                        finished=True,
                        progress={
                            "phase": "failed",
                            "percent": 100,
                            "detail": mup.get("detail") or "上传蒙版失败",
                        },
                    )
                    return
                graph = prepare_inpaint_graph(
                    pin["graph"],
                    prompt=prompt,
                    negative=negative,
                    seed=seed,
                    ckpt_name=ckpt,
                    image_name=image_name,
                    mask_name=str(mup["name"]),
                    denoise=float(params.get("denoise") or 0.85),
                    steps=steps,
                    cfg=cfg,
                    sampler_name=sampler_name,
                    scheduler=scheduler,
                    loras=loras,
                )

        # W-Tune-4a/4b：结构 ControlNet（须在 LoRA 注入之后）
        ctrl = params.get("control") if isinstance(params.get("control"), dict) else None
        if ctrl and ctrl.get("enabled"):
            ctype = str(ctrl.get("type") or "openpose").strip().lower()
            if ctype not in SUPPORTED_CONTROL_TYPES:
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code="CONTROL_UNSUPPORTED",
                    finished=True,
                    progress={
                        "phase": "failed",
                        "percent": 100,
                        "detail": f"不支持的结构控制类型：{ctype}",
                    },
                )
                return
            label = control_type_label(ctype)
            if engine == "z_image_turbo":
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code="UNSUPPORTED_ENGINE",
                    finished=True,
                    progress={
                        "phase": "failed",
                        "percent": 100,
                        "detail": f"Z-Image Turbo 本波次不支持{label}控制；请切 SD1.5 或关闭结构控制",
                    },
                )
                return
            if jtype == "inpaint":
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code="CONTROL_UNSUPPORTED",
                    finished=True,
                    progress={
                        "phase": "failed",
                        "percent": 100,
                        "detail": "局部重绘本波次暂不支持结构控制，请关闭结构控制后再试",
                    },
                )
                return
            ref_path = ctrl.get("ref_path")
            if not ref_path or not Path(str(ref_path)).is_file():
                err = control_missing_message(kind="REF_REQUIRED", control_type=ctype)
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code=err["code"],
                    finished=True,
                    progress={"phase": "failed", "percent": 100, "detail": err["message"]},
                )
                return
            ref_bytes = Path(str(ref_path)).read_bytes()
            rup = await comfy.upload_image(
                base, filename=f"xfai_ref_{jid[:12]}.png", data=ref_bytes
            )
            if not rup.get("ok"):
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code="UPLOAD_FAIL",
                    finished=True,
                    progress={
                        "phase": "failed",
                        "percent": 100,
                        "detail": rup.get("detail") or f"上传{label}参考图失败",
                    },
                )
                return
            object_info = await comfy.get_object_info(base)

            if ctype == "ipadapter":
                apply_cls = resolve_ipadapter_apply(object_info)
                loader_cls = resolve_ipadapter_loader(object_info)
                if (
                    not apply_cls
                    or not loader_cls
                    or IPA_CLIP_VISION_LOADER not in object_info
                ):
                    err = control_missing_message(
                        kind="NODE_MISSING",
                        control_type=ctype,
                        detail=(
                            f"Apply={apply_cls or '无'} · Loader={loader_cls or '无'} · "
                            f"CLIPVision={'有' if IPA_CLIP_VISION_LOADER in object_info else '无'}"
                        ),
                    )
                    job_store.update_job(
                        jid,
                        status="failed",
                        error_code=err["code"],
                        finished=True,
                        progress={"phase": "failed", "percent": 100, "detail": err["message"]},
                    )
                    return
                ipa_list = await comfy.list_models(base, "ipadapter")
                clip_list = await comfy.list_models(base, "clip_vision")
                ipa_name = pick_ipadapter_model(
                    ipa_list, str(ctrl.get("ipadapter_name") or "") or None
                )
                clip_name = pick_clip_vision(
                    clip_list, str(ctrl.get("clip_vision_name") or "") or None
                )
                if not ipa_name or not clip_name:
                    err = control_missing_message(
                        kind="MODEL_MISSING",
                        control_type=ctype,
                        detail=f"ipadapter={ipa_name or '无'} · clip_vision={clip_name or '无'}",
                    )
                    job_store.update_job(
                        jid,
                        status="failed",
                        error_code=err["code"],
                        finished=True,
                        progress={"phase": "failed", "percent": 100, "detail": err["message"]},
                    )
                    return
                try:
                    graph = apply_ipadapter_control(
                        graph,
                        image_name=str(rup["name"]),
                        ipadapter_name=ipa_name,
                        clip_vision_name=clip_name,
                        strength=float(
                            ctrl.get("strength") if ctrl.get("strength") is not None else 0.8
                        ),
                        apply_class=apply_cls,
                        loader_class=loader_cls,
                    )
                except ValueError as exc:
                    job_store.update_job(
                        jid,
                        status="failed",
                        error_code="CONTROL_GRAPH",
                        finished=True,
                        progress={"phase": "failed", "percent": 100, "detail": str(exc)},
                    )
                    return
                job_store.update_job(
                    jid,
                    params_patch={
                        "control": {
                            **ctrl,
                            "type": ctype,
                            "ipadapter_name": ipa_name,
                            "clip_vision_name": clip_name,
                        }
                    },
                )
            else:
                prep = resolve_preprocessor(
                    object_info,
                    str(ctrl.get("preprocessor") or "auto"),
                    control_type=ctype,
                )
                apply_cls = resolve_apply_node(object_info)
                if not prep or not apply_cls or "ControlNetLoader" not in object_info:
                    err = control_missing_message(
                        kind="NODE_MISSING",
                        control_type=ctype,
                        detail=f"探测到预处理器={prep or '无'} · Apply={apply_cls or '无'}",
                    )
                    job_store.update_job(
                        jid,
                        status="failed",
                        error_code=err["code"],
                        finished=True,
                        progress={"phase": "failed", "percent": 100, "detail": err["message"]},
                    )
                    return
                cn_list = await comfy.list_models(base, "controlnet")
                cn_name = pick_control_model(
                    cn_list, ctype, str(ctrl.get("controlnet_name") or "") or None
                )
                if not cn_name:
                    err = control_missing_message(kind="MODEL_MISSING", control_type=ctype)
                    job_store.update_job(
                        jid,
                        status="failed",
                        error_code=err["code"],
                        finished=True,
                        progress={"phase": "failed", "percent": 100, "detail": err["message"]},
                    )
                    return
                try:
                    graph = apply_hint_control(
                        graph,
                        image_name=str(rup["name"]),
                        controlnet_name=cn_name,
                        strength=float(
                            ctrl.get("strength") if ctrl.get("strength") is not None else 1.0
                        ),
                        preprocessor_class=prep,
                        apply_class=apply_cls,
                    )
                except ValueError as exc:
                    job_store.update_job(
                        jid,
                        status="failed",
                        error_code="CONTROL_GRAPH",
                        finished=True,
                        progress={"phase": "failed", "percent": 100, "detail": str(exc)},
                    )
                    return
                job_store.update_job(
                    jid,
                    params_patch={
                        "control": {
                            **ctrl,
                            "type": ctype,
                            "controlnet_name": cn_name,
                            "preprocessor": prep,
                        }
                    },
                )

        queued = await comfy.queue_prompt(base, graph)
        if not queued.get("ok"):
            job_store.update_job(
                jid,
                status="failed",
                error_code=str(queued.get("code") or "COMFY_ERROR"),
                finished=True,
                progress={
                    "phase": "failed",
                    "percent": 100,
                    "detail": queued.get("detail"),
                },
            )
            return

        prompt_id = str(queued["prompt_id"])
        job_store.update_job(
            jid,
            progress={"phase": "running", "percent": 5, "prompt_id": prompt_id},
            params_patch={"prompt_id": prompt_id, "ckpt_name": ckpt},
        )

        hist = None
        for i in range(600):
            if _stop.is_set():
                await comfy.interrupt(base)
                job_store.update_job(
                    jid,
                    status="cancelled",
                    error_code="CANCELLED",
                    finished=True,
                    progress={"phase": "cancelled", "percent": 100},
                )
                return
            hist = await comfy.get_history(base, prompt_id)
            if hist:
                break
            pct = min(90, 5 + i)
            job_store.update_job(
                jid,
                progress={"phase": "running", "percent": pct, "prompt_id": prompt_id},
            )
            await asyncio.sleep(1.0)

        if not hist:
            job_store.update_job(
                jid,
                status="failed",
                error_code="COMFY_TIMEOUT",
                finished=True,
                progress={"phase": "failed", "percent": 100, "detail": "等待 Comfy 结果超时"},
            )
            return

        status_obj = hist.get("status") or {}
        if status_obj.get("status_str") == "error" or status_obj.get("completed") is False:
            msgs = status_obj.get("messages") or []
            detail = str(msgs[-1] if msgs else status_obj)
            job_store.update_job(
                jid,
                status="failed",
                error_code="COMFY_ERROR",
                finished=True,
                progress={"phase": "failed", "percent": 100, "detail": detail[:300]},
            )
            return

        outputs = hist.get("outputs") or {}
        image_meta = None
        for node_out in outputs.values():
            images = node_out.get("images") or []
            if images:
                image_meta = images[0]
                break
        if not image_meta:
            job_store.update_job(
                jid,
                status="failed",
                error_code="NO_IMAGE",
                finished=True,
                progress={"phase": "failed", "percent": 100, "detail": "Comfy 未返回图像"},
            )
            return

        raw = await comfy.download_image(
            base,
            filename=image_meta["filename"],
            subfolder=image_meta.get("subfolder") or "",
            folder_type=image_meta.get("type") or "output",
        )

        # 取消已发：Comfy 可能仍产出图 → 丢弃，不写成功主图
        latest = job_store.get_job(jid)
        if latest and latest.get("status") in ("cancelled", "interrupted"):
            log_event(
                logging.INFO,
                "discard comfy output after cancel",
                code="CANCEL_DISCARD",
                job_id=jid,
            )
            return
        if latest and latest.get("error_code") == "CANCELLED":
            return

        sha = hashlib.sha256(raw).hexdigest()
        project_id = str(params.get("project_id") or "default")
        session_id = params.get("session_id")
        root = ensure_project_layout(project_id)
        out_path = root / "assets" / "raw" / f"{jid}.png"
        out_path.write_bytes(raw)

        # 二次确认：落盘前若已取消则删文件且不绑主资产
        latest2 = job_store.get_job(jid)
        if latest2 and latest2.get("status") in ("cancelled", "interrupted"):
            try:
                out_path.unlink(missing_ok=True)
            except OSError:
                pass
            log_event(
                logging.INFO,
                "discard file after cancel",
                code="CANCEL_DISCARD",
                job_id=jid,
            )
            return

        w = h = None
        try:
            with Image.open(out_path) as im:
                w, h = im.size
        except Exception:  # noqa: BLE001
            pass

        asset_id = job_store.insert_asset(
            job_id=jid,
            session_id=session_id,
            path=str(out_path),
            w=w,
            h=h,
            sha256=sha,
        )
        if session_id:
            job_store.set_current_asset(str(session_id), asset_id)

        job_store.update_job(
            jid,
            status="success",
            finished=True,
            progress={"phase": "done", "percent": 100},
            params_patch={"asset_id": asset_id, "sha256": sha, "path": str(out_path)},
        )
        log_event(
            logging.INFO,
            f"job success asset={asset_id} sha={sha[:12]}",
            code="JOB_OK",
            job_id=jid,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("job failed: %s", exc)
        job_store.update_job(
            jid,
            status="failed",
            error_code="WORKER_EXCEPTION",
            finished=True,
            progress={"phase": "failed", "percent": 100, "detail": str(exc)[:300]},
        )
        log_event(logging.ERROR, str(exc), code="JOB_FAIL", job_id=jid)


async def _run_export(job: dict[str, Any]) -> None:
    """4K / print export — real pixel resample via Pillow Lanczos (PRODUCT)."""
    jid = job["id"]
    params = job.get("params") or {}
    try:
        job_store.update_job(jid, progress={"phase": "running", "percent": 10})
        asset_id = str(params.get("asset_id") or "")
        asset = job_store.get_asset(asset_id) if asset_id else None
        if not asset or not Path(asset["path"]).is_file():
            job_store.update_job(
                jid,
                status="failed",
                error_code="NO_ASSET",
                finished=True,
                progress={"phase": "failed", "percent": 100, "detail": "无主资产可导出"},
            )
            return

        kind = str(params.get("kind") or "4k")
        project_id = str(params.get("project_id") or "default")
        root = ensure_project_layout(project_id)
        export_root = root / "assets" / "exports"
        export_root.mkdir(parents=True, exist_ok=True)
        src = Path(asset["path"])

        latest = job_store.get_job(jid)
        if latest and latest.get("status") == "cancelled":
            return

        if kind == "4k":
            out_path = export_root / f"{jid}-4k.png"
            meta = resize_long_edge(src, out_path, long_edge=int(params.get("long_edge") or 3840))
            if max(meta["w"], meta["h"]) != int(params.get("long_edge") or 3840):
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code="EXPORT_SIZE",
                    finished=True,
                    progress={"phase": "failed", "percent": 100, "detail": "长边未达 3840"},
                )
                return
            spec = {
                "kind": "4k",
                "long_edge": meta["w"] if meta["w"] >= meta["h"] else meta["h"],
                "width": meta["w"],
                "height": meta["h"],
                "method": meta["method"],
                "project_id": project_id,
                "src_w": meta["src_w"],
                "src_h": meta["src_h"],
            }
            eid = job_store.insert_export_record(
                asset_id=asset_id, kind="4k", path=str(out_path), spec=spec, job_id=jid
            )
            job_store.update_job(
                jid,
                status="success",
                finished=True,
                progress={"phase": "done", "percent": 100},
                params_patch={
                    "export_id": eid,
                    "path": str(out_path),
                    "width": meta["w"],
                    "height": meta["h"],
                },
            )
            log_event(
                logging.INFO,
                f"export 4k {meta['w']}x{meta['h']}",
                code="EXPORT_OK",
                job_id=jid,
            )
            return

        if kind == "print":
            from app import settings_store

            settings = settings_store.get_all()
            bleed_mm = float(params.get("bleed_mm") or 3.0)
            profile_id = str(
                params.get("cmyk_profile") or settings.get("prepress_cmyk_profile") or "iso_coated_v2"
            )
            custom_path = str(settings.get("prepress_cmyk_custom_path") or "")
            try:
                size = print_spec_with_bleed(
                    template=str(params.get("template") or "A4_portrait"),
                    width_mm=params.get("width_mm"),
                    height_mm=params.get("height_mm"),
                    dpi=int(params.get("dpi") or 300),
                    bleed_mm=bleed_mm,
                    cmyk_profile_id=profile_id,
                    cmyk_custom_path=custom_path,
                )
            except ValueError as exc:
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code="PRINT_SPEC",
                    finished=True,
                    progress={"phase": "failed", "percent": 100, "detail": str(exc)},
                )
                return
            pack_dir = export_root / f"{jid}-print"
            try:
                result = build_print_pack(
                    src,
                    pack_dir,
                    template=str(params.get("template") or "A4_portrait"),
                    width_mm=params.get("width_mm"),
                    height_mm=params.get("height_mm"),
                    dpi=int(params.get("dpi") or 300),
                    bleed_mm=bleed_mm,
                    cmyk_profile_id=profile_id,
                    cmyk_custom_path=custom_path,
                    seed=job.get("seed") or params.get("seed"),
                    asset_id=asset_id,
                )
            except (ValueError, FileNotFoundError, OSError) as exc:
                job_store.update_job(
                    jid,
                    status="failed",
                    error_code="PREPRESS_FAIL",
                    finished=True,
                    progress={"phase": "failed", "percent": 100, "detail": str(exc)[:300]},
                )
                return
            readme = Path(result["paths"]["readme"])
            pdf_path = Path(result["paths"]["pdf"])
            spec = {
                "kind": "print",
                **size,
                "method": result["trim"]["method"],
                "project_id": project_id,
                "readme": str(readme),
                "pdf": str(pdf_path),
                "tiff": result["paths"]["tiff"],
                "trim_preview": result["paths"]["trim_preview"],
                "prepress": {
                    "cmyk_mode": result["cmyk_mode"],
                    "bleed_size": list(result["bleed_size"]),
                    "pdfx": result["pdf"],
                },
            }
            eid = job_store.insert_export_record(
                asset_id=asset_id, kind="print", path=str(pack_dir), spec=spec, job_id=jid
            )
            job_store.update_job(
                jid,
                status="success",
                finished=True,
                progress={"phase": "done", "percent": 100},
                params_patch={
                    "export_id": eid,
                    "path": str(pack_dir),
                    "width": size["trim_width_px"],
                    "height": size["trim_height_px"],
                    "bleed_width": size["bleed_width_px"],
                    "bleed_height": size["bleed_height_px"],
                    "readme": str(readme),
                    "pdf": str(pdf_path),
                },
            )
            log_event(
                logging.INFO,
                f"export print W1.5 {size['bleed_width_px']}x{size['bleed_height_px']} CMYK PDF/X",
                code="EXPORT_OK",
                job_id=jid,
            )
            return

        job_store.update_job(
            jid,
            status="failed",
            error_code="EXPORT_KIND",
            finished=True,
            progress={"phase": "failed", "percent": 100, "detail": f"未知导出类型 {kind}"},
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("export failed: %s", exc)
        job_store.update_job(
            jid,
            status="failed",
            error_code="WORKER_EXCEPTION",
            finished=True,
            progress={"phase": "failed", "percent": 100, "detail": str(exc)[:300]},
        )
        log_event(logging.ERROR, str(exc), code="JOB_FAIL", job_id=jid)
