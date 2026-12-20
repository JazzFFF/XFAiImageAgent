"""Workflow pin helpers."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

from app.comfy.lora_graph import apply_loras

_WORKFLOWS_DIR = Path(__file__).resolve().parents[3] / "workflows"

_GENERATION_KINDS = frozenset({"txt2img"})  # 空画布文生可选；img2img/inpaint 由改图路径固定钉扎
_EDIT_KINDS = frozenset({"img2img", "inpaint"})
_ALL_PIN_KINDS = _GENERATION_KINDS | _EDIT_KINDS


def pin_kind(workflow_id: str) -> str:
    pin = load_pin(workflow_id)
    return str(graph_meta(pin["graph"]).get("kind") or "unknown")


def assert_kind(workflow_id: str, expected: str | set[str]) -> None:
    kind = pin_kind(workflow_id)
    allowed = {expected} if isinstance(expected, str) else set(expected)
    if kind not in allowed:
        raise ValueError(
            f"工作流「{workflow_id}」类型为 {kind}，需要 {', '.join(sorted(allowed))}。"
            "请在设置中选择文生工作流（如 txt2img_v1），改图勿设为默认钉扎。"
        )


def workflows_dir() -> Path:
    return _WORKFLOWS_DIR


def load_pin(workflow_id: str) -> dict:
    path = _WORKFLOWS_DIR / f"{workflow_id}.json"
    if not path.is_file():
        raise FileNotFoundError(f"工作流缺失：{path}")
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    data = json.loads(raw.decode("utf-8"))
    return {
        "workflow_id": workflow_id,
        "path": str(path),
        "hash": digest,
        "graph": data,
    }


def graph_meta(graph: dict[str, Any]) -> dict[str, Any]:
    meta = graph.get("_meta")
    return meta if isinstance(meta, dict) else {}


def graph_engine(graph: dict[str, Any]) -> str:
    meta = graph_meta(graph)
    engine = meta.get("engine")
    if isinstance(engine, str) and engine:
        return engine
    for node in graph.values():
        if isinstance(node, dict) and node.get("class_type") == "UNETLoader":
            return "z_image_turbo"
    return "sd15"


def list_pins(*, generation_only: bool = False) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for path in sorted(_WORKFLOWS_DIR.glob("*.json")):
        wid = path.stem
        try:
            pin = load_pin(wid)
            meta = graph_meta(pin["graph"])
            kind = str(meta.get("kind") or "unknown")
            if generation_only and kind not in _GENERATION_KINDS:
                continue
            items.append(
                {
                    "id": wid,
                    "kind": kind,
                    "engine": graph_engine(pin["graph"]),
                    "label": str(meta.get("label") or wid),
                    "hash": pin["hash"][:12],
                    "path": pin["path"],
                    "defaults": meta.get("defaults") or {},
                }
            )
        except (OSError, json.JSONDecodeError, FileNotFoundError):
            continue
    return items


def prepare_txt2img_graph(
    graph: dict[str, Any],
    *,
    prompt: str,
    negative: str,
    seed: int,
    ckpt_name: str,
    width: int = 512,
    height: int = 512,
    steps: int = 20,
    cfg: float | None = None,
    sampler_name: str | None = None,
    scheduler: str | None = None,
    loras: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Clone API graph, drop _meta, inject runtime fields (SD1.5)."""
    g = _prepare_common(
        graph,
        prompt=prompt,
        negative=negative,
        seed=seed,
        ckpt_name=ckpt_name,
        steps=steps,
        cfg=cfg,
        sampler_name=sampler_name,
        scheduler=scheduler,
    )
    for node in g.values():
        if not isinstance(node, dict):
            continue
        if node.get("class_type") == "EmptyLatentImage":
            inputs = node.setdefault("inputs", {})
            inputs["width"] = int(width)
            inputs["height"] = int(height)
    return apply_loras(g, loras or [])


def prepare_z_image_txt2img_graph(
    graph: dict[str, Any],
    *,
    prompt: str,
    negative: str,
    seed: int,
    unet_name: str,
    clip_name: str,
    vae_name: str,
    clip_type: str = "qwen_image",
    width: int = 1024,
    height: int = 1024,
    steps: int = 9,
    cfg: float | None = None,
    sampler_name: str | None = None,
    scheduler: str | None = None,
) -> dict[str, Any]:
    """Z-Image Turbo · UNETLoader + CLIPLoader + VAELoader graph."""
    meta = graph_meta(graph)
    defaults = meta.get("defaults") or {}
    g = copy.deepcopy(graph)
    g.pop("_meta", None)
    for node in g.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type")
        inputs = node.setdefault("inputs", {})
        if ct == "UNETLoader":
            inputs["unet_name"] = unet_name
        elif ct == "CLIPLoader":
            inputs["clip_name"] = clip_name
            inputs["type"] = clip_type or defaults.get("clip_type") or "qwen_image"
        elif ct == "VAELoader":
            inputs["vae_name"] = vae_name
        elif ct == "EmptySD3LatentImage":
            inputs["width"] = int(width)
            inputs["height"] = int(height)
        elif ct == "KSampler":
            inputs["seed"] = int(seed)
            inputs["steps"] = int(steps)
            use_cfg = cfg if cfg is not None else defaults.get("cfg")
            use_sampler = sampler_name or defaults.get("sampler_name")
            use_sched = scheduler or defaults.get("scheduler")
            if use_cfg is not None:
                inputs["cfg"] = float(use_cfg)
            if use_sampler:
                inputs["sampler_name"] = str(use_sampler)
            if use_sched:
                inputs["scheduler"] = str(use_sched)

    clip_nodes = [
        (nid, node)
        for nid, node in g.items()
        if isinstance(node, dict) and node.get("class_type") == "CLIPTextEncode"
    ]
    clip_nodes.sort(key=lambda x: x[0])
    if len(clip_nodes) >= 1:
        clip_nodes[0][1]["inputs"]["text"] = prompt
    if len(clip_nodes) >= 2:
        clip_nodes[1][1]["inputs"]["text"] = negative
    return g


def prepare_img2img_graph(
    graph: dict[str, Any],
    *,
    prompt: str,
    negative: str,
    seed: int,
    ckpt_name: str,
    image_name: str,
    denoise: float = 0.65,
    steps: int = 20,
    cfg: float | None = None,
    sampler_name: str | None = None,
    scheduler: str | None = None,
    loras: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    g = _prepare_common(
        graph,
        prompt=prompt,
        negative=negative,
        seed=seed,
        ckpt_name=ckpt_name,
        steps=steps,
        denoise=denoise,
        cfg=cfg,
        sampler_name=sampler_name,
        scheduler=scheduler,
    )
    for node in g.values():
        if not isinstance(node, dict):
            continue
        if node.get("class_type") == "LoadImage":
            node.setdefault("inputs", {})["image"] = image_name
    return apply_loras(g, loras or [])


def prepare_inpaint_graph(
    graph: dict[str, Any],
    *,
    prompt: str,
    negative: str,
    seed: int,
    ckpt_name: str,
    image_name: str,
    mask_name: str,
    denoise: float = 0.85,
    steps: int = 20,
    cfg: float | None = None,
    sampler_name: str | None = None,
    scheduler: str | None = None,
    loras: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    g = _prepare_common(
        graph,
        prompt=prompt,
        negative=negative,
        seed=seed,
        ckpt_name=ckpt_name,
        steps=steps,
        denoise=denoise,
        cfg=cfg,
        sampler_name=sampler_name,
        scheduler=scheduler,
    )
    for node in g.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type")
        inputs = node.setdefault("inputs", {})
        if ct == "LoadImage":
            inputs["image"] = image_name
        elif ct == "LoadImageMask":
            inputs["image"] = mask_name
            inputs.setdefault("channel", "red")
    return apply_loras(g, loras or [])


def _prepare_common(
    graph: dict[str, Any],
    *,
    prompt: str,
    negative: str,
    seed: int,
    ckpt_name: str,
    steps: int,
    denoise: float | None = None,
    cfg: float | None = None,
    sampler_name: str | None = None,
    scheduler: str | None = None,
) -> dict[str, Any]:
    g = copy.deepcopy(graph)
    g.pop("_meta", None)
    for node in g.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type")
        inputs = node.setdefault("inputs", {})
        if ct == "CheckpointLoaderSimple":
            inputs["ckpt_name"] = ckpt_name
        elif ct == "KSampler":
            inputs["seed"] = int(seed)
            inputs["steps"] = int(steps)
            if denoise is not None:
                inputs["denoise"] = float(denoise)
            if cfg is not None:
                inputs["cfg"] = float(cfg)
            if sampler_name:
                inputs["sampler_name"] = str(sampler_name)
            if scheduler:
                inputs["scheduler"] = str(scheduler)

    clip_nodes = [
        (nid, node)
        for nid, node in g.items()
        if isinstance(node, dict) and node.get("class_type") == "CLIPTextEncode"
    ]
    clip_nodes.sort(key=lambda x: x[0])
    if len(clip_nodes) >= 1:
        clip_nodes[0][1]["inputs"]["text"] = prompt
    if len(clip_nodes) >= 2:
        clip_nodes[1][1]["inputs"]["text"] = negative
    return g
