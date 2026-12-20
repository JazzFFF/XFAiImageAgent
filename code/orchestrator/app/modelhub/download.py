"""Download jobs for recommended models (CAP-TUNE-04)."""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from app import settings_store
from app.modelhub.inventory import load_manifest

_lock = threading.Lock()
_jobs: dict[str, dict[str, Any]] = {}


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def get_job(job_id: str) -> dict[str, Any] | None:
    with _lock:
        j = _jobs.get(job_id)
        return dict(j) if j else None


def list_jobs(limit: int = 20) -> list[dict[str, Any]]:
    with _lock:
        items = sorted(_jobs.values(), key=lambda x: x.get("created_at") or "", reverse=True)
        return [dict(x) for x in items[:limit]]


def _safe_dest(models_root: Path, folder: str, filename: str) -> Path:
    root = models_root.resolve()
    dest_dir = (root / folder).resolve()
    if not str(dest_dir).startswith(str(root)):
        raise ValueError("非法目标目录")
    dest = (dest_dir / filename).resolve()
    if not str(dest).startswith(str(root)):
        raise ValueError("非法目标文件")
    return dest


def start_download(recommended_id: str) -> dict[str, Any]:
    settings = settings_store.get_all()
    root_raw = str(settings.get("comfy_models_root") or "").strip()
    if not root_raw:
        return {
            "ok": False,
            "error": {
                "code": "MODELS_ROOT_REQUIRED",
                "message": "请先在设置中填写 Comfy 的 models 目录（comfy_models_root）",
            },
        }
    root = Path(root_raw)
    if not root.is_dir():
        return {
            "ok": False,
            "error": {
                "code": "MODELS_ROOT_MISSING",
                "message": f"models 目录不存在：{root_raw}",
            },
        }

    item = None
    for row in load_manifest()["items"]:
        if row.get("id") == recommended_id:
            item = row
            break
    if not item:
        return {"ok": False, "error": {"code": "NOT_FOUND", "message": "推荐项不存在"}}

    url = item.get("download_url")
    ms_id = item.get("modelscope_id")
    endpoint = str(settings.get("modelscope_endpoint") or "https://www.modelscope.cn").rstrip("/")
    if not url and ms_id:
        # 通用落地页；具体文件 URL 因模型而异——无直链时返回引导
        url = None
    if not url:
        return {
            "ok": False,
            "error": {
                "code": "NO_DOWNLOAD_URL",
                "message": (
                    f"暂无自动直链。请手动获取后放到 models/{item.get('folder')}/，"
                    f"或使用「离线包导入」。ModelScope 可搜：{ms_id or item.get('label')}（源：{endpoint}）"
                ),
            },
        }

    folder = str(item.get("folder") or "checkpoints")
    # filename from URL path
    filename = url.rstrip("/").split("/")[-1] or f"{recommended_id}.bin"
    try:
        dest = _safe_dest(root, folder, filename)
    except ValueError as exc:
        return {"ok": False, "error": {"code": "BAD_PATH", "message": str(exc)}}

    jid = uuid.uuid4().hex
    job = {
        "id": jid,
        "recommended_id": recommended_id,
        "status": "pending",
        "percent": 0,
        "detail": "排队中",
        "dest": str(dest),
        "created_at": _now(),
        "finished_at": None,
        "error": None,
    }
    with _lock:
        _jobs[jid] = job

    def _run() -> None:
        with _lock:
            _jobs[jid]["status"] = "running"
            _jobs[jid]["detail"] = "下载中"
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with httpx.stream("GET", url, follow_redirects=True, timeout=120.0) as resp:
                if resp.status_code >= 400:
                    raise RuntimeError(f"HTTP {resp.status_code}")
                total = int(resp.headers.get("content-length") or 0)
                done = 0
                with dest.open("wb") as f:
                    for chunk in resp.iter_bytes(1024 * 256):
                        f.write(chunk)
                        done += len(chunk)
                        pct = int(done * 100 / total) if total else min(99, done // (1024 * 1024))
                        with _lock:
                            _jobs[jid]["percent"] = pct
                            _jobs[jid]["detail"] = f"已写入 {done // (1024 * 1024)} MB"
            with _lock:
                _jobs[jid]["status"] = "success"
                _jobs[jid]["percent"] = 100
                _jobs[jid]["detail"] = "完成 · 请在 Comfy 中刷新模型列表"
                _jobs[jid]["finished_at"] = _now()
        except Exception as exc:  # noqa: BLE001
            with _lock:
                _jobs[jid]["status"] = "failed"
                _jobs[jid]["error"] = str(exc)
                _jobs[jid]["detail"] = f"下载失败：{exc}"
                _jobs[jid]["finished_at"] = _now()

    threading.Thread(target=_run, daemon=True).start()
    return {"ok": True, "job_id": jid, "job": job}
