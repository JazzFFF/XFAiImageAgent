"""Verify W-Tune-4d IP-Adapter (CAP-TUNE-06d / 07)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.comfy.control_graph import SUPPORTED_CONTROL_TYPES, normalize_control  # noqa: E402
from app.comfy.ipadapter_graph import (  # noqa: E402
    apply_ipadapter_control,
    ipadapter_missing_message,
    pick_clip_vision,
    pick_ipadapter_model,
    resolve_ipadapter_apply,
    resolve_ipadapter_loader,
)
from app.comfy.workflows import load_pin, prepare_txt2img_graph  # noqa: E402


def main() -> int:
    errors: list[str] = []

    if "ipadapter" not in SUPPORTED_CONTROL_TYPES:
        errors.append("ipadapter not supported")

    n = normalize_control({"enabled": True, "type": "ipadapter"})
    if not n or n["type"] != "ipadapter" or n["strength"] != 0.8:
        errors.append(f"normalize default strength: {n}")

    info = {
        "IPAdapterAdvanced": {},
        "IPAdapterModelLoader": {},
        "CLIPVisionLoader": {},
        "KSampler": {},
        "LoadImage": {},
    }
    if resolve_ipadapter_apply(info) != "IPAdapterAdvanced":
        errors.append("apply resolve")
    if resolve_ipadapter_loader(info) != "IPAdapterModelLoader":
        errors.append("loader resolve")
    if resolve_ipadapter_apply({"Foo": {}}) is not None:
        errors.append("missing apply")

    names = ["other.safetensors", "ip-adapter-plus_sd15.safetensors"]
    if pick_ipadapter_model(names) != "ip-adapter-plus_sd15.safetensors":
        errors.append("pick ipa")
    clips = ["random.safetensors", "CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors"]
    if "ViT-H" not in (pick_clip_vision(clips) or ""):
        errors.append("pick clip")

    err = ipadapter_missing_message(kind="NODE_MISSING")
    if "IPAdapter" not in err["message"]:
        errors.append("NODE message")
    err2 = ipadapter_missing_message(kind="MODEL_MISSING")
    if "clip_vision" not in err2["message"]:
        errors.append("MODEL message")

    pin = load_pin("txt2img_v1")
    g = prepare_txt2img_graph(
        pin["graph"],
        prompt="ipa",
        negative="bad",
        seed=3,
        ckpt_name="v1-5-pruned-emaonly.safetensors",
        loras=[{"name": "style.safetensors", "strength_model": 0.7, "strength_clip": 0.7}],
    )
    g2 = apply_ipadapter_control(
        g,
        image_name="ref_face.png",
        ipadapter_name="ip-adapter-plus_sd15.safetensors",
        clip_vision_name="CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors",
        strength=0.8,
        apply_class="IPAdapterAdvanced",
        loader_class="IPAdapterModelLoader",
    )
    classes = {
        n.get("class_type")
        for n in g2.values()
        if isinstance(n, dict) and n.get("class_type")
    }
    for need in (
        "LoadImage",
        "IPAdapterModelLoader",
        "CLIPVisionLoader",
        "IPAdapterAdvanced",
        "LoraLoader",
    ):
        if need not in classes:
            errors.append(f"missing {need}")

    ks = next(n for n in g2.values() if isinstance(n, dict) and n.get("class_type") == "KSampler")
    model_link = ks["inputs"].get("model")
    if not isinstance(model_link, list) or "ipa_apply" not in str(model_link[0]):
        errors.append(f"KSampler.model should use ipa_apply: {model_link}")

    # Ensure ControlNet path not required for ipadapter type
    if "ControlNetLoader" in classes:
        errors.append("should not inject ControlNet for IP-Adapter")

    if errors:
        print("FAIL CAP-TUNE-06d/07")
        for e in errors:
            print(" -", e)
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "cap": ["CAP-TUNE-06d", "CAP-TUNE-07"],
                "classes": sorted(c for c in classes if c),
                "ksampler_model": model_link,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
