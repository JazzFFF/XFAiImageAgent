"""Verify W-Tune-4a openpose ControlNet graph (CAP-TUNE-06a / 07)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.comfy.control_graph import (  # noqa: E402
    apply_openpose_control,
    control_missing_message,
    normalize_control,
    pick_openpose_model,
    resolve_apply_node,
    resolve_preprocessor,
)
from app.comfy.workflows import load_pin, prepare_txt2img_graph  # noqa: E402


def main() -> int:
    errors: list[str] = []

    assert normalize_control(None) is None
    assert normalize_control({"enabled": False}) is None
    n = normalize_control({"enabled": True, "type": "openpose", "strength": 3})
    assert n and n["strength"] == 2.0
    soft = normalize_control({"enabled": True, "type": "canny"})
    assert soft and soft["type"] == "canny"

    fake_info = {
        "DWPreprocessor": {},
        "ControlNetApplyAdvanced": {},
        "ControlNetLoader": {},
        "LoadImage": {},
        "KSampler": {},
        "CLIPTextEncode": {},
    }
    if resolve_preprocessor(fake_info) != "DWPreprocessor":
        errors.append("prefer DWPreprocessor")
    if resolve_preprocessor({"OpenposePreprocessor": {}}) != "OpenposePreprocessor":
        errors.append("fallback OpenposePreprocessor")
    if resolve_preprocessor({}) is not None:
        errors.append("empty object_info -> None preprocessor")
    if resolve_apply_node(fake_info) != "ControlNetApplyAdvanced":
        errors.append("apply advanced")
    if resolve_apply_node({"ControlNetApply": {}}) != "ControlNetApply":
        errors.append("apply basic")
    if resolve_preprocessor({"OpenposePreprocessor": {}}, "OpenposePreprocessor") != "OpenposePreprocessor":
        errors.append("preferred preprocessor")

    names = ["control_v11p_sd15_canny.pth", "control_v11p_sd15_openpose.pth"]
    if pick_openpose_model(names) != "control_v11p_sd15_openpose.pth":
        errors.append("auto pick openpose")
    if pick_openpose_model(names, "canny") != "control_v11p_sd15_canny.pth":
        errors.append("preferred substring")
    if pick_openpose_model(["only_depth.pth"]) is not None:
        errors.append("no openpose -> None")

    err = control_missing_message(kind="NODE_MISSING")
    if err["code"] != "NODE_MISSING" or "ControlNetAux" not in err["message"]:
        errors.append("NODE_MISSING message")
    err2 = control_missing_message(kind="MODEL_MISSING")
    if "openpose" not in err2["message"].lower():
        errors.append("MODEL_MISSING message")
    err3 = control_missing_message(kind="REF_REQUIRED")
    if err3["code"] != "REF_REQUIRED":
        errors.append("REF_REQUIRED")

    pin = load_pin("txt2img_v1")
    g = prepare_txt2img_graph(
        pin["graph"],
        prompt="pose test",
        negative="bad",
        seed=42,
        ckpt_name="v1-5-pruned-emaonly.safetensors",
        loras=[{"name": "style.safetensors", "strength_model": 0.8, "strength_clip": 0.8}],
    )
    g2 = apply_openpose_control(
        g,
        image_name="ref_pose.png",
        controlnet_name="control_v11p_sd15_openpose.pth",
        strength=1.0,
        preprocessor_class="DWPreprocessor",
        apply_class="ControlNetApplyAdvanced",
    )
    classes = {
        n.get("class_type")
        for n in g2.values()
        if isinstance(n, dict) and n.get("class_type")
    }
    for need in (
        "LoadImage",
        "DWPreprocessor",
        "ControlNetLoader",
        "ControlNetApplyAdvanced",
        "LoraLoader",
    ):
        if need not in classes:
            errors.append(f"missing class {need}")

    ks = next(n for n in g2.values() if isinstance(n, dict) and n.get("class_type") == "KSampler")
    pos = ks["inputs"].get("positive")
    if not isinstance(pos, list) or "cn_apply" not in str(pos[0]):
        errors.append(f"KSampler.positive should use cn_apply: {pos}")

    # missing preprocessor path (unit)
    if resolve_preprocessor({"Foo": {}}) is not None:
        errors.append("unknown-only object_info should miss preprocessor")

    if errors:
        print("FAIL CAP-TUNE-06a/07")
        for e in errors:
            print(" -", e)
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "cap": ["CAP-TUNE-06a", "CAP-TUNE-07"],
                "classes": sorted(c for c in classes if c),
                "ksampler_positive": pos,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
