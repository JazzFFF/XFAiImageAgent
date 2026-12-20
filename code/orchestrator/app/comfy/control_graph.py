"""ControlNet hint graph injection (openpose / canny / scribble / depth · CAP-TUNE-06*)."""

from __future__ import annotations

import copy
from typing import Any

SUPPORTED_CONTROL_TYPES = frozenset({"openpose", "canny", "scribble", "depth", "ipadapter"})

PREPROCESSOR_BY_TYPE: dict[str, tuple[str, ...]] = {
    "openpose": (
        "DWPreprocessor",
        "OpenposePreprocessor",
    ),
    "canny": (
        "CannyEdgePreprocessor",
        "CannyPreprocessor",
    ),
    "scribble": (
        "ScribblePreprocessor",
        "Scribble_XDOGpreprocessor",
        "ScribbleXdogPreprocessor",
    ),
    "depth": (
        "MiDaS-DepthMapPreprocessor",
        "DepthAnythingV2Preprocessor",
        "DepthAnythingPreprocessor",
        "Zoe-DepthMapPreprocessor",
        "ZoeDepthPreprocessor",
        "LeReS-DepthMapPreprocessor",
    ),
}

MODEL_HINTS_BY_TYPE: dict[str, tuple[str, ...]] = {
    "openpose": ("openpose",),
    "canny": ("canny",),
    "scribble": ("scribble", "sketch"),
    "depth": ("depth",),
}

APPLY_CANDIDATES = (
    "ControlNetApplyAdvanced",
    "ControlNetApply",
)

# backward-compat alias
PREPROCESSOR_CANDIDATES = PREPROCESSOR_BY_TYPE["openpose"]


def normalize_control(raw: dict[str, Any] | None) -> dict[str, Any] | None:
    if not raw or not isinstance(raw, dict):
        return None
    if not raw.get("enabled"):
        return None
    ctype = str(raw.get("type") or "openpose").strip().lower()
    strength = raw.get("strength")
    default_s = 0.8 if ctype == "ipadapter" else 1.0
    return {
        "type": ctype,
        "enabled": True,
        "strength": max(0.0, min(2.0, float(default_s if strength is None else strength))),
        "controlnet_name": str(raw.get("controlnet_name") or "").strip() or None,
        "ipadapter_name": str(raw.get("ipadapter_name") or "").strip() or None,
        "clip_vision_name": str(raw.get("clip_vision_name") or "").strip() or None,
        "ref_id": str(raw.get("ref_id") or "").strip() or None,
        "preprocessor": str(raw.get("preprocessor") or "auto"),
    }


def resolve_preprocessor(
    object_info: dict[str, Any] | None,
    preferred: str = "auto",
    *,
    control_type: str = "openpose",
) -> str | None:
    info = object_info or {}
    if preferred and preferred != "auto" and preferred in info:
        return preferred
    for name in PREPROCESSOR_BY_TYPE.get(control_type, ()):
        if name in info:
            return name
    return None


def resolve_apply_node(object_info: dict[str, Any] | None) -> str | None:
    info = object_info or {}
    for name in APPLY_CANDIDATES:
        if name in info:
            return name
    if not info:
        return "ControlNetApplyAdvanced"
    return None


def pick_control_model(
    names: list[str],
    control_type: str,
    preferred: str | None = None,
) -> str | None:
    if preferred:
        for n in names:
            if n == preferred or preferred.lower() in n.lower():
                return n
    for hint in MODEL_HINTS_BY_TYPE.get(control_type, ()):
        for n in names:
            if hint in n.lower():
                return n
    return None


def pick_openpose_model(names: list[str], preferred: str | None = None) -> str | None:
    return pick_control_model(names, "openpose", preferred)


def _prep_inputs(preprocessor_class: str, load_id: str) -> dict[str, Any]:
    prep_inputs: dict[str, Any] = {"image": [load_id, 0]}
    if preprocessor_class == "DWPreprocessor":
        prep_inputs.update(
            {
                "detect_hand": "enable",
                "detect_body": "enable",
                "detect_face": "enable",
                "resolution": 512,
                "bbox_detector": "yolox_l.torchscript",
                "pose_estimator": "dw-ll_ucoco_384.onnx",
            }
        )
    elif preprocessor_class == "OpenposePreprocessor":
        prep_inputs.update(
            {
                "detect_hand": "enable",
                "detect_body": "enable",
                "detect_face": "enable",
                "resolution": 512,
            }
        )
    elif preprocessor_class in ("CannyEdgePreprocessor", "CannyPreprocessor"):
        prep_inputs.update(
            {
                "low_threshold": 100,
                "high_threshold": 200,
                "resolution": 512,
            }
        )
    elif preprocessor_class in (
        "ScribblePreprocessor",
        "Scribble_XDOGpreprocessor",
        "ScribbleXdogPreprocessor",
    ):
        prep_inputs.update({"resolution": 512})
    elif preprocessor_class in (
        "MiDaS-DepthMapPreprocessor",
        "DepthAnythingV2Preprocessor",
        "DepthAnythingPreprocessor",
        "Zoe-DepthMapPreprocessor",
        "ZoeDepthPreprocessor",
        "LeReS-DepthMapPreprocessor",
    ):
        prep_inputs.update({"resolution": 512})
    return prep_inputs


def apply_hint_control(
    graph: dict[str, Any],
    *,
    image_name: str,
    controlnet_name: str,
    strength: float = 1.0,
    preprocessor_class: str,
    apply_class: str = "ControlNetApplyAdvanced",
) -> dict[str, Any]:
    """
    Insert LoadImage → preprocessor → ControlNetLoader → Apply.
    Rewire CLIPTextEncode conditioning into Apply; KSampler uses Apply outputs.
    Assumes LoRA (if any) already applied.
    """
    g = copy.deepcopy(graph)

    clip_nodes = [
        (str(nid), node)
        for nid, node in g.items()
        if isinstance(node, dict) and node.get("class_type") == "CLIPTextEncode"
    ]
    clip_nodes.sort(key=lambda x: x[0])
    if len(clip_nodes) < 1:
        raise ValueError("图中缺少 CLIPTextEncode，无法接 ControlNet")
    pos_id = clip_nodes[0][0]
    neg_id = clip_nodes[1][0] if len(clip_nodes) >= 2 else None

    def _fresh(prefix: str) -> str:
        if prefix not in g:
            return prefix
        i = 1
        while f"{prefix}_{i}" in g:
            i += 1
        return f"{prefix}_{i}"

    load_id = _fresh("cn_load_image")
    prep_id = _fresh("cn_hint_prep")
    loader_id = _fresh("cn_loader")
    apply_id = _fresh("cn_apply")

    g[load_id] = {
        "class_type": "LoadImage",
        "inputs": {"image": image_name},
    }
    g[prep_id] = {
        "class_type": preprocessor_class,
        "inputs": _prep_inputs(preprocessor_class, load_id),
    }
    g[loader_id] = {
        "class_type": "ControlNetLoader",
        "inputs": {"control_net_name": controlnet_name},
    }

    if apply_class == "ControlNetApplyAdvanced":
        apply_inputs: dict[str, Any] = {
            "positive": [pos_id, 0],
            "negative": [neg_id, 0] if neg_id else [pos_id, 0],
            "control_net": [loader_id, 0],
            "image": [prep_id, 0],
            "strength": float(strength),
            "start_percent": 0.0,
            "end_percent": 1.0,
        }
        g[apply_id] = {"class_type": apply_class, "inputs": apply_inputs}
        for _nid, node in g.items():
            if not isinstance(node, dict) or node.get("class_type") != "KSampler":
                continue
            inputs = node.setdefault("inputs", {})
            pos = inputs.get("positive")
            if isinstance(pos, list) and len(pos) >= 1 and str(pos[0]) == pos_id:
                inputs["positive"] = [apply_id, 0]
            neg = inputs.get("negative")
            if neg_id and isinstance(neg, list) and len(neg) >= 1 and str(neg[0]) == neg_id:
                inputs["negative"] = [apply_id, 1]
    else:
        g[apply_id] = {
            "class_type": "ControlNetApply",
            "inputs": {
                "conditioning": [pos_id, 0],
                "control_net": [loader_id, 0],
                "image": [prep_id, 0],
                "strength": float(strength),
            },
        }
        for _nid, node in g.items():
            if not isinstance(node, dict) or node.get("class_type") != "KSampler":
                continue
            inputs = node.setdefault("inputs", {})
            pos = inputs.get("positive")
            if isinstance(pos, list) and len(pos) >= 1 and str(pos[0]) == pos_id:
                inputs["positive"] = [apply_id, 0]

    return g


def apply_openpose_control(
    graph: dict[str, Any],
    *,
    image_name: str,
    controlnet_name: str,
    strength: float = 1.0,
    preprocessor_class: str,
    apply_class: str = "ControlNetApplyAdvanced",
) -> dict[str, Any]:
    return apply_hint_control(
        graph,
        image_name=image_name,
        controlnet_name=controlnet_name,
        strength=strength,
        preprocessor_class=preprocessor_class,
        apply_class=apply_class,
    )


def control_type_label(control_type: str) -> str:
    return {
        "openpose": "姿势",
        "canny": "线稿",
        "scribble": "草图",
        "depth": "深度",
        "ipadapter": "参考像",
    }.get(control_type, control_type)


def control_missing_message(
    *,
    kind: str,
    detail: str = "",
    control_type: str = "openpose",
) -> dict[str, str]:
    if control_type == "ipadapter":
        from app.comfy.ipadapter_graph import ipadapter_missing_message

        return ipadapter_missing_message(kind=kind, detail=detail)
    label = control_type_label(control_type)
    if kind == "NODE_MISSING":
        if control_type == "canny":
            need = "CannyEdgePreprocessor / CannyPreprocessor"
        elif control_type == "scribble":
            need = "ScribblePreprocessor（或 Scribble_XDOG*）"
        elif control_type == "depth":
            need = "MiDaS-DepthMapPreprocessor / DepthAnything* / Zoe-Depth*"
        else:
            need = "DWPreprocessor / OpenposePreprocessor"
        return {
            "code": "NODE_MISSING",
            "message": (
                f"缺少{label}预处理器或 ControlNet 节点。"
                f"请安装 ComfyUI-ControlNetAux（或提供 {need}），"
                f"并在模型中心确认对应权重。"
                + (f" {detail}" if detail else "")
            ),
        }
    if kind == "MODEL_MISSING":
        hints = "/".join(MODEL_HINTS_BY_TYPE.get(control_type, (control_type,)))
        return {
            "code": "MODEL_MISSING",
            "message": (
                f"未找到{label}类 ControlNet 模型。"
                f"请到设置 · 模型中心将文件放入 models/controlnet/（文件名含 {hints}）。"
                + (f" {detail}" if detail else "")
            ),
        }
    if kind == "REF_REQUIRED":
        return {
            "code": "REF_REQUIRED",
            "message": f"已开启{label}控制，请上传参考图。",
        }
    return {"code": kind, "message": detail or kind}
