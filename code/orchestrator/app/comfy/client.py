"""ComfyUI HTTP client — probe + queue + history + view (real IO)."""

from __future__ import annotations

import logging
import uuid
from typing import Any
from urllib.parse import urljoin

import httpx

from app.comfy.errors import map_comfy_error

logger = logging.getLogger("app")


def _base(url: str) -> str:
    return url.rstrip("/") + "/"


async def test_connection(base_url: str, timeout_s: float = 8.0) -> dict[str, Any]:
    """Probe Comfy system_stats / object_info. Never invent success."""
    base = _base(base_url)
    try:
        async with httpx.AsyncClient(timeout=timeout_s) as client:
            res = await client.get(urljoin(base, "system_stats"))
            if res.status_code >= 400:
                res2 = await client.get(urljoin(base, "object_info"))
                if res2.status_code >= 400:
                    return {
                        "ok": False,
                        "detail": f"Comfy 返回 HTTP {res.status_code}",
                        "code": "COMFY_HTTP",
                    }
                data = res2.json()
                return {
                    "ok": True,
                    "detail": f"已连接（object_info · {len(data)} 节点类）",
                    "code": "OK",
                }
            stats = res.json()
            devices = stats.get("devices") or []
            gpu = devices[0].get("name") if devices else "未知设备"
            return {
                "ok": True,
                "detail": f"已连接 · {gpu}",
                "code": "OK",
                "stats": stats,
            }
    except httpx.ConnectError as exc:
        logger.info("comfy unreachable: %s", exc, extra={"job_id": "-", "code": "COMFY_DOWN"})
        return {
            "ok": False,
            "detail": "无法连接 ComfyUI（连接被拒绝或未启动）",
            "code": "COMFY_DOWN",
        }
    except httpx.TimeoutException:
        return {"ok": False, "detail": "连接 ComfyUI 超时", "code": "COMFY_TIMEOUT"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "detail": f"测通失败：{exc}", "code": "COMFY_ERROR"}


async def list_checkpoints(base_url: str) -> list[str]:
    return await list_models(base_url, "checkpoints")


async def list_models(base_url: str, folder: str) -> list[str]:
    async with httpx.AsyncClient(timeout=15.0) as client:
        res = await client.get(urljoin(_base(base_url), f"models/{folder}"))
        if res.status_code >= 400:
            return []
        data = res.json()
        if isinstance(data, list):
            return [str(x) for x in data]
        if isinstance(data, dict) and "value" in data:
            return [str(x) for x in (data.get("value") or [])]
        return []


async def get_object_info(base_url: str) -> dict[str, Any]:
    """Fetch Comfy object_info map; empty dict on failure."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        res = await client.get(urljoin(_base(base_url), "object_info"))
        if res.status_code >= 400:
            return {}
        data = res.json()
        return data if isinstance(data, dict) else {}


async def validate_workflow_nodes(base_url: str, graph: dict[str, Any]) -> list[str]:
    """Return missing class_type names (readable)."""
    missing: list[str] = []
    info = await get_object_info(base_url)
    if not info:
        return ["无法获取 object_info，跳过节点校验"]
    known = set(info.keys())
    for key, node in graph.items():
        if key.startswith("_") or not isinstance(node, dict):
            continue
        ct = node.get("class_type")
        if ct and ct not in known:
            missing.append(str(ct))
    return missing


async def queue_prompt(
    base_url: str,
    workflow: dict[str, Any],
    *,
    client_id: str | None = None,
) -> dict[str, Any]:
    cid = client_id or str(uuid.uuid4())
    payload = {"prompt": workflow, "client_id": cid}
    async with httpx.AsyncClient(timeout=60.0) as client:
        res = await client.post(urljoin(_base(base_url), "prompt"), json=payload)
        data = res.json() if res.content else {}
        if res.status_code >= 400 or data.get("error") or data.get("node_errors"):
            err = data.get("error") or data.get("node_errors") or res.text
            code, msg = map_comfy_error(str(err))
            return {"ok": False, "code": code, "detail": msg, "raw": data}
        return {
            "ok": True,
            "prompt_id": data.get("prompt_id"),
            "number": data.get("number"),
            "client_id": cid,
        }


async def get_history(base_url: str, prompt_id: str) -> dict[str, Any] | None:
    async with httpx.AsyncClient(timeout=30.0) as client:
        res = await client.get(urljoin(_base(base_url), f"history/{prompt_id}"))
        if res.status_code >= 400:
            return None
        data = res.json()
        if not data:
            return None
        return data.get(prompt_id) or (next(iter(data.values())) if data else None)


async def get_queue(base_url: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=15.0) as client:
        res = await client.get(urljoin(_base(base_url), "queue"))
        if res.status_code >= 400:
            return {"queue_running": [], "queue_pending": []}
        return res.json()


async def interrupt(base_url: str) -> None:
    async with httpx.AsyncClient(timeout=15.0) as client:
        await client.post(urljoin(_base(base_url), "interrupt"))


async def download_image(
    base_url: str,
    *,
    filename: str,
    subfolder: str = "",
    folder_type: str = "output",
) -> bytes:
    params = {"filename": filename, "subfolder": subfolder, "type": folder_type}
    async with httpx.AsyncClient(timeout=120.0) as client:
        res = await client.get(urljoin(_base(base_url), "view"), params=params)
        res.raise_for_status()
        return res.content


async def upload_image(
    base_url: str,
    *,
    filename: str,
    data: bytes,
    image_type: str = "input",
    overwrite: bool = True,
) -> dict[str, Any]:
    """Upload bytes to Comfy input folder; returns Comfy name for LoadImage."""
    files = {"image": (filename, data, "image/png")}
    form = {"type": image_type, "overwrite": "true" if overwrite else "false"}
    async with httpx.AsyncClient(timeout=120.0) as client:
        res = await client.post(urljoin(_base(base_url), "upload/image"), data=form, files=files)
        if res.status_code >= 400:
            return {"ok": False, "detail": res.text[:300], "code": "UPLOAD_FAIL"}
        body = res.json() if res.content else {}
        name = body.get("name") or filename
        return {"ok": True, "name": name, "subfolder": body.get("subfolder") or "", "raw": body}
