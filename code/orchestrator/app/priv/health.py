"""Health probe + environment inventory (CAP-PRIV-02/04/01)."""

from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app import settings_store
from app.comfy import workflows as wf
from app.comfy.client import test_connection
from app.fs.paths import get_data_root, probe_writable

# 主路径禁止出现的云出图 SDK（依赖名 / import 名）
FORBIDDEN_CLOUD_PACKAGES = (
    "openai",
    "anthropic",
    "replicate",
    "stability_sdk",
    "fal_client",
    "together",
    "fireworks",
    "midjourney",
    "leonardo",
)

PINNED_WORKFLOWS = (
    "txt2img_v1",
    "txt2img_poster_v1",
    "z_image_turbo_v1",
    "img2img_v1",
    "inpaint_v1",
    "export_local_v1",
)


def scan_cloud_sdk() -> dict[str, Any]:
    """Static check: no forbidden packages loaded / declared in orch deps."""
    loaded = [name for name in FORBIDDEN_CLOUD_PACKAGES if name in sys.modules]
    pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"
    declared: list[str] = []
    if pyproject.is_file():
        text = pyproject.read_text(encoding="utf-8").lower()
        for name in FORBIDDEN_CLOUD_PACKAGES:
            if name.replace("_", "-") in text or name in text:
                declared.append(name)
    ok = not loaded and not declared
    return {
        "id": "cloud_sdk",
        "label": "公网出图 SDK",
        "ok": ok,
        "status": "ok" if ok else "fail",
        "detail": "未加载" if ok else f"发现禁止项：{', '.join(loaded or declared)}",
    }


def check_workflows() -> dict[str, Any]:
    missing: list[str] = []
    for wid in PINNED_WORKFLOWS:
        try:
            wf.load_pin(wid)
        except FileNotFoundError:
            missing.append(wid)
    ok = not missing
    return {
        "id": "workflows",
        "label": "钉扎工作流",
        "ok": ok,
        "status": "ok" if ok else "fail",
        "detail": "齐全" if ok else f"缺失：{', '.join(missing)}",
    }


def check_disk() -> dict[str, Any]:
    root = get_data_root()
    writable, detail = probe_writable(root)
    free_gb: float | None = None
    warn = False
    try:
        usage = shutil.disk_usage(root if root.exists() else root.parent)
        free_gb = round(usage.free / (1024**3), 1)
        if free_gb < 10:
            warn = True
    except OSError:
        pass
    status = "fail" if not writable else ("warn" if warn else "ok")
    parts = [detail, f"路径 {root}"]
    if free_gb is not None:
        parts.append(f"剩余 {free_gb} GB")
        if warn:
            parts.append("剩余 < 10GB")
    return {
        "id": "disk",
        "label": "库根可写",
        "ok": writable,
        "status": status,
        "detail": " · ".join(parts),
        "path": str(root),
        "free_gb": free_gb,
    }


async def check_comfy() -> dict[str, Any]:
    s = settings_store.get_all()
    base = str(s.get("comfy_base_url") or "http://127.0.0.1:8000")
    result = await test_connection(base)
    gpu_detail = ""
    stats = result.get("stats")
    if isinstance(stats, dict):
        devices = stats.get("devices") or []
        if devices and isinstance(devices[0], dict):
            name = devices[0].get("name") or "GPU"
            vram = devices[0].get("vram_total")
            if vram:
                gpu_detail = f"{name} · {round(int(vram) / (1024**3), 1)}GB"
            else:
                gpu_detail = str(name)
    ok = bool(result.get("ok"))
    return {
        "id": "comfy",
        "label": "Comfy 可达",
        "ok": ok,
        "status": "ok" if ok else "fail",
        "detail": f"{result.get('detail', '')} · {base}".strip(" ·"),
        "base_url": base,
        "gpu": {
            "id": "gpu",
            "label": "GPU",
            "ok": ok and bool(gpu_detail),
            "status": "ok" if (ok and gpu_detail) else ("warn" if ok else "fail"),
            "detail": gpu_detail or ("已连接但未报设备" if ok else "不可见（Comfy 未通）"),
        },
    }


async def run_health() -> dict[str, Any]:
    comfy = await check_comfy()
    disk = check_disk()
    workflows = check_workflows()
    cloud = scan_cloud_sdk()
    checks = [comfy, disk, comfy["gpu"], workflows, cloud]
    overall = all(c.get("ok") for c in (comfy, disk, workflows, cloud))
    return {
        "ok": True,
        "overall_ok": overall,
        "checked_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "checks": checks,
        "data_root": str(get_data_root()),
        "service": "orchestrator",
        "version": "0.6.0",
    }


def write_env_export(payload: dict[str, Any]) -> Path:
    root = get_data_root()
    out_dir = root / "exports"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).astimezone().strftime("%Y%m%d-%H%M%S")
    path = out_dir / f"env-{stamp}.json"
    slim = {
        "exported_at": payload.get("checked_at"),
        "service": payload.get("service"),
        "version": payload.get("version"),
        "data_root": payload.get("data_root"),
        "checks": [
            {
                "id": c.get("id"),
                "label": c.get("label"),
                "status": c.get("status"),
                "detail": c.get("detail"),
            }
            for c in payload.get("checks", [])
            if isinstance(c, dict)
        ],
        "privacy": {
            "cloud_outpainting_sdk": "none",
            "note": "主路径仅本机 Comfy；无公网出图 SDK",
        },
    }
    path.write_text(json.dumps(slim, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
