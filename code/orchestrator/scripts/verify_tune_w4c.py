"""Verify W-Tune-4c depth ControlNet (CAP-TUNE-06c / 07)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.comfy.control_graph import (  # noqa: E402
    SUPPORTED_CONTROL_TYPES,
    apply_hint_control,
    control_missing_message,
    normalize_control,
    pick_control_model,
    resolve_preprocessor,
)
from app.comfy.workflows import load_pin, prepare_txt2img_graph  # noqa: E402


def main() -> int:
    errors: list[str] = []

    if "depth" not in SUPPORTED_CONTROL_TYPES:
        errors.append("depth not in SUPPORTED")

    n = normalize_control({"enabled": True, "type": "depth", "strength": 1.2})
    if not n or n["type"] != "depth" or n["strength"] != 1.2:
        errors.append("normalize depth")

    depth_info = {
        "MiDaS-DepthMapPreprocessor": {},
        "ControlNetApplyAdvanced": {},
        "ControlNetLoader": {},
    }
    if resolve_preprocessor(depth_info, control_type="depth") != "MiDaS-DepthMapPreprocessor":
        errors.append("prefer MiDaS")
    if (
        resolve_preprocessor({"DepthAnythingV2Preprocessor": {}}, control_type="depth")
        != "DepthAnythingV2Preprocessor"
    ):
        errors.append("DepthAnything fallback")
    if resolve_preprocessor({"CannyEdgePreprocessor": {}}, control_type="depth") is not None:
        errors.append("must not fall back to canny")
    if resolve_preprocessor({}, control_type="depth") is not None:
        errors.append("empty -> None")

    names = [
        "control_v11p_sd15_canny.pth",
        "control_v11f1p_sd15_depth.pth",
        "control_v11p_sd15_openpose.pth",
    ]
    if pick_control_model(names, "depth") != "control_v11f1p_sd15_depth.pth":
        errors.append("pick depth")

    err = control_missing_message(kind="MODEL_MISSING", control_type="depth")
    if "深度" not in err["message"] or "depth" not in err["message"].lower():
        errors.append("MODEL_MISSING message")
    err2 = control_missing_message(kind="NODE_MISSING", control_type="depth")
    if "MiDaS" not in err2["message"] and "DepthAnything" not in err2["message"]:
        errors.append("NODE_MISSING message")

    pin = load_pin("txt2img_v1")
    g = prepare_txt2img_graph(
        pin["graph"],
        prompt="depth test",
        negative="bad",
        seed=9,
        ckpt_name="v1-5-pruned-emaonly.safetensors",
    )
    g2 = apply_hint_control(
        g,
        image_name="ref_depth.png",
        controlnet_name="control_v11f1p_sd15_depth.pth",
        strength=1.0,
        preprocessor_class="MiDaS-DepthMapPreprocessor",
        apply_class="ControlNetApplyAdvanced",
    )
    classes = {
        n.get("class_type")
        for n in g2.values()
        if isinstance(n, dict) and n.get("class_type")
    }
    for need in (
        "LoadImage",
        "MiDaS-DepthMapPreprocessor",
        "ControlNetLoader",
        "ControlNetApplyAdvanced",
    ):
        if need not in classes:
            errors.append(f"missing {need}")

    ks = next(n for n in g2.values() if isinstance(n, dict) and n.get("class_type") == "KSampler")
    pos = ks["inputs"].get("positive")
    if not isinstance(pos, list) or "cn_apply" not in str(pos[0]):
        errors.append(f"KSampler.positive: {pos}")

    if errors:
        print("FAIL CAP-TUNE-06c/07")
        for e in errors:
            print(" -", e)
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "cap": ["CAP-TUNE-06c", "CAP-TUNE-07"],
                "classes": sorted(c for c in classes if c),
                "ksampler_positive": pos,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
