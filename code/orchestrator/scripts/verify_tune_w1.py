"""Verify W-Tune-1 graph injection (CAP-TUNE-01)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.comfy.tune import merge_tune_into_params, normalize_tune  # noqa: E402
from app.comfy.workflows import load_pin, prepare_txt2img_graph  # noqa: E402


def _ksampler(graph: dict) -> dict:
    for node in graph.values():
        if isinstance(node, dict) and node.get("class_type") == "KSampler":
            return node["inputs"]
    raise AssertionError("no KSampler")


def main() -> int:
    errors: list[str] = []

    t = normalize_tune({"steps": 99, "cfg": 0.5, "width": 513, "sampler_name": "dpmpp_2m"})
    if t["steps"] != 50:
        errors.append(f"steps clamp: {t}")
    if t["cfg"] != 1.0:
        errors.append(f"cfg clamp: {t}")
    if t["width"] != 512:
        errors.append(f"width align8: {t}")

    pin = load_pin("txt2img_v1")
    g = prepare_txt2img_graph(
        pin["graph"],
        prompt="a red apple",
        negative="text",
        seed=123,
        ckpt_name="v1-5-pruned-emaonly.safetensors",
        width=768,
        height=512,
        steps=28,
        cfg=5.5,
        sampler_name="dpmpp_2m",
        scheduler="karras",
    )
    ks = _ksampler(g)
    if ks.get("steps") != 28:
        errors.append(f"steps inject {ks.get('steps')}")
    if float(ks.get("cfg") or 0) != 5.5:
        errors.append(f"cfg inject {ks.get('cfg')}")
    if ks.get("sampler_name") != "dpmpp_2m":
        errors.append(f"sampler inject {ks.get('sampler_name')}")
    if ks.get("scheduler") != "karras":
        errors.append(f"scheduler inject {ks.get('scheduler')}")
    if ks.get("seed") != 123:
        errors.append(f"seed inject {ks.get('seed')}")

    # no tune → pin default cfg left if we don't pass cfg
    g2 = prepare_txt2img_graph(
        pin["graph"],
        prompt="x",
        negative="y",
        seed=1,
        ckpt_name="v1-5-pruned-emaonly.safetensors",
        steps=20,
    )
    ks2 = _ksampler(g2)
    if ks2.get("cfg") != 7:  # from pin json
        errors.append(f"default cfg should remain from pin when unset: {ks2.get('cfg')}")

    params = merge_tune_into_params({"prompt": "p", "steps": 20}, normalize_tune({"steps": 30, "cfg": 8}))
    if params.get("steps") != 30 or params.get("tune", {}).get("cfg") != 8.0:
        errors.append(f"merge_tune_into_params: {params}")

    if errors:
        print("FAIL CAP-TUNE-01")
        for e in errors:
            print(" -", e)
        return 1

    print(
        json.dumps(
            {"ok": True, "cap": "CAP-TUNE-01", "sample_cfg": ks.get("cfg"), "sample_steps": ks.get("steps")},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
