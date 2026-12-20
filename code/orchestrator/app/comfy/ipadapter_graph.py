"""IP-Adapter graph injection (CAP-TUNE-06d / 07) — separate from ControlNet."""

from __future__ import annotations

import copy
from typing import Any

APPLY_CANDIDATES = (
    "IPAdapterAdvanced",
    "IPAdapterApply",
    "IPAdapter",
)

LOADER_CANDIDATES = ("IPAdapterModelLoader",)
CLIP_VISION_LOADER = "CLIPVisionLoader"

IPADAPTER_NAME_HINTS = ("ip-adapter", "ip_adapter", "ipadapter")
CLIP_VISION_HINTS = ("vit-h", "clip-vit-h", "CLIP-ViT-H", "vit_h")


def resolve_ipadapter_apply(object_info: dict[str, Any] | None) -> str | None:
    info = object_info or {}
    for name in APPLY_CANDIDATES:
        if name in info:
            return name
    if not info:
        return "IPAdapterAdvanced"
    return None


def resolve_ipadapter_loader(object_info: dict[str, Any] | None) -> str | None:
    info = object_info or {}
    for name in LOADER_CANDIDATES:
        if name in info:
            return name
    if not info:
        return "IPAdapterModelLoader"
    return None


def pick_ipadapter_model(names: list[str], preferred: str | None = None) -> str | None:
    if preferred:
        for n in names:
            if n == preferred or preferred.lower() in n.lower():
                return n
    for hint in IPADAPTER_NAME_HINTS:
        for n in names:
            if hint.lower() in n.lower():
                return n
    return names[0] if names else None


def pick_clip_vision(names: list[str], preferred: str | None = None) -> str | None:
    if preferred:
        for n in names:
            if n == preferred or preferred.lower() in n.lower():
                return n
    for hint in CLIP_VISION_HINTS:
        for n in names:
            if hint.lower() in n.lower():
                return n
    return names[0] if names else None


def ipadapter_missing_message(*, kind: str, detail: str = "") -> dict[str, str]:
    if kind == "NODE_MISSING":
        return {
            "code": "NODE_MISSING",
            "message": (
                "缺少 IP-Adapter 节点。"
                "请安装 ComfyUI_IPAdapter_plus（需 IPAdapterAdvanced/IPAdapterApply、"
                "IPAdapterModelLoader、CLIPVisionLoader），并在模型中心确认 ipadapter 与 clip_vision 权重。"
                + (f" {detail}" if detail else "")
            ),
        }
    if kind == "MODEL_MISSING":
        return {
            "code": "MODEL_MISSING",
            "message": (
                "未找到 IP-Adapter 或 CLIP Vision 模型。"
                "请到设置 · 模型中心放入 models/ipadapter/ 与 models/clip_vision/。"
                + (f" {detail}" if detail else "")
            ),
        }
    if kind == "REF_REQUIRED":
        return {
            "code": "REF_REQUIRED",
            "message": "已开启参考像（IP-Adapter），请上传参考图。",
        }
    return {"code": kind, "message": detail or kind}


def apply_ipadapter_control(
    graph: dict[str, Any],
    *,
    image_name: str,
    ipadapter_name: str,
    clip_vision_name: str,
    strength: float = 0.8,
    apply_class: str = "IPAdapterAdvanced",
    loader_class: str = "IPAdapterModelLoader",
) -> dict[str, Any]:
    """
    Insert LoadImage + IPAdapterModelLoader + CLIPVisionLoader + Apply.
    Rewire KSampler.model (after LoRA) to Apply output.
    """
    g = copy.deepcopy(graph)

    ks_list = [
        (str(nid), node)
        for nid, node in g.items()
        if isinstance(node, dict) and node.get("class_type") == "KSampler"
    ]
    if not ks_list:
        raise ValueError("图中缺少 KSampler，无法接 IP-Adapter")
    ks_id, ks_node = ks_list[0]
    model_in = (ks_node.get("inputs") or {}).get("model")
    if not isinstance(model_in, list) or len(model_in) < 2:
        raise ValueError("KSampler.model 无效，无法接 IP-Adapter")

    def _fresh(prefix: str) -> str:
        if prefix not in g:
            return prefix
        i = 1
        while f"{prefix}_{i}" in g:
            i += 1
        return f"{prefix}_{i}"

    load_id = _fresh("ipa_load_image")
    loader_id = _fresh("ipa_loader")
    clip_id = _fresh("ipa_clip_vision")
    apply_id = _fresh("ipa_apply")

    g[load_id] = {"class_type": "LoadImage", "inputs": {"image": image_name}}
    g[loader_id] = {
        "class_type": loader_class,
        "inputs": {"ipadapter_file": ipadapter_name},
    }
    g[clip_id] = {
        "class_type": CLIP_VISION_LOADER,
        "inputs": {"clip_name": clip_vision_name},
    }

    weight = float(strength)
    if apply_class == "IPAdapterAdvanced":
        g[apply_id] = {
            "class_type": apply_class,
            "inputs": {
                "model": [model_in[0], model_in[1]],
                "ipadapter": [loader_id, 0],
                "image": [load_id, 0],
                "weight": weight,
                "start_at": 0.0,
                "end_at": 1.0,
                "weight_type": "standard",
                "combine_embeds": "concat",
                "embeds_scaling": "V only",
                "clip_vision": [clip_id, 0],
            },
        }
    elif apply_class == "IPAdapterApply":
        g[apply_id] = {
            "class_type": apply_class,
            "inputs": {
                "model": [model_in[0], model_in[1]],
                "ipadapter": [loader_id, 0],
                "clip_vision": [clip_id, 0],
                "image": [load_id, 0],
                "weight": weight,
                "noise": 0.0,
                "weight_type": "original",
                "start_at": 0.0,
                "end_at": 1.0,
            },
        }
    else:
        # IPAdapter (minimal)
        g[apply_id] = {
            "class_type": apply_class,
            "inputs": {
                "model": [model_in[0], model_in[1]],
                "ipadapter": [loader_id, 0],
                "clip_vision": [clip_id, 0],
                "image": [load_id, 0],
                "weight": weight,
            },
        }

    ks_node.setdefault("inputs", {})["model"] = [apply_id, 0]
    return g
