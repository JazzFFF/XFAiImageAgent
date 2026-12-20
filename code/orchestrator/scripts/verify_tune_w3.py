"""Verify W-Tune-3 LoRA graph injection (CAP-TUNE-05)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.comfy.lora_graph import apply_loras, count_lora_loaders, normalize_loras  # noqa: E402
from app.comfy.workflows import load_pin, prepare_txt2img_graph  # noqa: E402


def main() -> int:
    errors: list[str] = []

    n = normalize_loras(
        [
            {"name": "a.safetensors", "strength_model": 3},
            {"name": "a.safetensors"},
            {"name": "b.safetensors", "strength_clip": -1},
            {"name": "c.safetensors"},
            {"name": "d.safetensors"},
            {"name": "e.safetensors"},
            {"name": "f.safetensors"},
        ]
    )
    if len(n) != 5:
        errors.append(f"max 5 expected, got {len(n)}")
    if n[0]["strength_model"] != 2.0:
        errors.append("strength_model clamp")
    if n[1]["strength_clip"] != 0.0:
        errors.append("strength_clip clamp low")

    pin = load_pin("txt2img_v1")
    loras = [
        {"name": "style_a.safetensors", "strength_model": 0.7, "strength_clip": 0.5},
        {"name": "style_b.safetensors", "strength_model": 0.9, "strength_clip": 0.9},
    ]
    g = prepare_txt2img_graph(
        pin["graph"],
        prompt="test",
        negative="bad",
        seed=1,
        ckpt_name="v1-5-pruned-emaonly.safetensors",
        loras=loras,
    )
    if count_lora_loaders(g) != 2:
        errors.append(f"expected 2 LoraLoader, got {count_lora_loaders(g)}")

    ks = next(n for n in g.values() if isinstance(n, dict) and n.get("class_type") == "KSampler")
    model_link = ks["inputs"]["model"]
    if not isinstance(model_link, list) or not str(model_link[0]).startswith("lora_"):
        errors.append(f"KSampler.model should point to lora chain: {model_link}")

    clip = next(n for n in g.values() if isinstance(n, dict) and n.get("class_type") == "CLIPTextEncode")
    clip_link = clip["inputs"]["clip"]
    if not isinstance(clip_link, list) or not str(clip_link[0]).startswith("lora_"):
        errors.append(f"CLIP.clip should point to lora chain: {clip_link}")

    g0 = apply_loras(pin["graph"], [])
    if count_lora_loaders(g0) != 0:
        errors.append("empty loras should not inject")

    if errors:
        print("FAIL CAP-TUNE-05")
        for e in errors:
            print(" -", e)
        return 1

    print(
        json.dumps(
            {"ok": True, "cap": "CAP-TUNE-05", "loras": 2, "ksampler_model": model_link},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
