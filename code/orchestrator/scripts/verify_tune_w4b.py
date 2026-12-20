"""Verify W-Tune-4b canny/scribble ControlNet (CAP-TUNE-06b / 07)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.comfy.control_graph import (  # noqa: E402
    apply_hint_control,
    control_missing_message,
    normalize_control,
    pick_control_model,
    resolve_preprocessor,
)
from app.comfy.workflows import load_pin, prepare_txt2img_graph  # noqa: E402


def main() -> int:
    errors: list[str] = []

    n = normalize_control({"enabled": True, "type": "canny", "strength": 1.5})
    if not n or n["type"] != "canny" or n["strength"] != 1.5:
        errors.append("normalize canny")
    s = normalize_control({"enabled": True, "type": "scribble"})
    if not s or s["type"] != "scribble":
        errors.append("normalize scribble")

    canny_info = {"CannyEdgePreprocessor": {}, "ControlNetApplyAdvanced": {}, "ControlNetLoader": {}}
    if resolve_preprocessor(canny_info, control_type="canny") != "CannyEdgePreprocessor":
        errors.append("canny preprocessor")
    if resolve_preprocessor({"CannyPreprocessor": {}}, control_type="canny") != "CannyPreprocessor":
        errors.append("canny fallback")
    if resolve_preprocessor(canny_info, control_type="scribble") is not None:
        errors.append("scribble must not use canny prep")
    scrib_info = {"ScribblePreprocessor": {}}
    if resolve_preprocessor(scrib_info, control_type="scribble") != "ScribblePreprocessor":
        errors.append("scribble preprocessor")
    if resolve_preprocessor({"OpenposePreprocessor": {}}, control_type="openpose") != "OpenposePreprocessor":
        errors.append("openpose still works")

    names = [
        "control_v11p_sd15_openpose.pth",
        "control_v11p_sd15_canny.pth",
        "control_v11p_sd15_scribble.pth",
    ]
    if pick_control_model(names, "canny") != "control_v11p_sd15_canny.pth":
        errors.append("pick canny")
    if pick_control_model(names, "scribble") != "control_v11p_sd15_scribble.pth":
        errors.append("pick scribble")
    if pick_control_model(["sketch_xl.safetensors"], "scribble") != "sketch_xl.safetensors":
        errors.append("pick sketch alias")
    if pick_control_model(names, "openpose") != "control_v11p_sd15_openpose.pth":
        errors.append("pick openpose")

    err = control_missing_message(kind="MODEL_MISSING", control_type="canny")
    if "线稿" not in err["message"] or "canny" not in err["message"].lower():
        errors.append("canny MODEL_MISSING message")
    err2 = control_missing_message(kind="NODE_MISSING", control_type="scribble")
    if "草图" not in err2["message"]:
        errors.append("scribble NODE_MISSING message")

    pin = load_pin("txt2img_v1")
    g = prepare_txt2img_graph(
        pin["graph"],
        prompt="lineart",
        negative="bad",
        seed=7,
        ckpt_name="v1-5-pruned-emaonly.safetensors",
    )
    g2 = apply_hint_control(
        g,
        image_name="ref_canny.png",
        controlnet_name="control_v11p_sd15_canny.pth",
        strength=0.9,
        preprocessor_class="CannyEdgePreprocessor",
        apply_class="ControlNetApplyAdvanced",
    )
    classes = {
        n.get("class_type")
        for n in g2.values()
        if isinstance(n, dict) and n.get("class_type")
    }
    for need in ("LoadImage", "CannyEdgePreprocessor", "ControlNetLoader", "ControlNetApplyAdvanced"):
        if need not in classes:
            errors.append(f"missing {need}")

    ks = next(n for n in g2.values() if isinstance(n, dict) and n.get("class_type") == "KSampler")
    pos = ks["inputs"].get("positive")
    if not isinstance(pos, list) or "cn_apply" not in str(pos[0]):
        errors.append(f"KSampler.positive: {pos}")

    g3 = apply_hint_control(
        g,
        image_name="ref_scrib.png",
        controlnet_name="control_v11p_sd15_scribble.pth",
        strength=1.0,
        preprocessor_class="ScribblePreprocessor",
        apply_class="ControlNetApplyAdvanced",
    )
    if "ScribblePreprocessor" not in {
        n.get("class_type") for n in g3.values() if isinstance(n, dict)
    }:
        errors.append("scribble inject")

    if errors:
        print("FAIL CAP-TUNE-06b/07")
        for e in errors:
            print(" -", e)
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "cap": ["CAP-TUNE-06b", "CAP-TUNE-07"],
                "canny_classes": sorted(c for c in classes if c),
                "ksampler_positive": pos,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
